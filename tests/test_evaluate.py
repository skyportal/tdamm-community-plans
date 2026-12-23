"""Tests for real-world alert replay evaluation against TDAMM community observing plans."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tdamm_community_plans.evaluate import (
    ALERTS_ROOT,
    evaluate_alert,
    format_report_text,
)
from tdamm_community_plans.validate import PLANS_ROOT

ALL_PLANS = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(PLANS_ROOT.glob("*.json"))]
ALL_ALERTS = sorted(ALERTS_ROOT.glob("*.json"))


@pytest.mark.parametrize("alert_path", ALL_ALERTS)
def test_example_alert_fixtures_match_expected_plan(alert_path: Path) -> None:
    alert = json.loads(alert_path.read_text(encoding="utf-8"))
    report = evaluate_alert(alert, ALL_PLANS)
    assert report.selected_plan_id == alert["expected_plan_id"]
    rendered = format_report_text(report)
    assert alert["alert_id"] in rendered


def test_ic_143479_rejects_signalness_vs_p_astro_confusion() -> None:
    """Real Nov 14, 2026 event: 8 PeV, signalness=0.401, p_astro=0.38 -> NO TRIGGER."""
    alert = json.loads((ALERTS_ROOT / "icecube-143479-9218586.json").read_text(encoding="utf-8"))
    report = evaluate_alert(alert, ALL_PLANS)

    assert report.selected_plan_id is None
    by_id = {ev.plan_id: ev for ev in report.evaluations}
    assert list(by_id.keys()) == [
        "rubin-neutrino-ehe",
        "rubin-neutrino-coincidence",
        "rubin-neutrino-standard",
    ]

    ehe_failed = {c.name: c.detail for c in by_id["rubin-neutrino-ehe"].failed_checks}
    assert "min_p_astro[p_astro]" in ehe_failed
    assert "signalness=0.401 ignored" in ehe_failed["min_p_astro[p_astro]"]

    std_failed = {c.name: c.detail for c in by_id["rubin-neutrino-standard"].failed_checks}
    assert "min_p_astro[p_astro]" in std_failed
    assert "0.38 < 0.4" in std_failed["min_p_astro[p_astro]"]
    assert "signalness=0.401 ignored" in std_failed["min_p_astro[p_astro]"]


def test_ic_143692_rejects_high_airmass() -> None:
    """Real Dec 23, 2026 event: min_airmass=2.3 > 2.0 -> NO TRIGGER."""
    alert = json.loads((ALERTS_ROOT / "icecube-143692-14408804.json").read_text(encoding="utf-8"))
    report = evaluate_alert(alert, ALL_PLANS)

    assert report.selected_plan_id is None
    std = next(ev for ev in report.evaluations if ev.plan_id == "rubin-neutrino-standard")
    failed = {c.name: c.detail for c in std.failed_checks}
    assert "max_airmass" in failed
    assert "2.3 >= 2" in failed["max_airmass"]
    assert "min_observable_duration_minutes" in failed


def test_icecube_260708a_triggers_standard_plan() -> None:
    """Real Jul 8, 2026 positive control (GCN 45120 / 45134) -> rubin-neutrino-standard."""
    alert = json.loads((ALERTS_ROOT / "icecube-260708a.json").read_text(encoding="utf-8"))
    report = evaluate_alert(alert, ALL_PLANS)
    assert report.selected_plan_id == "rubin-neutrino-standard"


def test_coincidence_plan_wins_over_standard_and_respects_arcmin_exclusion() -> None:
    alert = {
        "alert_id": "IC-Coinc-Test",
        "trigger_type": "neutrino",
        "notice_stage": "initial",
        "retracted": False,
        "has_data_quality_issues": False,
        "alert_stream": "ICECUBE_Astrotrack_GOLD",
        "p_astro": 0.35,
        "energy_tev": 250,
        "observable_probability": 0.95,
        "galactic_latitude_deg": -35.0,
        "min_airmass": 1.3,
        "observable_duration_minutes": 120,
        "coincident_trigger": {
            "messenger": "grb",
            "dt_seconds": 180,
            "spatial_overlap_90": True,
            "arcmin_localized": False,
        },
    }
    report = evaluate_alert(alert, ALL_PLANS)
    assert report.selected_plan_id == "rubin-neutrino-coincidence"
    std = next(ev for ev in report.evaluations if ev.plan_id == "rubin-neutrino-standard")
    assert std.skipped_reason and "rubin-neutrino-coincidence" in std.skipped_reason

    # If the GRB already has an arcmin afterglow localization, coincidence does NOT trigger.
    alert["coincident_trigger"]["arcmin_localized"] = True
    report2 = evaluate_alert(alert, ALL_PLANS)
    assert report2.selected_plan_id is None


def test_retracted_neutrino_is_rejected() -> None:
    alert = json.loads((ALERTS_ROOT / "icecube-260708a.json").read_text(encoding="utf-8"))
    alert["retracted"] = True
    report = evaluate_alert(alert, ALL_PLANS)
    assert report.selected_plan_id is None
