"""Suite pengujian otomatis untuk mesin inferensi dan API web sistem pakar."""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from app.main import create_server
from engine.inference_engine import (
    ExpertSystemEngine,
    InputValidationError,
    combine_cf,
)

BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH = BASE_DIR / "knowledge_base" / "rules.json"
TEST_CASES_PATH = BASE_DIR / "tests" / "test_cases.json"


class TestExpertSystemEngine(unittest.TestCase):
    """Menguji akurasi metode CF, Forward Chaining, dan skenario test_cases.json."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = ExpertSystemEngine(KB_PATH)
        with TEST_CASES_PATH.open("r", encoding="utf-8") as f:
            cls.scenarios = json.load(f)["test_cases"]

    def test_combine_cf_formulas(self) -> None:
        # Kedua CF positif: 0.7 + 0.5 * (1 - 0.7) = 0.85
        self.assertAlmostEqual(combine_cf(0.7, 0.5), 0.85, places=6)
        # Kedua CF negatif: -0.5 + (-0.4) * (1 + (-0.5)) = -0.70
        self.assertAlmostEqual(combine_cf(-0.5, -0.4), -0.70, places=6)
        # Berlawanan tanda: (0.8 + (-0.4)) / (1 - 0.4) = 0.4 / 0.6 = 0.666667
        self.assertAlmostEqual(combine_cf(0.8, -0.4), 2 / 3, places=6)

    def test_manual_step_by_step_case_tc01(self) -> None:
        """Memverifikasi perhitungan manual TC-01: G01=1.0, G05=1.0, G11=0.8."""
        result = self.engine.infer({"G01": 1.0, "G05": 1.0, "G11": 0.8})
        self.assertEqual(result["status"], "success")
        # Tahap 1: G05 (1.0) -> P01 dengan CF = 1.0 * 0.85 = 0.85
        profiles = {p["code"]: p["cf"] for p in result["derived_profiles"]}
        self.assertAlmostEqual(profiles["P01"], 0.85, places=4)
        # Tahap 2: R-REC-01 (G01=1.0, P01=0.85) -> CF_premis=0.85, CF_pakar=0.90 -> 0.765
        top = result["recommendations"][0]
        self.assertEqual(top["code"], "R01")
        self.assertAlmostEqual(top["cf"], 0.765, places=4)

    def test_all_json_scenarios(self) -> None:
        """Menjalankan seluruh skenario uji pada tests/test_cases.json."""
        for tc in self.scenarios:
            with self.subTest(case=tc["id"]):
                if tc.get("expected_error"):
                    with self.assertRaises(InputValidationError):
                        self.engine.infer(tc["facts"])
                    continue

                result = self.engine.infer(tc["facts"])
                self.assertEqual(result["status"], tc["expected_status"])
                if tc["expected_top_code"] is None:
                    self.assertEqual(result["recommendations"], [])
                else:
                    top = result["recommendations"][0]
                    self.assertEqual(top["code"], tc["expected_top_code"])
                    self.assertGreaterEqual(top["cf"], tc["expected_min_cf"])
                    self.assertGreater(len(result["fired_rules"]), 0)

    def test_invalid_inputs_handled_gracefully(self) -> None:
        with self.assertRaises(InputValidationError):
            self.engine.infer({"G99": 1.0})
        with self.assertRaises(InputValidationError):
            self.engine.infer({"G01": 1.5})
        with self.assertRaises(InputValidationError):
            self.engine.infer({"G01": 1.0, "G02": 1.0})


class TestWebAPI(unittest.TestCase):
    """Menguji endpoint HTTP server web dan penanganan error API."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server(host="127.0.0.1", port=0, kb_path=KB_PATH)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_get_homepage_and_kb(self) -> None:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("LaptopAdvisor", html)

        with urllib.request.urlopen(
            f"http://127.0.0.1:{self.port}/api/knowledge-base"
        ) as resp:
            self.assertEqual(resp.status, 200)
            kb = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(len(kb["facts"]), 18)

    def test_post_recommend_and_validation_error(self) -> None:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/recommend",
            data=json.dumps({"facts": {"G02": 1.0, "G06": 1.0, "G16": 0.8}}).encode(
                "utf-8"
            ),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data["status"], "success")
            self.assertEqual(data["recommendations"][0]["code"], "R03")

        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/recommend",
            data=json.dumps({"facts": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(bad_req)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
