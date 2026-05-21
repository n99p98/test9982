import json
import time
import unittest
from typing import Any

from fastapi.testclient import TestClient

import main


class TestSubstitutionsIntegrationContract(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(main.app)

    def tearDown(self) -> None:
        pass

    @staticmethod
    def _submit_payload() -> dict[str, Any]:
        return {
            "lines": 2,
            "data": [
                {"sn": 1, "mpn": "RC0603FR-0710KL", "brand": "yageo", "qty": 1},
                {"sn": 2, "mpn": "ABC123", "brand": "unknownbrand", "qty": 1},
            ],
        }

    def _submit_and_wait(self, batchid: str = "itgbatch01") -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        payload = self._submit_payload()

        submit_resp = self.client.post(
            "/api/substitutions/integration",
            data={
                "the_file": json.dumps(payload, separators=(",", ":")),
                "submit": "yes",
                "batchid": batchid,
                "nostock": "1",
            },
        )
        self.assertEqual(submit_resp.status_code, 200, submit_resp.text)
        submit_json = submit_resp.json()

        status_url = submit_json.get("status_url", "")
        self.assertTrue(status_url, "status_url missing in submit response")

        status_path = status_url
        if status_url.startswith("http://testserver"):
            status_path = status_url.split("http://testserver", 1)[1]

        status_json: dict[str, Any] = {}
        for _ in range(60):
            status_resp = self.client.get(status_path)
            self.assertEqual(status_resp.status_code, 200, status_resp.text)
            status_json = status_resp.json()
            if status_json.get("output_data_file"):
                break
            time.sleep(0.1)

        self.assertTrue(status_json.get("output_data_file"), f"polling did not produce output_data_file: {status_json}")

        output_url = status_json["output_data_file"]
        output_path = output_url
        if output_url.startswith("http://testserver"):
            output_path = output_url.split("http://testserver", 1)[1]

        output_resp = self.client.get(output_path)
        self.assertEqual(output_resp.status_code, 200, output_resp.text)
        output_json = output_resp.json()
        self.assertIsInstance(output_json, list)

        return submit_json, status_json, output_json

    def test_submit_response_contract_matches_fc_outer_shape(self) -> None:
        submit_json, _, _ = self._submit_and_wait(batchid="itgbatch02")

        # FC submit contract keys expected by findchips_alternates client.
        self.assertIn("batchid", submit_json)
        self.assertIn("status_url", submit_json)
        self.assertIsInstance(submit_json["batchid"], str)
        self.assertIsInstance(submit_json["status_url"], str)

    def test_status_response_contract_matches_fc_outer_shape(self) -> None:
        _, status_json, _ = self._submit_and_wait(batchid="itgbatch03")

        # FC status contract keys expected by findchips_alternates polling code.
        expected_status_keys = {"total", "success", "failed", "skip", "que", "output_data_file"}
        self.assertTrue(expected_status_keys.issubset(set(status_json.keys())), status_json)

        for k in ["total", "success", "failed", "skip", "que"]:
            self.assertIsInstance(status_json[k], int)
        self.assertIsInstance(status_json["output_data_file"], str)

    def test_output_shape_preserves_fc_outer_pattern_but_substitutions_core(self) -> None:
        _, _, output_json = self._submit_and_wait(batchid="itgbatch04")

        self.assertGreaterEqual(len(output_json), 1)

        first = output_json[0]
        # Outer row shape mirrors FC-style list rows with normalized_data payload.
        expected_outer = {"sn", "mpn", "brand", "series", "supported", "normalized_data"}
        self.assertTrue(expected_outer.issubset(set(first.keys())), first)

        # Core payload is substitutions list from this system.
        self.assertIsInstance(first["normalized_data"], list)
        if first["normalized_data"]:
            sub = first["normalized_data"][0]
            self.assertEqual(set(sub.keys()), {"AlternatePartNumber", "type", "AlternateDescription"})

    def test_diff_report_between_fc_expected_and_new_api(self) -> None:
        submit_json, status_json, output_json = self._submit_and_wait(batchid="itgbatch05")

        expected_submit = {"batchid", "status_url"}
        expected_status = {"total", "success", "failed", "skip", "que", "output_data_file"}

        submit_diff_missing = sorted(list(expected_submit - set(submit_json.keys())))
        status_diff_missing = sorted(list(expected_status - set(status_json.keys())))

        self.assertEqual(submit_diff_missing, [], f"Submit missing keys vs FC pattern: {submit_diff_missing}")
        self.assertEqual(status_diff_missing, [], f"Status missing keys vs FC pattern: {status_diff_missing}")

        # Ensure row structure is list-of-dicts, which FC parser supports.
        self.assertIsInstance(output_json, list)
        self.assertTrue(all(isinstance(row, dict) for row in output_json))


if __name__ == "__main__":
    unittest.main()
