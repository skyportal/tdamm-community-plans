"""Tests for real-world alert replay evaluation against TDAMM community observing plans."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tdamm_community_plans.evaluate import (
    ALERTS_ROOT,
    NotificationSubscription,
    check_expected_outcome,
    evaluate_alert,
    format_report_text,
    main as evaluate_main,
    resolve_notification_dispatches,
)
from tdamm_community_plans.resolve import load_plan
from tdamm_community_plans.validate import PLANS_ROOT

ALL_PLANS = [load_plan(p) for p in sorted(PLANS_ROOT.rglob("*.json"))]
ALL_ALERTS = sorted(ALERTS_ROOT.glob("*.json"))


@pytest.mark.parametrize("alert_path", ALL_ALERTS)
def test_example_alert_fixtures_match_expected_plan(alert_path: Path) -> None:
    alert = json.loads(alert_path.read_text(encoding="utf-8"))
    report = evaluate_alert(alert, ALL_PLANS)
    assert check_expected_outcome(alert, report) == []
    assert report.selected_plan_id == alert["expected_plan_id"]
    rendered = format_report_text(report)
    assert alert["alert_id"] in rendered


def test_cli_check_expected_passes_on_all_fixtures() -> None:
    rc = evaluate_main([*(str(p) for p in ALL_ALERTS), "--check-expected"])
    assert rc == 0


def test_per_plan_pass_fail_both_notification_subscriptions() -> None:
    subs = [
        NotificationSubscription(
            subscriber="observer@example.org",
            plan_id="rubin-neutrino-standard",
            notify_on="pass",
            channels=["skyportal_in_app", "email"],
        ),
        NotificationSubscription(
            subscriber="duty-astronomer@example.org",
            plan_id="rubin-neutrino-standard",
            notify_on="fail",
            channels=["skyportal_in_app", "slack"],
        ),
        NotificationSubscription(
            subscriber="lead@example.org",
            plan_id="rubin-neutrino-standard",
            notify_on="both",
            channels=["skyportal_in_app", "email", "slack"],
        ),
    ]

    # Failed real alert (IC-143479_9218586 / IceCube-261113A) notifies 'fail' and 'both', NOT 'pass'
    ic_pastro = json.loads((ALERTS_ROOT / "icecube-143479-9218586.json").read_text(encoding="utf-8"))
    rep_fail = evaluate_alert(ic_pastro, ALL_PLANS)
    dispatches_fail = resolve_notification_dispatches(rep_fail, subs)
    assert {d.subscriber for d in dispatches_fail} == {
        "duty-astronomer@example.org",
        "lead@example.org",
    }
    assert all(d.outcome == "fail" and "signalness=0.401 ignored" in d.message for d in dispatches_fail)

    # Failed real alert (IC-143692_14408804 computed from RA=225.02, Dec=-23.52) notifies 'fail' and 'both' with Stage 1 ephemeris airmass reason
    ic_am = json.loads((ALERTS_ROOT / "icecube-143692-14408804.json").read_text(encoding="utf-8"))
    rep_am = evaluate_alert(ic_am, ALL_PLANS)
    dispatches_am = resolve_notification_dispatches(rep_am, subs)
    assert {d.subscriber for d in dispatches_am} == {
        "duty-astronomer@example.org",
        "lead@example.org",
    }
    assert all(
        d.outcome == "fail"
        and "Stage 1 ephemeris @ rubin" in d.message
        and "max_airmass" in d.message
        for d in dispatches_am
    )

    # Passing real alert (IceCube-260708A) notifies 'pass' and 'both', NOT 'fail'
    ic_pass = json.loads((ALERTS_ROOT / "icecube-260708a.json").read_text(encoding="utf-8"))
    rep_pass = evaluate_alert(ic_pass, ALL_PLANS)
    dispatches_pass = resolve_notification_dispatches(rep_pass, subs)
    assert {d.subscriber for d in dispatches_pass} == {
        "observer@example.org",
        "lead@example.org",
    }
    assert all(d.outcome == "pass" and "PASSED rubin-neutrino-standard" in d.message for d in dispatches_pass)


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
    """Real Dec 23, 2026 event: Stage 1 ephemerides from Cerro Pachon give min_airmass > 2.0 -> NO TRIGGER."""
    alert = json.loads((ALERTS_ROOT / "icecube-143692-14408804.json").read_text(encoding="utf-8"))
    assert "min_airmass" not in alert  # computed purely from RA/Dec/event_time_utc
    report = evaluate_alert(alert, ALL_PLANS)

    assert report.selected_plan_id is None
    std = next(ev for ev in report.evaluations if ev.plan_id == "rubin-neutrino-standard")
    failed = {c.name: c.detail for c in std.failed_checks}
    assert "max_airmass" in failed
    assert "Stage 1 ephemeris @ rubin" in failed["max_airmass"]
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


def test_advisory_board_and_notify_only_outcomes() -> None:
    """Advisory-board-vetted and notify_only plans emit outcome='notify' (human decision)."""
    from copy import deepcopy

    from tdamm_community_plans.skyportal import compile_to_skyportal
    from tdamm_community_plans.validate import validate_plan
    from tdamm_community_plans.visualize import render_plan_markdown

    burst_plan = next(p for p in ALL_PLANS if p["plan_id"] == "rubin-gw-unidentified-burst")
    gw_alert = {
        "alert_id": "S260701burst",
        "trigger_type": "gw",
        "notice_stage": "initial",
        "retracted": False,
        "area_deg2": 45.0,
        "observable_probability": 0.85,
        "far_hz": 1e-10,
        "expected_plan_id": "rubin-gw-unidentified-burst",
        "expected_outcome": "notify",
    }
    report = evaluate_alert(gw_alert, [burst_plan])
    assert report.selected_plan_id == "rubin-gw-unidentified-burst"
    assert report.selected_outcome == "notify"
    assert check_expected_outcome(gw_alert, report) == []
    ev = report.evaluations[0]
    assert ev.matched is True
    assert ev.outcome == "notify"
    assert ev.matched_tier_id == "gold"
    assert "Rubin ToO Advisory Board" in (ev.advisory_reason or "")
    rendered = format_report_text(report)
    assert "NOTIFY (human decision) -> rubin-gw-unidentified-burst" in rendered
    assert "[NOTIFY]" in rendered

    # Subscription routing: notify, pass, and both receive 'notify'; fail does not
    subs = [
        NotificationSubscription("board@example.org", "rubin-gw-unidentified-burst", notify_on="notify"),
        NotificationSubscription("pass@example.org", "rubin-gw-unidentified-burst", notify_on="pass"),
        NotificationSubscription("fail@example.org", "rubin-gw-unidentified-burst", notify_on="fail"),
        NotificationSubscription("both@example.org", "rubin-gw-unidentified-burst", notify_on="both"),
    ]
    dispatches = resolve_notification_dispatches(report, subs)
    assert {d.subscriber for d in dispatches} == {
        "board@example.org",
        "pass@example.org",
        "both@example.org",
    }
    assert all(d.outcome == "notify" and "NOTIFY rubin-gw-unidentified-burst" in d.message for d in dispatches)

    # notify-only subscriber does NOT receive automatic 'pass' outcomes
    ic_pass = json.loads((ALERTS_ROOT / "icecube-260708a.json").read_text(encoding="utf-8"))
    rep_auto = evaluate_alert(ic_pass, ALL_PLANS)
    assert rep_auto.selected_outcome == "pass"
    notify_only_sub = [NotificationSubscription("board@example.org", "rubin-neutrino-standard", notify_on="notify")]
    assert resolve_notification_dispatches(rep_auto, notify_only_sub) == []

    # Step-less notify_only plan validates, evaluates to 'notify', compiles with decision_mode='notify_only', and renders
    notify_plan = deepcopy(burst_plan)
    notify_plan["plan_id"] = "rubin-gw-burst-advisory-notify"
    notify_plan["governance"]["activation_mode"] = "notify_only"
    notify_plan["steps"] = []
    notify_plan["trigger"].pop("tiers", None)
    notify_plan["objectives"]["phase_objectives"] = [
        {
            "phase": "search",
            "min_facilities": 1,
            "required_wavelengths": ["optical"],
            "observe_within_hours": 24,
            "results_within_hours": 36,
        }
    ]
    vrep = validate_plan(notify_plan)
    assert vrep.ok, vrep.errors
    rep_notify = evaluate_alert(gw_alert, [notify_plan])
    assert rep_notify.selected_plan_id == "rubin-gw-burst-advisory-notify"
    assert rep_notify.selected_outcome == "notify"
    compiled_notify = compile_to_skyportal(notify_plan, group_id=1)
    assert compiled_notify["decision_mode"] == "notify_only"
    assert compiled_notify["steps"] == []
    assert "Human Decision Only" in render_plan_markdown(notify_plan)

    # Advisory tier (very_large) compiles to SkyPortal with decision_mode='advisory'
    bns_plan = next(p for p in ALL_PLANS if p["plan_id"] == "rubin-gw-bns-ir1")
    compiled_vl = compile_to_skyportal(
        bns_plan,
        group_id=1,
        allocation_map={"rubin": 10},
        broker_filter_map={"boom:rubin-gw-kilonova": 5},
        tier_id="very_large",
        strict=False,
    )
    assert compiled_vl["decision_mode"] == "advisory"
    assert all(s["require_approval"] is True and s["auto_send"] is False for s in compiled_vl["steps"])
