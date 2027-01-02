import copy
import json
from pathlib import Path
import tempfile
import unittest

from forecast_uncertainty.verify import compare, verify

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/pilot.json"
CONFIG = ROOT / "configs/pilot.json"


class ReplayTests(unittest.TestCase):
    def test_frozen_archive_replays(self):
        result = verify(ARCHIVE, CONFIG)
        self.assertEqual(result, {"cases": 20, "data_hash_matches": True})

    def test_changed_archive_rejected_before_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "changed.json"
            archive.write_bytes(ARCHIVE.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "archive SHA-256"):
                verify(archive, CONFIG)

    def test_stale_metric_rejected(self):
        expected = json.loads(ARCHIVE.read_text())
        changed = copy.deepcopy(expected)
        changed["cases"][0]["summaries"]["rolling_conformal"]["overall"]["coverage"] += .01
        with self.assertRaisesRegex(ValueError, "Numeric mismatch.*coverage"):
            compare(expected, changed)
        changed = copy.deepcopy(expected)
        changed["aggregate"]["stationary"]["fixed_conformal"]["overall"]["mae"] += .01
        with self.assertRaisesRegex(ValueError, "Numeric mismatch.*mae"):
            compare(expected, changed)

    def test_missing_case_or_reordered_identity_rejected(self):
        expected = json.loads(ARCHIVE.read_text())
        changed = copy.deepcopy(expected)
        changed["cases"].pop()
        with self.assertRaisesRegex(ValueError, "Length mismatch"):
            compare(expected, changed)
        changed = copy.deepcopy(expected)
        changed["cases"][0], changed["cases"][1] = changed["cases"][1], changed["cases"][0]
        with self.assertRaisesRegex(ValueError, "Value mismatch.*seed"):
            compare(expected, changed)

    def test_narrow_float_tolerance_and_nonfinite(self):
        compare({"x": 1.0}, {"x": 1.0 + 1e-14})
        for value in [float("nan"), float("inf"), 1.001, True]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                compare({"x": 1.0}, {"x": value})

    def test_data_hash_drift_is_explicit_and_diagnostic(self):
        a = {"data_sha256": "a" * 64, "score": 1.0}
        b = {"data_sha256": "b" * 64, "score": 1.0}
        with self.assertRaisesRegex(ValueError, "Value mismatch"):
            compare(a, b)
        compare(a, b, permit_data_hash_drift=True)
        b["score"] = 2.0
        with self.assertRaisesRegex(ValueError, "Numeric mismatch"):
            compare(a, b, permit_data_hash_drift=True)
