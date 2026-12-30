from __future__ import annotations

import io
import json
import sys
import tempfile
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
                "api_version": "0.2.0",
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
        self.assertIn("0.2.0", out.getvalue())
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

    @patch("urllib.request.urlopen")
    def test_calculate_electricity_mwh_and_ecb_fx_flags(self, mock_urlopen: MagicMock) -> None:
        mock_urlopen.return_value = _mock_response(
            {
                "meta": {"dataset_version": "2026-12-30.sha256:test"},
                "data": {
                    "scope_and_customs": {
                        "normalized_code": "27160000",
                        "origin_country_iso2": "GB",
                    },
                    "article_9_carbon_price_deduction": {
                        "original_currency": "GBP",
                        "ecb_fx_rate_per_eur": "0.8467",
                        "ecb_fx_reference_year": 2025,
                    },
                    "certificates_and_financials": {
                        "import_period": "2026-Q3",
                        "certificate_price_eur": "82.32",
                        "certificates_to_surrender": 20,
                        "certificates_unrounded": "20.00",
                        "estimated_cost_eur": "1646.40",
                        "isolated_markup_penalty_eur": "0.00",
                        "exempt_from_surrender": False,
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
                    "27160000",
                    "--origin",
                    "GB",
                    "--quantity-mwh",
                    "50",
                    "--emission-factor",
                    "0.40",
                    "--period",
                    "2026-Q3",
                    "--method",
                    "actual_emissions",
                    "--carbon-price-local",
                    "10",
                    "--currency",
                    "gbp",
                ]
            )
        self.assertEqual(rc, 0)
        req = mock_urlopen.call_args[0][0]
        sent = json.loads(req.data.decode("utf-8"))
        self.assertNotIn("net_mass_t", sent)
        self.assertEqual(sent["quantity_mwh"], "50")
        self.assertEqual(sent["electricity_emission_factor_tco2e_per_mwh"], "0.40")
        self.assertEqual(sent["carbon_price_paid_local_per_tco2e"], "10")
        self.assertEqual(sent["carbon_price_currency"], "GBP")
        text = out.getvalue()
        self.assertIn("50 MWh", text)
        self.assertIn("ECB FX:", text)
        self.assertIn("0.8467", text)

    def test_calculate_rejects_missing_or_both_quantity_flags(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc_missing = arriostra_cbam.main(
                [
                    "--api-key",
                    "test_key_placeholder",
                    "calculate",
                    "72071114",
                    "--origin",
                    "TR",
                    "--period",
                    "2026-Q3",
                ]
            )
        self.assertEqual(rc_missing, 2)
        err2 = io.StringIO()
        with redirect_stderr(err2):
            rc_both = arriostra_cbam.main(
                [
                    "--api-key",
                    "test_key_placeholder",
                    "calculate",
                    "72071114",
                    "--origin",
                    "TR",
                    "--mass",
                    "10",
                    "--quantity-mwh",
                    "5",
                    "--period",
                    "2026-Q3",
                ]
            )
        self.assertEqual(rc_both, 2)
        err3 = io.StringIO()
        with redirect_stderr(err3):
            rc_fx = arriostra_cbam.main(
                [
                    "--api-key",
                    "test_key_placeholder",
                    "calculate",
                    "72071114",
                    "--origin",
                    "TR",
                    "--mass",
                    "10",
                    "--period",
                    "2026-Q3",
                    "--carbon-price-local",
                    "12",
                ]
            )
        self.assertEqual(rc_fx, 2)

    def test_validate_requires_api_key(self) -> None:
        err = io.StringIO()
        with patch.dict("os.environ", {"ARRIOSTRA_API_KEY": ""}, clear=False), redirect_stderr(err):
            rc = arriostra_cbam.main(["validate", "declaration.xml"])
        self.assertEqual(rc, 2)
        self.assertIn("arriostra.com/#beta-key", err.getvalue())

    @patch("urllib.request.urlopen")
    def test_validate_raw_xml_sends_application_xml_and_formats_output(
        self, mock_urlopen: MagicMock
    ) -> None:
        mock_urlopen.return_value = _mock_response(
            {
                "meta": {"dataset_version": "2026-12-30.sha256:test"},
                "data": {
                    "valid": False,
                    "schema_profile": {
                        "profile_id": "transitional_qreport_v18_30",
                        "status": "active",
                    },
                    "xsd_valid": True,
                    "semantic_valid": False,
                    "stats": {
                        "xsd_error_count": 0,
                        "semantic_error_count": 1,
                        "semantic_warning_count": 0,
                    },
                    "diagnostics": [
                        {
                            "severity": "error",
                            "code": "cn_not_in_scope",
                            "xpath": "/QReport/ImportedGood[1]/CNCode",
                            "message": "CN code is outside Annex I scope.",
                        }
                    ],
                },
            }
        )
        xml_bytes = b"<QReport><Header/></QReport>"
        with tempfile.NamedTemporaryFile(suffix=".xml") as tmp:
            tmp.write(xml_bytes)
            tmp.flush()
            out = io.StringIO()
            with redirect_stdout(out):
                rc = arriostra_cbam.main(
                    [
                        "--api-key",
                        "test_key_placeholder",
                        "validate",
                        tmp.name,
                        "--profile",
                        "transitional_qreport_v18_30",
                        "--no-taxud-patches",
                        "--no-semantic-checks",
                        "--max-errors",
                        "25",
                    ]
                )
        self.assertEqual(rc, 0)
        req = mock_urlopen.call_args[0][0]
        self.assertEqual(req.get_header("Content-type"), "application/xml")
        self.assertEqual(req.get_header("X-api-key"), "test_key_placeholder")
        self.assertEqual(req.data, xml_bytes)
        self.assertIn("schema_profile=transitional_qreport_v18_30", req.full_url)
        self.assertIn("apply_taxud_patches=false", req.full_url)
        self.assertIn("run_semantic_checks=false", req.full_url)
        self.assertIn("max_errors=25", req.full_url)
        text = out.getvalue()
        self.assertIn("Valid:          False", text)
        self.assertIn("Profile:        transitional_qreport_v18_30", text)
        self.assertIn("Errors / Warns: 1 / 0", text)
        self.assertIn("/QReport/ImportedGood[1]/CNCode", text)
        self.assertIn("cn_not_in_scope", text)
        self.assertIn("CC BY 4.0", text)

    def test_validate_empty_xml_returns_2(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".xml") as tmp:
            tmp.write(b"   \n")
            tmp.flush()
            err = io.StringIO()
            with redirect_stderr(err):
                rc = arriostra_cbam.main(["--api-key", "test_key_placeholder", "validate", tmp.name])
        self.assertEqual(rc, 2)
        self.assertIn("empty", err.getvalue().lower())


if __name__ == "__main__":
    unittest.main()
