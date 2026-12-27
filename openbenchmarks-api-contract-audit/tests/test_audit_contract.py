import unittest

from audit_contract import ContractShapeError, audit, check_detail_endpoints


class ContractAuditTests(unittest.TestCase):
    def setUp(self):
        self.index = {
            "benchmarks": [
                {"slug": "lookalikes"},
                {"slug": "company-funding"},
                {"slug": "voice-agent-latency"},
                {"slug": "inference"},
                {"slug": "text-to-speech-benchmark-by-coval"},
                {"slug": "speech-to-text-benchmark-by-coval"},
            ]
        }
        self.spec = {
            "paths": {
                "/api/benchmarks/{slug}": {
                    "get": {
                        "parameters": [
                            {
                                "name": "slug",
                                "in": "path",
                                "schema": {
                                    "type": "string",
                                    "enum": [
                                        "lookalikes",
                                        "voice-agent-latency",
                                        "text-to-speech-benchmark-by-coval",
                                        "speech-to-text-benchmark-by-coval",
                                    ],
                                },
                            }
                        ]
                    }
                }
            }
        }

    def test_finds_two_live_slugs_missing_from_openapi_enum(self):
        result = audit(self.index, self.spec)
        self.assertEqual(result.index_count, 6)
        self.assertEqual(result.schema_count, 4)
        self.assertEqual(result.missing_from_schema, ["company-funding", "inference"])
        self.assertEqual(result.stale_in_schema, [])
        self.assertFalse(result.consistent)

    def test_consistent_contract(self):
        self.spec["paths"]["/api/benchmarks/{slug}"]["get"]["parameters"][0]["schema"]["enum"].extend(
            ["company-funding", "inference"]
        )
        result = audit(self.index, self.spec)
        self.assertTrue(result.consistent)
        self.assertEqual(result.missing_from_schema, [])

    def test_detects_stale_enum_entries(self):
        self.spec["paths"]["/api/benchmarks/{slug}"]["get"]["parameters"][0]["schema"]["enum"].append("retired")
        result = audit(self.index, self.spec)
        self.assertEqual(result.stale_in_schema, ["retired"])

    def test_rejects_malformed_index(self):
        with self.assertRaises(ContractShapeError):
            audit({"benchmarks": [{"name": "missing slug"}]}, self.spec)

    def test_rejects_missing_slug_parameter(self):
        with self.assertRaises(ContractShapeError):
            audit(self.index, {"paths": {"/api/benchmarks/{slug}": {"get": {"parameters": []}}}})

    def test_detail_status_checker_keeps_going_after_failure(self):
        def fake_get(slug):
            if slug == "broken":
                raise RuntimeError("network unavailable")
            return 200

        result = check_detail_endpoints(["ok", "broken", "also-ok"], fake_get)
        self.assertEqual(result["ok"], 200)
        self.assertTrue(str(result["broken"]).startswith("ERROR: RuntimeError"))
        self.assertEqual(result["also-ok"], 200)


if __name__ == "__main__":
    unittest.main()
