"""
Findchips alternates client.

Submits MPNs to the batch alternates endpoint, polls batch status, and maps
the final output payload to a stable, frontend-friendly schema.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from typing import Any, Dict, List
from urllib.parse import urlencode

import aiohttp


logger = logging.getLogger(__name__)


FINDCHIPS_ALTERNATES_SUBMIT_URL = "https://internal.supremecomponents.com/automate/findchips/add-for-alternates.php"
FINDCHIPS_ALTERNATES_RESPONSE_BASE_URL = "https://internal.supremecomponents.com/automate/findchips/response-v2.php"
POLL_INTERVAL_SECONDS = 5
POLL_TIMEOUT_SECONDS = 300
MAX_CONCURRENT_BATCHES = 4
_batch_semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)


def _safe_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError, AttributeError):
        return default


def _generate_batch_id() -> str:
    return uuid.uuid4().hex[:8]


def _log_output_payload(batch_id: str, output_url: str, payload: Any) -> None:
    """
    Log output payload in debug mode without blocking stdout with huge prints.
    """
    try:
        payload_text = json.dumps(payload, indent=2, ensure_ascii=True, default=str)
    except (TypeError, ValueError):
        payload_text = str(payload)

    logger.debug(
        "findchips_alternates.output_payload batch_id=%s output_url=%s payload=%s",
        batch_id,
        output_url or "N/A",
        payload_text[:12000],
    )


def _build_status_url(batch_id: str) -> str:
    return f"{FINDCHIPS_ALTERNATES_RESPONSE_BASE_URL}?{urlencode({'batchid': batch_id, 'mode': 'getstatus'})}"


def _normalize_unique_inputs(items: List[Dict[str, str]]) -> List[Dict[str, str]]:
    unique_rows: List[Dict[str, str]] = []
    seen = set()
    for item in items:
        mpn = _safe_str(item.get("mpn"))
        brand = _safe_str(item.get("brand"))
        if not mpn:
            continue
        # De-duplicate by MPN so result mapping remains stable.
        dedupe_key = mpn.lower()
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        unique_rows.append({"mpn": mpn, "brand": brand})
    return unique_rows


def _map_alternate_item(item: Dict[str, Any], original_product_link: str) -> Dict[str, str]:
    part_info = item.get("partInfo") if isinstance(item.get("partInfo"), dict) else {}
    alternate_mpn = (
            _safe_str(item.get("AlternatePartNumber"))
            or
        _safe_str(part_info.get("genericPartNumber"))
        or _safe_str(item.get("genericPartNumber"))
        or _safe_str(item.get("alternate_mpn"))
        or _safe_str(item.get("part_number"))
        or _safe_str(item.get("partNumber"))
        or _safe_str(item.get("mpn"))
    )
    alternate_manufacturer = (
        _safe_str(item.get("AlternateManufacturer"))
        or _safe_str(item.get("manufacturer"))
        or _safe_str(item.get("Manufacturer"))
    )
    source_manufacturer = (
        _safe_str(item.get("SourceManufacturer"))
        or _safe_str(item.get("source_manufacturer"))
        or _safe_str(item.get("sourceManufacturer"))
    )
    description = (
            _safe_str(item.get("AlternateDescription"))
            or
        _safe_str(part_info.get("partDescription"))
        or _safe_str(item.get("partDescription"))
        or _safe_str(item.get("description"))
        or _safe_str(item.get("desc"))
    )
    source_description = (
        _safe_str(item.get("SourceDescription"))
        or _safe_str(item.get("source_description"))
        or _safe_str(item.get("sourceDescription"))
    )
    replacement_type = (
        _safe_str(item.get("replacementCodeTxt"))
        or _safe_str(item.get("replacement_type"))
        or _safe_str(item.get("type"))
    )
    compare_link = _safe_str(item.get("CompareUrl")) or _safe_str(item.get("compareUrl"))
    product_link = (
        _safe_str(item.get("PartTrackingUrl"))
        or _safe_str(item.get("partTrackingUrl"))
        or _safe_str(item.get("CompareUrl"))
        or _safe_str(item.get("compareUrl"))
        or
        _safe_str(item.get("ProductLink"))
        or _safe_str(item.get("product_link"))
        or _safe_str(item.get("source_url"))
        or _safe_str(original_product_link)
    )
    return {
        "alternate_mpn": alternate_mpn,
        "alternate_manufacturer": alternate_manufacturer,
        "source_manufacturer": source_manufacturer,
        "description": description,
        "source_description": source_description,
        "type": replacement_type,
        "original_product_link": product_link,
        "compare_url": compare_link,
    }


def _status_done(status_payload: Dict[str, Any]) -> bool:
    total = _as_int(status_payload.get("total"), default=0)
    success = _as_int(status_payload.get("success"), default=0)
    failed = _as_int(status_payload.get("failed"), default=0)
    skip = _as_int(status_payload.get("skip"), default=0)
    processed = success + failed + skip

    # Proceed when all submitted rows are fully processed (including failures/skips).
    if total <= 0 or processed < total:
        return False

    return bool(_safe_str(status_payload.get("output_data_file")))


async def _submit_batch(
    session: aiohttp.ClientSession,
    unique_rows: List[Dict[str, str]],
    batch_id: str,
) -> Dict[str, Any]:
    logger.info(
        "findchips_alternates.submit.start batch_id=%s mpn_count=%s",
        batch_id,
        len(unique_rows),
    )

    data_lines = [
        {
            "sn": idx + 1,
            "mpn": row["mpn"],
            "brand": row.get("brand", ""),
            "qty": 1,
        }
        for idx, row in enumerate(unique_rows)
    ]

    request_payload = {
        "lines": len(data_lines),
        "data": data_lines,
    }

    form = aiohttp.FormData()
    form.add_field("the_file", json.dumps(request_payload, separators=(",", ":")))
    form.add_field("submit", "yes")
    form.add_field("batchid", batch_id)
    form.add_field("nostock", "1")

    async with session.post(FINDCHIPS_ALTERNATES_SUBMIT_URL, data=form) as response:
        logger.info(
            "findchips_alternates.submit.http_response batch_id=%s status=%s",
            batch_id,
            response.status,
        )
        if response.status != 200:
            logger.error(
                "findchips_alternates.submit.failed_http batch_id=%s status=%s",
                batch_id,
                response.status,
            )
            return {
                "ok": False,
                "error": f"Submit API returned status {response.status}",
            }

        try:
            payload = await response.json(content_type=None)
        except Exception:
            raw_body = await response.text()
            logger.error(
                "findchips_alternates.submit.invalid_json batch_id=%s body_preview=%s",
                batch_id,
                raw_body[:200],
            )
            return {
                "ok": False,
                "error": f"Submit API returned non-JSON response: {raw_body[:200]}",
            }

        if not isinstance(payload, dict):
            logger.error(
                "findchips_alternates.submit.invalid_payload_type batch_id=%s payload_type=%s",
                batch_id,
                type(payload).__name__,
            )
            return {
                "ok": False,
                "error": "Submit API returned invalid payload",
            }

        response_batch_id = _safe_str(payload.get("batchid")) or batch_id
        status_url = _safe_str(payload.get("status_url")) or _build_status_url(response_batch_id)

        logger.info(
            "findchips_alternates.submit.success batch_id=%s response_batch_id=%s status_url=%s",
            batch_id,
            response_batch_id,
            status_url,
        )

        return {
            "ok": True,
            "batch_id": response_batch_id,
            "status_url": status_url,
        }


async def _poll_batch_until_done(
    session: aiohttp.ClientSession,
    status_url: str,
) -> Dict[str, Any]:
    logger.info("findchips_alternates.poll.start status_url=%s", status_url)
    started = time.monotonic()
    last_status_payload: Dict[str, Any] = {}
    attempt = 0

    while True:
        attempt += 1
        elapsed = time.monotonic() - started
        logger.info(
            "findchips_alternates.poll.attempt attempt=%s elapsed_sec=%.1f status_url=%s",
            attempt,
            elapsed,
            status_url,
        )

        if time.monotonic() - started > POLL_TIMEOUT_SECONDS:
            logger.error(
                "findchips_alternates.poll.timeout attempt=%s timeout_sec=%s last_status=%s",
                attempt,
                POLL_TIMEOUT_SECONDS,
                {
                    "total": _as_int(last_status_payload.get("total"), default=0),
                    "success": _as_int(last_status_payload.get("success"), default=0),
                    "failed": _as_int(last_status_payload.get("failed"), default=0),
                    "skip": _as_int(last_status_payload.get("skip"), default=0),
                    "que": _as_int(last_status_payload.get("que"), default=0),
                    "has_output": bool(_safe_str(last_status_payload.get("output_data_file"))),
                },
            )
            return {
                "ok": False,
                "error": f"Batch polling timed out after {POLL_TIMEOUT_SECONDS}s",
                "status_payload": last_status_payload,
            }

        async with session.get(status_url) as status_response:
            logger.info(
                "findchips_alternates.poll.http_response attempt=%s status=%s",
                attempt,
                status_response.status,
            )
            if status_response.status != 200:
                logger.error(
                    "findchips_alternates.poll.failed_http attempt=%s status=%s",
                    attempt,
                    status_response.status,
                )
                return {
                    "ok": False,
                    "error": f"Status API returned status {status_response.status}",
                    "status_payload": last_status_payload,
                }

            try:
                status_payload = await status_response.json(content_type=None)
            except Exception:
                raw_body = await status_response.text()
                logger.error(
                    "findchips_alternates.poll.invalid_json attempt=%s body_preview=%s",
                    attempt,
                    raw_body[:200],
                )
                return {
                    "ok": False,
                    "error": f"Status API returned non-JSON response: {raw_body[:200]}",
                    "status_payload": last_status_payload,
                }

        if not isinstance(status_payload, dict):
            logger.error(
                "findchips_alternates.poll.invalid_payload_type attempt=%s payload_type=%s",
                attempt,
                type(status_payload).__name__,
            )
            return {
                "ok": False,
                "error": "Status API returned invalid payload",
                "status_payload": last_status_payload,
            }

        last_status_payload = status_payload
        total = _as_int(status_payload.get("total"), default=0)
        success = _as_int(status_payload.get("success"), default=0)
        failed = _as_int(status_payload.get("failed"), default=0)
        skip = _as_int(status_payload.get("skip"), default=0)
        que = _as_int(status_payload.get("que"), default=0)
        output_url = _safe_str(status_payload.get("output_data_file"))

        logger.info(
            "findchips_alternates.poll.status attempt=%s total=%s success=%s failed=%s skip=%s que=%s has_output=%s",
            attempt,
            total,
            success,
            failed,
            skip,
            que,
            bool(output_url),
        )

        if _status_done(status_payload):
            logger.info(
                "findchips_alternates.poll.complete attempt=%s total=%s success=%s failed=%s skip=%s output_url=%s",
                attempt,
                total,
                success,
                failed,
                skip,
                output_url,
            )
            return {
                "ok": True,
                "output_url": output_url,
                "status_payload": status_payload,
            }

        logger.info(
            "findchips_alternates.poll.sleep attempt=%s sleep_sec=%s",
            attempt,
            POLL_INTERVAL_SECONDS,
        )
        await asyncio.sleep(POLL_INTERVAL_SECONDS)


async def _fetch_output_payload(session: aiohttp.ClientSession, output_url: str) -> Dict[str, Any]:
    logger.info("findchips_alternates.output_fetch.start output_url=%s", output_url)
    if not output_url:
        logger.error("findchips_alternates.output_fetch.missing_url")
        return {
            "ok": False,
            "error": "Missing output_data_file URL",
        }

    async with session.get(output_url) as output_response:
        logger.info(
            "findchips_alternates.output_fetch.http_response status=%s",
            output_response.status,
        )
        if output_response.status != 200:
            logger.error(
                "findchips_alternates.output_fetch.failed_http status=%s",
                output_response.status,
            )
            return {
                "ok": False,
                "error": f"Output API returned status {output_response.status}",
            }

        try:
            payload = await output_response.json(content_type=None)
        except Exception:
            raw_body = await output_response.text()
            logger.error(
                "findchips_alternates.output_fetch.invalid_json body_preview=%s",
                raw_body[:200],
            )
            return {
                "ok": False,
                "error": f"Output API returned non-JSON response: {raw_body[:200]}",
            }

    logger.info(
        "findchips_alternates.output_fetch.success payload_type=%s",
        type(payload).__name__,
    )

    return {
        "ok": True,
        "payload": payload,
    }


def _extract_candidate_entries(output_payload: Any) -> List[Dict[str, Any]]:
    if isinstance(output_payload, list):
        return [entry for entry in output_payload if isinstance(entry, dict)]

    if isinstance(output_payload, dict):
        for key in ["data", "results", "output", "items", "rows"]:
            value = output_payload.get(key)
            if isinstance(value, list):
                return [entry for entry in value if isinstance(entry, dict)]

        # Some APIs return keyed objects where each value is a row.
        dict_values = [v for v in output_payload.values() if isinstance(v, dict)]
        if dict_values:
            return dict_values

    return []


def _extract_input_mpn(entry: Dict[str, Any]) -> str:
    for key in [
        "mpn",
        "InputMPN",
        "input_mpn",
        "source_mpn",
        "requested_mpn",
        "part_number",
        "partNumber",
        "genericPartNumber",
    ]:
        value = _safe_str(entry.get(key))
        if value:
            return value
    return ""


def _extract_alternates(entry: Dict[str, Any]) -> List[Dict[str, Any]]:
    value = entry.get("normalized_data")
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]

    value = entry.get("raw_response")
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]

    for key in ["Alternates", "alternates", "alternate_parts", "substitutes", "replacements"]:
        value = entry.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def _map_output_to_results(unique_mpns: List[str], output_payload: Any) -> Dict[str, Dict[str, Any]]:
    logger.info(
        "findchips_alternates.map.start mpn_count=%s payload_type=%s",
        len(unique_mpns),
        type(output_payload).__name__,
    )
    results: Dict[str, Dict[str, Any]] = {
        mpn: {
            "mpn": mpn,
            "alternates": [],
            "original_product_link": "",
            "error": None,
        }
        for mpn in unique_mpns
    }

    entries = _extract_candidate_entries(output_payload)
    if not entries:
        logger.warning("findchips_alternates.map.no_entries")
        return results

    mpn_lookup = {mpn.lower(): mpn for mpn in unique_mpns}
    single_mpn = unique_mpns[0] if len(unique_mpns) == 1 else ""

    for entry in entries:
        entry_mpn = _extract_input_mpn(entry)
        normalized_key = entry_mpn.lower()
        source_mpn = mpn_lookup.get(normalized_key, "")
        if not source_mpn and single_mpn:
            source_mpn = single_mpn
        if not source_mpn:
            continue

        product_link = (
            _safe_str(entry.get("PartTrackingUrl"))
            or _safe_str(entry.get("partTrackingUrl"))
                or
            _safe_str(entry.get("ProductLink"))
            or _safe_str(entry.get("product_link"))
            or _safe_str(entry.get("source_url"))
        )
        if product_link and not results[source_mpn]["original_product_link"]:
            results[source_mpn]["original_product_link"] = product_link

        alternates = _extract_alternates(entry)
        for alt in alternates:
            mapped = _map_alternate_item(alt, product_link)
            if mapped["alternate_mpn"]:
                results[source_mpn]["alternates"].append(mapped)

    total_alternates = sum(len(item.get("alternates", [])) for item in results.values())
    logger.info(
        "findchips_alternates.map.complete mpn_count=%s entries=%s alternates=%s",
        len(unique_mpns),
        len(entries),
        total_alternates,
    )

    return results


async def fetch_findchips_alternates_batch(items: List[Dict[str, str]]) -> Dict[str, Dict[str, Any]]:
    logger.info("findchips_alternates.batch.start raw_mpn_count=%s", len(items))
    timeout = aiohttp.ClientTimeout(total=POLL_TIMEOUT_SECONDS + 30)
    connector = aiohttp.TCPConnector(ssl=False)

    unique_rows = _normalize_unique_inputs(items)
    unique_mpns = [row["mpn"] for row in unique_rows]
    logger.info("findchips_alternates.batch.normalized_mpn_count=%s", len(unique_mpns))

    if not unique_mpns:
        logger.info("findchips_alternates.batch.empty_input")
        return {}

    default_results: Dict[str, Dict[str, Any]] = {
        mpn: {
            "mpn": mpn,
            "alternates": [],
            "original_product_link": "",
            "error": None,
        }
        for mpn in unique_mpns
    }

    batch_id = _generate_batch_id()
    logger.info("findchips_alternates.batch.generated_batch_id=%s", batch_id)

    async with _batch_semaphore:
        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            try:
                submitted = await _submit_batch(session, unique_rows, batch_id)
                if not submitted.get("ok"):
                    error_msg = _safe_str(submitted.get("error")) or "Batch submit failed"
                    logger.error(
                        "findchips_alternates.batch.submit_failed batch_id=%s error=%s",
                        batch_id,
                        error_msg,
                    )
                    for mpn in unique_mpns:
                        default_results[mpn]["error"] = error_msg
                    return default_results

                response_batch_id = _safe_str(submitted.get("batch_id")) or batch_id
                status_url = _safe_str(submitted.get("status_url"))
                logger.info(
                    "findchips_alternates.batch.submitted batch_id=%s response_batch_id=%s status_url=%s",
                    batch_id,
                    response_batch_id,
                    status_url,
                )

                polled = await _poll_batch_until_done(session, status_url)
                if not polled.get("ok"):
                    error_msg = _safe_str(polled.get("error")) or "Batch polling failed"
                    logger.error(
                        "findchips_alternates.batch.poll_failed response_batch_id=%s error=%s",
                        response_batch_id,
                        error_msg,
                    )
                    for mpn in unique_mpns:
                        default_results[mpn]["error"] = error_msg
                    return default_results

                output_url = _safe_str(polled.get("output_url"))
                logger.info(
                    "findchips_alternates.batch.poll_complete response_batch_id=%s output_url=%s",
                    response_batch_id,
                    output_url,
                )

                output = await _fetch_output_payload(session, output_url)
                if not output.get("ok"):
                    error_msg = _safe_str(output.get("error")) or "Output fetch failed"
                    logger.error(
                        "findchips_alternates.batch.output_fetch_failed response_batch_id=%s error=%s",
                        response_batch_id,
                        error_msg,
                    )
                    for mpn in unique_mpns:
                        default_results[mpn]["error"] = error_msg
                    return default_results

                output_url = _safe_str(polled.get("output_url"))
                _log_output_payload(batch_id, output_url, output.get("payload"))

                parsed_results = _map_output_to_results(unique_mpns, output.get("payload"))
                total_alternates = sum(
                    len(item.get("alternates", [])) for item in parsed_results.values()
                )
                logger.info(
                    "findchips_alternates.batch.success response_batch_id=%s mpn_count=%s alternates=%s",
                    response_batch_id,
                    len(parsed_results),
                    total_alternates,
                )
                return parsed_results
            except asyncio.TimeoutError:
                logger.exception(
                    "findchips_alternates.batch.timeout batch_id=%s timeout_sec=%s",
                    batch_id,
                    POLL_TIMEOUT_SECONDS + 30,
                )
                for mpn in unique_mpns:
                    default_results[mpn]["error"] = "Request timeout"
                return default_results
            except Exception as exc:  # pragma: no cover - defensive runtime safety
                error_msg = str(exc)
                logger.exception(
                    "findchips_alternates.batch.unhandled_exception batch_id=%s error=%s",
                    batch_id,
                    error_msg,
                )
                for mpn in unique_mpns:
                    default_results[mpn]["error"] = error_msg
                return default_results