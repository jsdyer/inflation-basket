"""Only synthetic responses go into fixtures. No authenticated traffic."""
from contextlib import redirect_stdout
from datetime import datetime
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import inegi

AT = "2026-12-19T17:00:00Z"
NOW = datetime.fromisoformat(AT.replace("Z", "+00:00"))
MOCK = "synthetic-test-credential"


def source():
    observations = [{"TIME_PERIOD": f"{year}/{month:02}",
                     "OBS_VALUE": str(inegi.ANCHORS.get(f"{year}-{month:02}", 71.2))}
                    for year in range(2001, 2027) for month in range(1, 13)
                    if (year, month) < (2026, 12)]
    return {"Series": [{"INDICADOR": "910392", "OBSERVATIONS": observations[::-1]}]}


class Collector(unittest.TestCase):
    def setUp(self):
        context = tempfile.TemporaryDirectory()
        self.addCleanup(context.cleanup)
        self.web = Path(context.name)
        (self.web / "data").mkdir()
        self.target = self.web / "data/inpc.json"

    def collect(self):
        output = io.StringIO()
        with redirect_stdout(output):
            inegi.refresh(self.web, NOW)
        files = [p.read_text() for p in self.web.rglob("*.json")]
        for text in [output.getvalue(), *files]:
            self.assertNotIn(MOCK, text)
        receipt, = json.loads((self.web / "api-health.json").read_text())
        self.assertEqual(set(receipt), {"key", "status", "checkedAt", "lastSuccessAt"})
        self.assertEqual(receipt["key"], "INEGI_API_TOKEN")
        return receipt

    def test_normalize_only_known_wrappers_or_a_wrapped_uuid(self):
        self.assertEqual(inegi.credential(' Token: "' + MOCK + '"'), MOCK)
        self.assertEqual(inegi.credential("00000000-0000-\n0000-0000-000000000000"),
                         "00000000-0000-0000-0000-000000000000")
        with self.assertRaises(inegi.Issue):
            inegi.credential(MOCK + " " + MOCK)

    def test_valid_series_is_monthly_national_and_allowlisted(self):
        payload = source()
        payload["Header"] = MOCK
        with patch("inegi.fetch", return_value=payload):
            self.assertEqual(self.collect()["status"], "ok")
        data = json.loads(self.target.read_text())
        self.assertEqual(data["checkedAt"], AT)
        self.assertEqual(len(data["values"]), 299)
        self.assertEqual(list(data["values"])[0], "2002-01")
        self.assertEqual(data["values"]["2026-11"], 148.176)

    def test_gap_duplicate_rollback_rebase_stale_and_non_finite(self):
        for kind in ("gap", "duplicate", "wrong indicator", "new base", "infinite", "rollback", "stale", "future"):
            data = source()
            series = data["Series"][0]
            rows = series["OBSERVATIONS"]
            if kind == "gap":
                rows.pop(47)
            if kind == "duplicate":
                rows.append(rows[0])
            if kind == "wrong indicator":
                series["INDICADOR"] = "910406"
            if kind == "new base":
                rows[0]["OBS_VALUE"] = 100
            if kind == "infinite":
                rows[11]["OBS_VALUE"] = "inf"
            if kind == "future":
                rows.append({"TIME_PERIOD": "2026/12", "OBS_VALUE": "149"})
            with self.subTest(kind=kind), self.assertRaises(inegi.Issue):
                inegi.edition(data, "2027-03-01" if kind == "stale" else AT,
                              {"end": "2026-12"} if kind == "rollback" else {})

    @patch.dict(os.environ, {inegi.KEY: MOCK})
    def test_http_failures_are_safe_and_keep_previous_snapshot(self):
        with patch("inegi.fetch", return_value=source()):
            self.collect()
        previous = self.target.read_bytes()
        for code, status in ((401, "rejected"), (403, "rejected"), (429, "quota"), (503, "upstream")):
            with self.subTest(code=code), patch("inegi.time.sleep"), patch("inegi.build_opener") as opener:
                opener.return_value.open.side_effect = HTTPError(MOCK, code, MOCK, {}, None)
                result = self.collect()
                self.assertEqual(result["status"], status)
                self.assertEqual(result["lastSuccessAt"], AT)
                self.assertEqual(self.target.read_bytes(), previous)

    def test_missing_on_first_attempt_and_unexpected_exception(self):
        with patch.dict(os.environ, {inegi.KEY: ""}):
            result = self.collect()
        self.assertEqual(result["status"], "missing")
        self.assertIsNone(result["lastSuccessAt"])
        with patch("inegi.fetch", side_effect=RuntimeError(MOCK)):
            self.assertEqual(self.collect()["status"], "invalid")
        self.assertFalse(self.target.exists())

    @patch.dict(os.environ, {inegi.KEY: MOCK})
    def test_reflected_token_and_redirects_are_blocked(self):
        with self.assertRaises(inegi.Issue):
            inegi.NoRedirects().redirect_request()
        with patch("inegi.build_opener") as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b'{"message": "invalid token"}'
            self.assertEqual(self.collect()["status"], "rejected")
            response.read.return_value = json.dumps({**source(), "Header": MOCK}).encode()
            self.assertEqual(self.collect()["status"], "invalid")
        self.assertFalse(self.target.exists())
