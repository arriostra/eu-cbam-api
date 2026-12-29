from __future__ import annotations

import io
import json
import sys
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cli"))
import arriostra_cbam  # noqa: E402


def _mock_response(payload: dict, status: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.read.return_value = json.dumps(payload).encode("utf-8")
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


class TestArriostraCbamCli(unittest.TestCase):
    @patch("urllib.request.urlopen")
    def test_health_human_output(self, mock_urlopen: MagicMock) -> None:
        mock_urlopen.return_value = _mock_response(
            {
                "status": "ok",
                "api_version": "0.1.8",
                "dataset_version": "2026-12-15.sha256:test",
                "latest_price_period": "2026-Q3",
                "latest_price_eur": "82.32",
                "cn_2027_correlation_effective_date": "2027-01-01",
            }
        )
        out = io.StringIO()
        with redirect_stdout(out):
            rc = arriostra_cbam.main(["health"])
        self.assertEqual(rc, 0)
        self.assertIn("0.1.8", out.getvalue())
        self.assertIn("2026-Q3", out.getvalue())

    @patch("urllib.request.urlopen")
    def test_scope_anonymous_no_api_key_header_and_cn2027(self, mock_urlopen: MagicMock) -> None:
        mock_urlopen.return_value = _mock_response(
            {
                "meta": {"dataset_version": "2026-12-15.sha256:test"},
                "data": {
                    "normalized_code": "73089059",
                    "in_scope": True,
                    "annex_i_covered": True,
                    "sector": "iron_and_steel",
                    "quantity_unit": "tonnes",
                    "emissions_boundary": "direct_only",
                    "de_minimis_50t": {
                        "recommended_taric_document_code": "Y128",
                        "retroactive_full_year_triggered": False,
                    },
                    "cn_2027_migration_status": "split_in_cn_2027",
                    "cn_2027_correlated_codes": ["73089053", "73089058"],
                    "cn_2027_migration_note": "Split into 73089053 / 73089058.",
                },
            }
        )
        out = io.StringIO()
        with redirect_stdout(out):
            rc = arriostra_cbam.main(["scope", "73089059", "--year", "2027"])
        self.assertEqual(rc, 0)
        req = mock_urlopen.call_args[0][0]
        self.assertIn("import_year=2027", req.full_url)
        self.assertIsNone(req.get_header("X-api-key"))
        text = out.getvalue()
        self.assertIn("split_in_cn_2027", text)
        self.assertIn("73089053, 73089058", text)
        self.assertIn("CC BY 4.0", text)

    def test_calculate_requires_api_key(self) -> None:
        err = io.StringIO()
        with patch.dict("os.environ", {"ARRIOSTRA_API_KEY": ""}, clear=False), redirect_stderr(err):
            rc = arriostra_cbam.main(
                ["calculate", "72071114", "--origin", "TR", "--mass", "100", "--period", "2026-Q3"]
            )
        self.assertEqual(rc, 2)
        self.assertIn("arriostra.com/#beta-key", err.getvalue())

    @patch("urllib.request.urlopen")
    def test_calculate_with_api_key(self, mock_urlopen: MagicMock) -> None:
        mock_urlopen.return_value = _mock_response(
            {
                "meta": {"dataset_version": "2026-12-15.sha256:test"},
                "data": {
                    "scope_and_customs": {
                        "normalized_code": "72071114",
                        "origin_country_iso2": "TR",
                        "de_minimis_50t": {"recommended_taric_document_code": "Y128"},
                    },
                    "certificates_and_financials": {
                        "import_period": "2026-Q3",
                        "certificate_price_eur": "82.32",
                        "certificates_to_surrender": 121,
                        "certificates_unrounded": "121.11",
                        "estimated_cost_eur": "9960.72",
                        "isolated_markup_penalty_eur": "1901.59",
                        "exempt_from_surrender": False,
                    },
                    "multi_year_exposure_simulation": {
                        "projections": [
                            {"year": 2027, "certificates_to_surrender": 140, "estimated_cost_eur": "11524.80"}
                        ]
                    },
                },
            }
        )
        out = io.StringIO()
        with redirect_stdout(out):
            rc = arriostra_cbam.main(
                [
                    "--api-key",
                    "test_key_placeholder",
                    "calculate",
                    "72071114",
                    "--origin",
                    "TR",
                    "--mass",
                    "100",
                    "--period",
                    "2026-Q3",
                ]
            )
        self.assertEqual(rc, 0)
        req = mock_urlopen.call_args[0][0]
        self.assertEqual(req.get_header("X-api-key"), "test_key_placeholder")
        self.assertIn("9960.72 EUR", out.getvalue())
        self.assertIn("2027: 140 certs", out.getvalue())

    @patch("urllib.request.urlopen")
    def test_scope_handles_429_problem_detail(self, mock_urlopen: MagicMock) -> None:
        problem = json.dumps(
            {
                "status": 429,
                "error": "rate_limit_exceeded",
                "detail": "Public Beta unauthenticated limit reached.",
                "beta_key_url": "https://arriostra.com/#beta-key",
                "waitlist_pro_url": "https://arriostra.com/waitlist",
            }
        ).encode("utf-8")
        mock_urlopen.side_effect = urllib.error.HTTPError(
            "https://cbam.arriostra.com/v1/scope/72071114",
            429,
            "Too Many Requests",
            hdrs={},  # type: ignore[arg-type]
            fp=io.BytesIO(problem),
        )
        err = io.StringIO()
        with redirect_stderr(err):
            rc = arriostra_cbam.main(["scope", "72071114"])
        self.assertEqual(rc, 1)
        self.assertIn("rate_limit_exceeded", err.getvalue())
        self.assertIn("https://arriostra.com/#beta-key", err.getvalue())


if __name__ == "__main__":
    unittest.main()
