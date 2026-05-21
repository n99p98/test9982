from fastapi import FastAPI, Query, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
import asyncio
import json
import uuid
from urllib.parse import urlencode

from brands.yageo.yageo_gen import generate_substitutions as yageo_generate_substitutions
from brands.vishay.vishay_gen import generate_substitutions as vishay_generate_substitutions
from brands.murata.murata_gen import generate_substitutions as murata_generate_substitutions
from brands.TDK.tdk_gen import generate_substitutions as tdk_generate_substitutions
from brands.walsin.walsin_gen import generate_substitutions as walsin_generate_substitutions
from brands.KOA.koa_gen import generate_substitutions as koa_generate_substitutions
from brands.Panasonic.panasonic_gen import generate_substitutions as panasonic_generate_substitutions
from brands.Bourns.bourns_gen import generate_substitutions as bourns_generate_substitutions
from brands.TI.TI_gen import generate_substitutions as ti_generate_substitutions
from brands.samsung.samsung_gen import generate_substitutions as samsung_generate_substitutions
from brands.Stackpole.stackpole_gen import generate_substitutions as stackpole_generate_substitutions
from brands.uniohm.uniohm_gen import generate_substitutions as uniohm_generate_substitutions
from brands.Kemet.kemet_gen import generate_substitutions as kemet_generate_substitutions
from brands.Onsemi.onsemi_gen import generate_substitutions as onsemi_generate_substitutions
from ai_alternates.api_routes import router as ai_alternates_router
from ai_alternates.normalization import normalize_mpn
from finchips.findchips_service import get_validator, FindChipsValidator
from finchips.findchips_alternates import fetch_findchips_alternates_batch

app = FastAPI()

# Include AI alternates router
app.include_router(ai_alternates_router)


def normalize_brand_name(brand: str) -> str:
    """
    Normalize brand names to supported keys using exact and contains matching.
    """
    if not brand:
        return ""

    cleaned = " ".join(brand.strip().lower().split())

    brand_aliases = {
        "yageo": ["yageo"],
        "vishay": ["vishay"],
        "murata": ["murata"],
        "tdk": ["tdk"],
        "walsin": ["walsin"],
        "koa": ["koa"],
        "panasonic": ["panasonic", "panasonic electronic components"],
        "bourns": ["bourns", "bourns inc", "bourns, inc"],
        "ti": ["ti", "texas instruments", "texas instrument"],
        "samsung": ["samsung", "samsung sem", "s2m", "s5m", "s5k", "s3c", "s3f", "s3p", "isocell"],
        "stackpole": ["stackpole", "stackpole electronics", "rmcf", "rmcp", "rncp"],
        "uniohm": ["uniohm", "uni-ohm", "uniroyal", "uni royal", "uniroyal electronics"],
        "kemet": ["kemet", "t491", "t495"],
        "onsemi": ["onsemi", "on semiconductor", "onsemi semiconductor", "fairchild", "fairchild semiconductor", "mmbt", "mmbf"],
    }

    # Exact match on supported key
    if cleaned in brand_aliases:
        return cleaned

    # Contains match on known aliases/keywords
    for key, aliases in brand_aliases.items():
        for alias in aliases:
            if alias in cleaned:
                return key

    return cleaned

class BatchRequest(BaseModel):
    brand: str
    mpns: List[str]


class MultiBatchItem(BaseModel):
    mpn: str
    brand: str


class MultiBatchRequest(BaseModel):
    items: List[MultiBatchItem]


class IntegrationSubmitLine(BaseModel):
    sn: int | None = None
    mpn: str
    brand: str | None = None
    qty: int | None = None


class IntegrationSubmitPayload(BaseModel):
    lines: int | None = None
    data: List[IntegrationSubmitLine]


class FindchipsAlternatesInputItem(BaseModel):
    mpn: str
    brand: str | None = None


class FindchipsAlternatesBatchRequest(BaseModel):
    mpns: List[str] | None = None
    items: List[FindchipsAlternatesInputItem] | None = None


SUBSTITUTIONS_INTEGRATION_POLL_INTERVAL_SECONDS = 2
SUBSTITUTIONS_INTEGRATION_MAX_CONCURRENT_BATCHES = 4
SUBSTITUTIONS_INTEGRATION_PUBLIC_BASE_URL = "https://internal.supremecomponents.com/nimish/substitutions/api/"
_substitutions_integration_semaphore = asyncio.Semaphore(SUBSTITUTIONS_INTEGRATION_MAX_CONCURRENT_BATCHES)
_substitutions_integration_jobs: Dict[str, Dict[str, Any]] = {}
_substitutions_integration_jobs_lock = asyncio.Lock()

# Add CORS middleware to allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Next.js default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def read_health():
    return {"status": "Healthy"}

@app.get("/api/get/brands")
def get_brands():
    """
    Return a list of supported brands.
    """
    
    return {
        "brands": ["Yageo", "Vishay", "Murata", "TDK", "Walsin", "KOA", "Panasonic", "Bourns", "TI", "Samsung", "Stackpole", "UniOhm", "Kemet", "Onsemi"]
    }


@app.post("/api/findchips/alternates/batch")
async def get_findchips_alternates_batch(request: FindchipsAlternatesBatchRequest):
    """
    Fetch Findchips alternates for input MPNs only.

    This endpoint is independent from substitution generation and should be
    called with user input MPNs (not generated substitutions).
    """
    normalized_items = []

    if request.items:
        for item in request.items:
            if not item.mpn or not item.mpn.strip():
                continue
            normalized_items.append(
                {
                    "mpn": normalize_mpn(item.mpn),
                    "brand": (item.brand or "").strip(),
                }
            )
    elif request.mpns:
        for mpn in request.mpns:
            if not mpn or not mpn.strip():
                continue
            normalized_items.append(
                {
                    "mpn": normalize_mpn(mpn),
                    "brand": "",
                }
            )

    if not normalized_items:
        return {
            "total": 0,
            "results": {}
        }

    results = await fetch_findchips_alternates_batch(normalized_items)
    return {
        "total": len(results),
        "results": results,
    }

@app.get("/api/generate")
def generate_part_substitutions(
    brand: str = Query(..., description="Brand name (e.g., yageo, vishay, murata, tdk, walsin, koa, panasonic, bourns, stackpole, uniohm, kemet, onsemi)"),
    mpn: str = Query(..., description="Manufacturer Part Number")
):
    """
    Generate substitutions for a given part number.
    Supports Yageo, Vishay, Murata, TDK, Walsin, KOA, Panasonic, Bourns, TI, Samsung, Stackpole, UniOhm, Kemet, and Onsemi parts.
    """
    # Normalize MPN to remove spaces and clean up format
    normalized_mpn = normalize_mpn(mpn)
    
    brand_lower = normalize_brand_name(brand)
    
    if brand_lower == "yageo":
        result = yageo_generate_substitutions(normalized_mpn)
    elif brand_lower == "vishay":
        result = vishay_generate_substitutions(normalized_mpn)
    elif brand_lower == "murata":
        result = murata_generate_substitutions(normalized_mpn)
    elif brand_lower == "tdk":
        result = tdk_generate_substitutions(normalized_mpn)
    elif brand_lower == "walsin":
        result = walsin_generate_substitutions(normalized_mpn)
    elif brand_lower == "koa":
        result = koa_generate_substitutions(normalized_mpn)
    elif brand_lower == "panasonic":
        result = panasonic_generate_substitutions(normalized_mpn)
    elif brand_lower == "bourns":
        result = bourns_generate_substitutions(normalized_mpn)
    elif brand_lower == "ti":
        result = ti_generate_substitutions(normalized_mpn)
    elif brand_lower == "samsung":
        result = samsung_generate_substitutions(normalized_mpn)
    elif brand_lower == "stackpole":
        result = stackpole_generate_substitutions(normalized_mpn)
    elif brand_lower == "uniohm":
        result = uniohm_generate_substitutions(normalized_mpn)
    elif brand_lower == "kemet":
        result = kemet_generate_substitutions(normalized_mpn)
    elif brand_lower == "onsemi":
        result = onsemi_generate_substitutions(normalized_mpn)
    else:
        return {
            "error": "Only Yageo, Vishay, Murata, TDK, Walsin, KOA, Panasonic, Bourns, TI, Samsung, Stackpole, UniOhm, Kemet, and Onsemi brands are currently supported",
            "series": "UNKNOWN",
            "substitutions": []
        }
    
    return {
        "brand": brand,
        "mpn": normalized_mpn,
        "series": result["series"],
        "substitutions": result["substitutions"]
    }

@app.post("/api/generate/batch")
async def generate_batch_substitutions(request: BatchRequest):
    """
    Generate substitutions for multiple part numbers in parallel.
    Supports Yageo, Vishay, Murata, TDK, Walsin, KOA, Panasonic, Bourns, TI, Samsung, Stackpole, UniOhm, Kemet, and Onsemi parts.
    Includes FindChips validation for each substitution.
    """
    brand_lower = normalize_brand_name(request.brand)
    
    if brand_lower == "yageo":
        generate_fn = yageo_generate_substitutions
    elif brand_lower == "vishay":
        generate_fn = vishay_generate_substitutions
    elif brand_lower == "murata":
        generate_fn = murata_generate_substitutions
    elif brand_lower == "tdk":
        generate_fn = tdk_generate_substitutions
    elif brand_lower == "walsin":
        generate_fn = walsin_generate_substitutions
    elif brand_lower == "koa":
        generate_fn = koa_generate_substitutions
    elif brand_lower == "panasonic":
        generate_fn = panasonic_generate_substitutions
    elif brand_lower == "bourns":
        generate_fn = bourns_generate_substitutions
    elif brand_lower == "ti":
        generate_fn = ti_generate_substitutions
    elif brand_lower == "samsung":
        generate_fn = samsung_generate_substitutions
    elif brand_lower == "stackpole":
        generate_fn = stackpole_generate_substitutions
    elif brand_lower == "uniohm":
        generate_fn = uniohm_generate_substitutions
    elif brand_lower == "kemet":
        generate_fn = kemet_generate_substitutions
    elif brand_lower == "onsemi":
        generate_fn = onsemi_generate_substitutions
    else:
        return {
            "error": "Only Yageo, Vishay, Murata, TDK, Walsin, KOA, Panasonic, Bourns, TI, Samsung, Stackpole, UniOhm, Kemet, and Onsemi brands are currently supported",
            "brand": request.brand,
            "total": 0,
            "results": []
        }
    
    def process_single_mpn(mpn: str):
        # Normalize MPN to remove spaces and clean up format
        normalized_mpn = normalize_mpn(mpn)
        result = generate_fn(normalized_mpn)
        return {
            "mpn": normalized_mpn,
            "series": result["series"],
            "substitutions": result["substitutions"]
        }
    
    # Process MPNs in parallel using ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(process_single_mpn, request.mpns))
    
    # Collect all substitution MPNs for FindChips validation
    all_sub_mpns = []
    for result in results:
        for sub in result["substitutions"]:
            all_sub_mpns.append(sub["part_number"])
    
    # Validate all substitutions with FindChips concurrently
    validator = get_validator()
    findchips_results = await validator.validate_multiple_mpns(all_sub_mpns)
    
    # Attach FindChips data to each substitution
    for result in results:
        for sub in result["substitutions"]:
            sub_mpn = sub["part_number"]
            sub["findchips"] = findchips_results.get(sub_mpn, {
                "valid": False,
                "buy_link": None,
                "supplier_name": None,
                "stock": None,
                "error": "Validation not performed"
            })
    
    return {
        "brand": request.brand,
        "total": len(results),
        "results": results
    }


@app.post("/api/generate/multi-batch")
async def generate_multi_batch_substitutions(request: MultiBatchRequest):
    """
    Generate substitutions for multiple MPNs across multiple brands in parallel.
    Returns per-row results with brand awareness and unsupported brand handling.
    """
    response = await _compute_multi_batch_results(request.items, include_findchips=True)
    return {
        "total": len(response),
        "results": response,
    }


async def _compute_multi_batch_results(items: List[MultiBatchItem], include_findchips: bool = True) -> List[Dict[str, Any]]:
    """
    Shared implementation for multi-batch substitutions generation with optional FindChips enrichment.
    """
    brand_map = {
        "yageo": yageo_generate_substitutions,
        "vishay": vishay_generate_substitutions,
        "murata": murata_generate_substitutions,
        "tdk": tdk_generate_substitutions,
        "walsin": walsin_generate_substitutions,
        "koa": koa_generate_substitutions,
        "panasonic": panasonic_generate_substitutions,
        "bourns": bourns_generate_substitutions,
        "ti": ti_generate_substitutions,
        "samsung": samsung_generate_substitutions,
        "stackpole": stackpole_generate_substitutions,
        "uniohm": uniohm_generate_substitutions,
        "kemet": kemet_generate_substitutions,
        "onsemi": onsemi_generate_substitutions,
    }

    def process_single_item(item: MultiBatchItem):
        normalized_mpn = normalize_mpn(item.mpn)
        brand_normalized = normalize_brand_name(item.brand)
        generate_fn = brand_map.get(brand_normalized)

        if not generate_fn:
            return {
                "mpn": normalized_mpn,
                "brand": item.brand,
                "series": "UNSUPPORTED",
                "supported": False,
                "substitutions": [
                    {
                        "part_number": "—",
                        "type": "Unsupported/Unrecognized brand",
                        "details": "unsupported/unrecognized brand",
                    }
                ],
            }

        result = generate_fn(normalized_mpn)
        return {
            "mpn": normalized_mpn,
            "brand": item.brand,
            "series": result["series"],
            "supported": True,
            "substitutions": result["substitutions"],
        }

    max_workers = min(20, max(1, len(items)))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(process_single_item, items))

    all_sub_mpns = []
    for result in results:
        if not result.get("supported"):
            continue
        for sub in result["substitutions"]:
            all_sub_mpns.append(sub["part_number"])

    if include_findchips and all_sub_mpns:
        validator = get_validator()
        findchips_results = await validator.validate_multiple_mpns(all_sub_mpns)

        for result in results:
            if not result.get("supported"):
                continue
            for sub in result["substitutions"]:
                sub_mpn = sub["part_number"]
                sub["findchips"] = findchips_results.get(sub_mpn, {
                    "valid": False,
                    "buy_link": None,
                    "supplier_name": None,
                    "stock": None,
                    "error": "Validation not performed"
                })

    return results


def _generate_integration_batch_id() -> str:
    return uuid.uuid4().hex[:8]


def _build_integration_status_url(base_url: str, batchid: str) -> str:
    return f"{base_url}api/substitutions/integration/response-v2?{urlencode({'batchid': batchid, 'mode': 'getstatus'})}"


def _build_integration_output_url(base_url: str, batchid: str) -> str:
    return f"{base_url}api/substitutions/integration/output/{batchid}.json"


def _resolve_integration_base_url(request: Request) -> str:
    request_base = str(request.base_url)
    forwarded_host = (request.headers.get("x-forwarded-host") or "").split(",")[0].strip().lower()
    host = forwarded_host or (request.url.hostname or "").lower()

    # Keep local URLs for local development/testing so polling/output work on localhost.
    if host in {"127.0.0.1", "localhost", "testserver"}:
        return request_base

    return SUBSTITUTIONS_INTEGRATION_PUBLIC_BASE_URL


async def _run_substitutions_integration_batch(batchid: str, items: List[MultiBatchItem], base_url: str):
    total = len(items)
    async with _substitutions_integration_semaphore:
        try:
            results = await _compute_multi_batch_results(items, include_findchips=False)

            success = sum(1 for row in results if row.get("supported") is True)
            skip = sum(1 for row in results if row.get("supported") is False)
            failed = 0
            output_payload = []

            for idx, row in enumerate(results, start=1):
                minimal_substitutions = []
                for sub in row.get("substitutions", []):
                    minimal_substitutions.append({
                        "AlternatePartNumber": sub.get("part_number", ""),
                        "type": sub.get("type", ""),
                        "AlternateDescription": sub.get("details", ""),
                    })

                output_payload.append({
                    "sn": idx,
                    "mpn": row.get("mpn"),
                    "brand": row.get("brand"),
                    "series": row.get("series"),
                    "supported": row.get("supported"),
                    "normalized_data": minimal_substitutions,
                })

            async with _substitutions_integration_jobs_lock:
                job = _substitutions_integration_jobs.get(batchid)
                if job is None:
                    return
                job["success"] = success
                job["failed"] = failed
                job["skip"] = skip
                job["que"] = max(0, total - success - failed - skip)
                job["output_data_file"] = _build_integration_output_url(base_url, batchid)
                job["output_payload"] = output_payload
                job["done"] = True
        except Exception as exc:
            async with _substitutions_integration_jobs_lock:
                job = _substitutions_integration_jobs.get(batchid)
                if job is None:
                    return
                job["success"] = 0
                job["failed"] = total
                job["skip"] = 0
                job["que"] = 0
                job["output_data_file"] = ""
                job["output_payload"] = []
                job["done"] = True
                job["error"] = str(exc)


@app.post("/api/substitutions/integration")
async def submit_substitutions_integration_batch(
    request: Request,
    the_file: str = Form(...),
    submit: str = Form("yes"),
    batchid: str | None = Form(None),
    nostock: str = Form("1"),
):
    """
    FC-style async submit endpoint for substitutions multi-batch jobs.
    Accepts the same outer form parameters used by Findchips alternates submit API.
    """
    if submit != "yes":
        raise HTTPException(status_code=400, detail="Invalid submit flag")

    _ = nostock  # Kept for API compatibility with FC submit payload.

    try:
        parsed_file = json.loads(the_file)
        payload = IntegrationSubmitPayload(**parsed_file)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid the_file payload: {exc}")

    job_batchid = (batchid or "").strip() or _generate_integration_batch_id()

    items = [
        MultiBatchItem(mpn=row.mpn, brand=row.brand or "")
        for row in payload.data
        if row.mpn and row.mpn.strip()
    ]

    base_url = _resolve_integration_base_url(request)
    status_url = _build_integration_status_url(base_url, job_batchid)

    async with _substitutions_integration_jobs_lock:
        _substitutions_integration_jobs[job_batchid] = {
            "batchid": job_batchid,
            "total": len(items),
            "success": 0,
            "failed": 0,
            "skip": 0,
            "que": len(items),
            "output_data_file": "",
            "output_payload": [],
            "done": False,
            "error": None,
        }

    asyncio.create_task(_run_substitutions_integration_batch(job_batchid, items, base_url))

    return {
        "batchid": job_batchid,
        "status_url": status_url,
    }


@app.get("/api/substitutions/integration/response-v2")
async def substitutions_integration_status(batchid: str = Query(...), mode: str = Query("getstatus")):
    """
    FC-style status endpoint. Supports mode=getstatus.
    """
    if mode != "getstatus":
        raise HTTPException(status_code=400, detail="Unsupported mode")

    async with _substitutions_integration_jobs_lock:
        job = _substitutions_integration_jobs.get(batchid)

    if not job:
        raise HTTPException(status_code=404, detail="Invalid batchid")

    return {
        "total": job.get("total", 0),
        "success": job.get("success", 0),
        "failed": job.get("failed", 0),
        "skip": job.get("skip", 0),
        "que": job.get("que", 0),
        "output_data_file": job.get("output_data_file", ""),
    }


@app.get("/api/substitutions/integration/output/{batchid}.json")
async def substitutions_integration_output(batchid: str):
    """
    Final FC-style output payload endpoint.
    """
    async with _substitutions_integration_jobs_lock:
        job = _substitutions_integration_jobs.get(batchid)

    if not job:
        raise HTTPException(status_code=404, detail="Invalid batchid")

    if not job.get("done"):
        raise HTTPException(status_code=409, detail="Batch is not complete yet")

    if job.get("error"):
        raise HTTPException(status_code=500, detail=f"Batch failed: {job.get('error')}")

    return job.get("output_payload", [])


@app.post("/api/generate/batch/stream")
async def stream_batch_substitutions(request: BatchRequest):
    """
    Streaming version of /api/generate/batch.
    Phase 1: yields all substitutions immediately (no FindChips).
    Phase 2: yields FindChips result for each unique MPN as it arrives.
    """
    brand_lower = normalize_brand_name(request.brand)
    brand_map = {
        "yageo": yageo_generate_substitutions,
        "vishay": vishay_generate_substitutions,
        "murata": murata_generate_substitutions,
        "tdk": tdk_generate_substitutions,
        "walsin": walsin_generate_substitutions,
        "koa": koa_generate_substitutions,
        "panasonic": panasonic_generate_substitutions,
        "bourns": bourns_generate_substitutions,
        "ti": ti_generate_substitutions,
        "samsung": samsung_generate_substitutions,
        "stackpole": stackpole_generate_substitutions,
        "uniohm": uniohm_generate_substitutions,
        "kemet": kemet_generate_substitutions,
        "onsemi": onsemi_generate_substitutions,
    }
    generate_fn = brand_map.get(brand_lower)

    if not generate_fn:
        async def _err():
            yield f"data: {json.dumps({'type': 'error', 'message': f'Unsupported brand: {request.brand}'})}\n\n"
        return StreamingResponse(_err(), media_type="text/event-stream",
                                  headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    def _process(mpn: str):
        normalized = normalize_mpn(mpn)
        result = generate_fn(normalized)
        return {"mpn": normalized, "series": result["series"], "substitutions": result["substitutions"]}

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(_process, request.mpns))

    async def event_stream():
        yield f"data: {json.dumps({'type': 'substitutions', 'brand': request.brand, 'results': results})}\n\n"

        seen: set = set()
        unique_mpns = []
        for r in results:
            for sub in r["substitutions"]:
                mpn = sub["part_number"]
                if mpn not in seen:
                    seen.add(mpn)
                    unique_mpns.append(mpn)

        validator = get_validator()

        if FindChipsValidator.NEED_ALTERNATES:
            # Slow alternates API — stream one FindChips result at a time so the
            # UI can show stock data progressively as each lookup completes.
            for mpn in unique_mpns:
                try:
                    fc = await validator.validate_mpn(mpn)
                except Exception as e:
                    fc = {"valid": False, "buy_link": None, "supplier_name": None,
                          "stock": None, "total_ats": 0, "supplier_stocks": [], "error": str(e)}
                yield f"data: {json.dumps({'type': 'findchips', 'mpn': mpn, 'result': fc})}\n\n"
        else:
            # Fast API — batch-validate all MPNs at once and emit all results
            # in a single burst so the frontend renders everything together.
            fc_map = await validator.validate_multiple_mpns(unique_mpns)
            for mpn in unique_mpns:
                fc = fc_map.get(mpn, {"valid": False, "buy_link": None,
                                      "supplier_name": None, "stock": None,
                                      "total_ats": 0, "supplier_stocks": [],
                                      "error": "Validation not performed"})
                yield f"data: {json.dumps({'type': 'findchips', 'mpn': mpn, 'result': fc})}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                              headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/generate/multi-batch/stream")
async def stream_multi_batch_substitutions(request: MultiBatchRequest):
    """
    Streaming version of /api/generate/multi-batch.
    Phase 1: yields all substitutions immediately (no FindChips).
    Phase 2: yields FindChips result for each unique MPN as it arrives.
    """
    brand_map = {
        "yageo": yageo_generate_substitutions,
        "vishay": vishay_generate_substitutions,
        "murata": murata_generate_substitutions,
        "tdk": tdk_generate_substitutions,
        "walsin": walsin_generate_substitutions,
        "koa": koa_generate_substitutions,
        "panasonic": panasonic_generate_substitutions,
        "bourns": bourns_generate_substitutions,
        "ti": ti_generate_substitutions,
        "samsung": samsung_generate_substitutions,
        "stackpole": stackpole_generate_substitutions,
        "uniohm": uniohm_generate_substitutions,
        "kemet": kemet_generate_substitutions,
        "onsemi": onsemi_generate_substitutions,
    }

    def _process(item: MultiBatchItem):
        normalized = normalize_mpn(item.mpn)
        brand_normalized = normalize_brand_name(item.brand)
        generate_fn = brand_map.get(brand_normalized)
        if not generate_fn:
            return {
                "mpn": normalized, "brand": item.brand,
                "series": "UNSUPPORTED", "supported": False,
                "substitutions": [{"part_number": "—",
                                    "type": "Unsupported/Unrecognized brand",
                                    "details": "unsupported/unrecognized brand"}],
            }
        result = generate_fn(normalized)
        return {"mpn": normalized, "brand": item.brand,
                "series": result["series"], "supported": True,
                "substitutions": result["substitutions"]}

    max_workers = min(20, max(1, len(request.items)))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(_process, request.items))

    async def event_stream():
        yield f"data: {json.dumps({'type': 'substitutions', 'results': results})}\n\n"

        seen: set = set()
        unique_mpns = []
        for r in results:
            if not r.get("supported"):
                continue
            for sub in r["substitutions"]:
                mpn = sub["part_number"]
                if mpn not in seen:
                    seen.add(mpn)
                    unique_mpns.append(mpn)

        validator = get_validator()

        if FindChipsValidator.NEED_ALTERNATES:
            # Slow alternates API — stream one FindChips result at a time so the
            # UI can show stock data progressively as each lookup completes.
            for mpn in unique_mpns:
                try:
                    fc = await validator.validate_mpn(mpn)
                except Exception as e:
                    fc = {"valid": False, "buy_link": None, "supplier_name": None,
                          "stock": None, "total_ats": 0, "supplier_stocks": [], "error": str(e)}
                yield f"data: {json.dumps({'type': 'findchips', 'mpn': mpn, 'result': fc})}\n\n"
        else:
            # Fast API — batch-validate all MPNs at once and emit all results
            # in a single burst so the frontend renders everything together.
            fc_map = await validator.validate_multiple_mpns(unique_mpns)
            for mpn in unique_mpns:
                fc = fc_map.get(mpn, {"valid": False, "buy_link": None,
                                      "supplier_name": None, "stock": None,
                                      "total_ats": 0, "supplier_stocks": [],
                                      "error": "Validation not performed"})
                yield f"data: {json.dumps({'type': 'findchips', 'mpn': mpn, 'result': fc})}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                              headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/generate/batch/export")
async def export_batch_to_excel(request: BatchRequest):
    """
    Generate substitutions for multiple part numbers and export to Excel.
    Supports Yageo, Vishay, Murata, TDK, Walsin, KOA, Panasonic, Bourns, TI, Samsung, Stackpole, UniOhm, Kemet, and Onsemi parts.
    Includes FindChips validation.
    """
    brand_lower = normalize_brand_name(request.brand)
    
    if brand_lower == "yageo":
        generate_fn = yageo_generate_substitutions
    elif brand_lower == "vishay":
        generate_fn = vishay_generate_substitutions
    elif brand_lower == "murata":
        generate_fn = murata_generate_substitutions
    elif brand_lower == "tdk":
        generate_fn = tdk_generate_substitutions
    elif brand_lower == "walsin":
        generate_fn = walsin_generate_substitutions
    elif brand_lower == "koa":
        generate_fn = koa_generate_substitutions
    elif brand_lower == "panasonic":
        generate_fn = panasonic_generate_substitutions
    elif brand_lower == "bourns":
        generate_fn = bourns_generate_substitutions
    elif brand_lower == "ti":
        generate_fn = ti_generate_substitutions
    elif brand_lower == "samsung":
        generate_fn = samsung_generate_substitutions
    elif brand_lower == "stackpole":
        generate_fn = stackpole_generate_substitutions
    elif brand_lower == "uniohm":
        generate_fn = uniohm_generate_substitutions
    elif brand_lower == "kemet":
        generate_fn = kemet_generate_substitutions
    elif brand_lower == "onsemi":
        generate_fn = onsemi_generate_substitutions
    else:
        return {
            "error": "Only Yageo, Vishay, Murata, TDK, Walsin, KOA, Panasonic, Bourns, TI, Samsung, Stackpole, UniOhm, Kemet, and Onsemi brands are currently supported"
        }
    
    def process_single_mpn(mpn: str):
        # Normalize MPN to remove spaces and clean up format
        normalized_mpn = normalize_mpn(mpn)
        result = generate_fn(normalized_mpn)
        return {
            "mpn": normalized_mpn,
            "series": result["series"],
            "substitutions": result["substitutions"]
        }
    
    # Process MPNs in parallel
    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(process_single_mpn, request.mpns))
    
    # Collect all substitution MPNs for FindChips validation
    all_sub_mpns = []
    for result in results:
        for sub in result["substitutions"]:
            all_sub_mpns.append(sub["part_number"])
    
    # Validate all substitutions with FindChips concurrently
    validator = get_validator()
    findchips_results = await validator.validate_multiple_mpns(all_sub_mpns)
    
    # Attach FindChips data to each substitution
    for result in results:
        for sub in result["substitutions"]:
            sub_mpn = sub["part_number"]
            sub["findchips"] = findchips_results.get(sub_mpn, {
                "valid": False,
                "buy_link": None,
                "supplier_name": None,
                "stock": None,
                "error": "Validation not performed"
            })
    
    # Create Excel workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Substitutions"
    
    # Define header style
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    header_alignment = Alignment(horizontal="left", vertical="center")
    
    # Set headers - matching AG Grid columns with FindChips
    headers = ["Original MPN", "Series", "Substitute MPN", "Type", "Remarks", "FindChips"]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment
    
    # Set column widths
    ws.column_dimensions['A'].width = 25  # Original MPN
    ws.column_dimensions['B'].width = 15  # Series
    ws.column_dimensions['C'].width = 25  # Substitute MPN
    ws.column_dimensions['D'].width = 25  # Type
    ws.column_dimensions['E'].width = 50  # Remarks
    ws.column_dimensions['F'].width = 60  # FindChips
    
    # Add data - one row per substitution
    row_num = 2
    for result in results:
        mpn = result["mpn"]
        series = result["series"]
        for sub in result["substitutions"]:
            ws.cell(row=row_num, column=1, value=mpn)
            ws.cell(row=row_num, column=2, value=series)
            ws.cell(row=row_num, column=3, value=sub["part_number"])
            ws.cell(row=row_num, column=4, value=sub["type"])
            ws.cell(row=row_num, column=5, value=sub["details"])
            
            # FindChips column - show link if available, or "Not Found"
            findchips = sub.get("findchips", {})
            if findchips.get("valid") and findchips.get("buy_link"):
                ws.cell(row=row_num, column=6, value=findchips["buy_link"])
            elif findchips.get("valid"):
                ws.cell(row=row_num, column=6, value="Available")
            else:
                ws.cell(row=row_num, column=6, value="Not Found")
            
            row_num += 1
    
    # Save to bytes
    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)
    
    # Generate filename with timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{request.brand.lower()}_substitutions_{timestamp}.xlsx"
    
    # Return as downloadable file
    return StreamingResponse(
        excel_file,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        }
    )