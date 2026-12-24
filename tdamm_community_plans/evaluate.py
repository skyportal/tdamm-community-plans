"""Deterministic alert-replay evaluator for TDAMM community observing plans.

Evaluates incoming alert snapshots (e.g. IceCube/KM3NeT neutrino alerts, GW notices,
GRB alerts) against one or more validated community observing plans in priority order,
enforcing mutual exclusion and producing a gate-by-gate pass/fail audit trail.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .resolve import load_plan, resolve_plan
from .validate import PLANS_ROOT, REPO_ROOT, validate_plan
from .visibility import OBSERVATORIES, assess_point_observability

ALERTS_ROOT = REPO_ROOT / "examples" / "alerts"


@dataclass
class GateCheck:
    """Single trigger criterion evaluation result."""

    name: str
    passed: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass
class PlanEvaluation:
    """Evaluation trace for a single observing plan against an alert."""

    plan_id: str
    title: str
    priority_rank: int
    matched: bool
    outcome: str = ""  # "pass" | "notify" | "fail"
    matched_tier_id: str | None = None
    advisory_reason: str | None = None
    skipped_reason: str | None = None
    checks: list[GateCheck] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.outcome:
            self.outcome = "pass" if self.matched else "fail"

    @property
    def failed_checks(self) -> list[GateCheck]:
        return [c for c in self.checks if not c.passed]

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "title": self.title,
            "priority_rank": self.priority_rank,
            "matched": self.matched,
            "outcome": self.outcome,
            "matched_tier_id": self.matched_tier_id,
            "advisory_reason": self.advisory_reason,
            "skipped_reason": self.skipped_reason,
            "checks": [c.to_dict() for c in self.checks],
        }


@dataclass
class AlertEvaluationReport:
    """Aggregated cascade result for one alert across all candidate plans."""

    alert_id: str
    trigger_type: str
    summary: str
    selected_plan_id: str | None
    selected_outcome: str | None = None  # "pass" | "notify" | None
    evaluations: list[PlanEvaluation] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "trigger_type": self.trigger_type,
            "summary": self.summary,
            "selected_plan_id": self.selected_plan_id,
            "selected_outcome": self.selected_outcome,
            "evaluations": [e.to_dict() for e in self.evaluations],
        }


@dataclass
class NotificationSubscription:
    """User subscription for pass, notify (human decision), fail, or both trigger outcomes on a single plan."""

    subscriber: str
    plan_id: str
    notify_on: str = "pass"  # "pass" | "notify" | "fail" | "both"
    channels: list[str] = field(default_factory=lambda: ["skyportal_in_app"])

    def matches(self, outcome_or_passed: str | bool) -> bool:
        outcome = (
            ("pass" if outcome_or_passed else "fail")
            if isinstance(outcome_or_passed, bool)
            else str(outcome_or_passed).lower()
        )
        if self.notify_on == "both":
            return True
        if self.notify_on == "pass":
            return outcome in ("pass", "notify")
        if self.notify_on == "notify":
            return outcome == "notify"
        if self.notify_on == "fail":
            return outcome == "fail"
        return False


@dataclass
class NotificationDispatch:
    """Resolved notification to deliver to a subscriber for a plan evaluation."""

    subscriber: str
    plan_id: str
    alert_id: str
    outcome: str  # "pass" | "notify" | "fail"
    channels: list[str]
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "subscriber": self.subscriber,
            "plan_id": self.plan_id,
            "alert_id": self.alert_id,
            "outcome": self.outcome,
            "channels": self.channels,
            "message": self.message,
        }


def resolve_notification_dispatches(
    report: AlertEvaluationReport,
    subscriptions: list[NotificationSubscription],
) -> list[NotificationDispatch]:
    """Compute which per-plan subscribers should be notified for an alert evaluation."""
    eval_by_plan = {ev.plan_id: ev for ev in report.evaluations}
    dispatches: list[NotificationDispatch] = []
    for sub in subscriptions:
        ev = eval_by_plan.get(sub.plan_id)
        if ev is None or ev.skipped_reason is not None:
            continue
        if not sub.matches(ev.outcome):
            continue
        if ev.outcome == "pass":
            outcome = "pass"
            msg = (
                f"[{report.alert_id}] PASSED {ev.plan_id} "
                f"(all {len(ev.checks)} trigger gates satisfied)"
            )
        elif ev.outcome == "notify":
            outcome = "notify"
            reason = ev.advisory_reason or "human decision requested"
            msg = f"[{report.alert_id}] NOTIFY {ev.plan_id} — {reason}"
        else:
            outcome = "fail"
            reasons = "; ".join(f"{c.name}: {c.detail}" for c in ev.failed_checks)
            msg = f"[{report.alert_id}] FAILED {ev.plan_id} — {reasons}"
        dispatches.append(
            NotificationDispatch(
                subscriber=sub.subscriber,
                plan_id=ev.plan_id,
                alert_id=report.alert_id,
                outcome=outcome,
                channels=list(sub.channels),
                message=msg,
            )
        )
    return dispatches


def check_expected_outcome(
    alert: dict[str, Any],
    report: AlertEvaluationReport,
) -> list[str]:
    """Verify a replay report matches expected_plan_id, optional expected_outcome, and expected_failed_gates."""
    errors: list[str] = []
    if "expected_plan_id" in alert and report.selected_plan_id != alert["expected_plan_id"]:
        errors.append(
            f"{report.alert_id}: expected selected_plan_id={alert['expected_plan_id']!r}, "
            f"got {report.selected_plan_id!r}"
        )
    if "expected_outcome" in alert and report.selected_outcome != alert["expected_outcome"]:
        errors.append(
            f"{report.alert_id}: expected selected_outcome={alert['expected_outcome']!r}, "
            f"got {report.selected_outcome!r}"
        )
    expected_gates = alert.get("expected_failed_gates")
    if isinstance(expected_gates, dict):
        by_id = {ev.plan_id: ev for ev in report.evaluations}
        for plan_id, req_gates in expected_gates.items():
            ev = by_id.get(plan_id)
            if ev is None:
                errors.append(f"{report.alert_id}: expected evaluation for plan {plan_id!r} not found")
                continue
            actual_failed = {c.name for c in ev.failed_checks}
            missing = [g for g in req_gates if g not in actual_failed]
            if missing:
                errors.append(
                    f"{report.alert_id} [{plan_id}]: expected failed gates {missing} "
                    f"(actual failed: {sorted(actual_failed)})"
                )
    return errors


def _primary_site_for_plan(plan: dict[str, Any]) -> str:
    for step in plan.get("steps") or []:
        fid = (step.get("facility") or {}).get("facility_id")
        if fid in OBSERVATORIES:
            return fid
    return "rubin"


def evaluate_alert_against_plan(
    alert: dict[str, Any],
    plan: dict[str, Any],
    *,
    site: str | None = None,
    twilight_deg: float = -12.0,
) -> PlanEvaluation:
    """Evaluate a single alert dict against one plan's trigger criteria.

    Stage 1 observability: when ``ra_deg``, ``dec_deg``, and ``event_time_utc`` are
    present on ``alert`` and ``min_airmass`` / ``observable_duration_minutes`` /
    ``galactic_latitude_deg`` are not explicitly overridden, computes them from
    spherical-astronomy ephemerides for the plan's primary ground observatory.
    """
    trigger = plan["trigger"]
    criteria = trigger.get("criteria") or {}
    checks: list[GateCheck] = []

    effective_alert = dict(alert)
    ephemeris_tag = ""
    if (
        "ra_deg" in alert
        and "dec_deg" in alert
        and "event_time_utc" in alert
        and (
            "min_airmass" not in alert
            or "observable_duration_minutes" not in alert
            or "galactic_latitude_deg" not in alert
        )
    ):
        resolved_site = site or _primary_site_for_plan(plan)
        vis = assess_point_observability(
            float(alert["ra_deg"]),
            float(alert["dec_deg"]),
            alert["event_time_utc"],
            site=resolved_site,
            max_airmass=float(criteria.get("max_airmass", 2.0)),
            twilight_deg=twilight_deg,
            window_hours=float(criteria.get("observable_within_hours", 24.0)),
        )
        effective_alert.setdefault("min_airmass", vis.min_airmass)
        effective_alert.setdefault(
            "observable_duration_minutes", vis.observable_duration_minutes
        )
        effective_alert.setdefault("galactic_latitude_deg", vis.galactic_latitude_deg)
        ephemeris_tag = (
            f" [Stage 1 ephemeris @ {vis.site}, twilight={twilight_deg:g} deg"
            + (f", best={vis.best_time_utc}" if vis.best_time_utc else "")
            + "]"
        )
    alert = effective_alert

    # 1. Trigger type match
    a_type = alert.get("trigger_type")
    p_type = trigger["trigger_type"]
    checks.append(
        GateCheck(
            name="trigger_type",
            passed=(a_type == p_type),
            detail=f"alert={a_type} vs plan={p_type}",
        )
    )

    # 2. Notice stage & retraction guard
    notice_stages = trigger.get("notice_stage") or []
    if "retraction_excluded" in notice_stages:
        retracted = bool(alert.get("retracted", False))
        checks.append(
            GateCheck(
                name="not_retracted",
                passed=(not retracted),
                detail="retracted=True (must abort/skip)" if retracted else "not retracted",
            )
        )
    allowed_stages = [s for s in notice_stages if s != "retraction_excluded"]
    if allowed_stages and "notice_stage" in alert:
        stage = alert["notice_stage"]
        checks.append(
            GateCheck(
                name="notice_stage",
                passed=(stage in allowed_stages),
                detail=f"stage={stage} in {allowed_stages}",
            )
        )

    # 3. Alert stream filter (e.g. ICECUBE_Astrotrack_GOLD)
    allowed_streams = trigger.get("alert_streams") or []
    if allowed_streams and "alert_stream" in alert:
        stream = alert["alert_stream"]
        checks.append(
            GateCheck(
                name="alert_stream",
                passed=(stream in allowed_streams),
                detail=f"stream={stream} in {allowed_streams}",
            )
        )

    # 4. Data-quality flag
    if criteria.get("exclude_data_quality_issues"):
        dq = bool(alert.get("has_data_quality_issues", False))
        checks.append(
            GateCheck(
                name="data_quality",
                passed=(not dq),
                detail="data-quality flag set" if dq else "no data-quality issues",
            )
        )

    # 5. Astrophysical probability (strictly respecting p_astro_metric vs. signalness)
    if "min_p_astro" in criteria:
        metric = criteria.get("p_astro_metric", "p_astro")
        other_metric = "signalness" if metric == "p_astro" else "p_astro"
        thresh = criteria["min_p_astro"]
        val = alert.get(metric)
        other_val = alert.get(other_metric)
        note = (
            f" ({other_metric}={other_val:g} ignored per p_astro_metric='{metric}')"
            if other_val is not None
            else ""
        )
        if val is None:
            checks.append(
                GateCheck(
                    name=f"min_p_astro[{metric}]",
                    passed=False,
                    detail=f"{metric} missing (need >= {thresh:g}){note}",
                )
            )
        else:
            ok = val >= thresh
            op = ">=" if ok else "<"
            checks.append(
                GateCheck(
                    name=f"min_p_astro[{metric}]",
                    passed=ok,
                    detail=f"{metric}={val:g} {op} {thresh:g}{note}",
                )
            )

    # 6. Particle / photon energy threshold
    if "min_energy_tev" in criteria:
        min_e = criteria["min_energy_tev"]
        e_val = alert.get("energy_tev")
        if e_val is None:
            checks.append(
                GateCheck(
                    name="min_energy_tev",
                    passed=False,
                    detail=f"energy_tev missing (need >= {min_e:g} TeV)",
                )
            )
        else:
            ok = e_val >= min_e
            op = ">=" if ok else "<"
            checks.append(
                GateCheck(
                    name="min_energy_tev",
                    passed=ok,
                    detail=f"energy={e_val:g} TeV {op} {min_e:g} TeV",
                )
            )

    # 7. False alarm rate
    if "max_far_hz" in criteria and "far_hz" in alert:
        far = alert["far_hz"]
        max_far = criteria["max_far_hz"]
        ok = far <= max_far
        checks.append(
            GateCheck(
                name="max_far_hz",
                passed=ok,
                detail=f"FAR={far:.2e} Hz {'<=' if ok else '>'} {max_far:.2e} Hz",
            )
        )

    # 8. Observable probability / single-pointing containment
    if "min_observable_probability" in criteria:
        min_pobs = criteria["min_observable_probability"]
        pobs = alert.get("observable_probability")
        metric = criteria.get("area_metric", "full_90")
        if pobs is None:
            checks.append(
                GateCheck(
                    name="min_observable_probability",
                    passed=False,
                    detail=f"observable_probability missing (need >= {min_pobs:g} for {metric})",
                )
            )
        else:
            ok = pobs >= min_pobs
            checks.append(
                GateCheck(
                    name="min_observable_probability",
                    passed=ok,
                    detail=f"P_obs({metric})={pobs:g} {'>=' if ok else '<'} {min_pobs:g}",
                )
            )

    # 9. Localization area bounds
    if "min_area_deg2" in criteria and "area_deg2" in alert:
        area = alert["area_deg2"]
        lo = criteria["min_area_deg2"]
        ok = area >= lo
        checks.append(
            GateCheck(
                name="min_area_deg2",
                passed=ok,
                detail=f"area={area:g} deg^2 {'>=' if ok else '<'} {lo:g} deg^2",
            )
        )
    if "max_area_deg2" in criteria and "area_deg2" in alert:
        area = alert["area_deg2"]
        hi = criteria["max_area_deg2"]
        ok = area <= hi
        checks.append(
            GateCheck(
                name="max_area_deg2",
                passed=ok,
                detail=f"area={area:g} deg^2 {'<=' if ok else '>'} {hi:g} deg^2",
            )
        )

    # 10. Galactic latitude cuts
    if "min_galactic_latitude_deg" in criteria:
        min_b = criteria["min_galactic_latitude_deg"]
        b_val = alert.get("galactic_latitude_deg")
        if b_val is None:
            checks.append(
                GateCheck(
                    name="min_galactic_latitude_deg",
                    passed=False,
                    detail=f"galactic_latitude_deg missing (need |b| > {min_b:g} deg)",
                )
            )
        else:
            abs_b = abs(b_val)
            ok = abs_b > min_b
            checks.append(
                GateCheck(
                    name="min_galactic_latitude_deg",
                    passed=ok,
                    detail=f"|b|={abs_b:.2f} deg {'>' if ok else '<='} {min_b:g} deg{ephemeris_tag}",
                )
            )

    if "max_galactic_latitude_deg" in criteria and "galactic_latitude_deg" in alert:
        max_b = criteria["max_galactic_latitude_deg"]
        abs_b = abs(alert["galactic_latitude_deg"])
        ok = abs_b <= max_b
        checks.append(
            GateCheck(
                name="max_galactic_latitude_deg",
                passed=ok,
                detail=f"|b|={abs_b:.2f} deg {'<=' if ok else '>'} {max_b:g} deg{ephemeris_tag}",
            )
        )

    # 11. Airmass & observable duration gates (Stage 1 fast observability)
    if "max_airmass" in criteria:
        max_am = criteria["max_airmass"]
        min_am = alert.get("min_airmass")
        if min_am is None:
            checks.append(
                GateCheck(
                    name="max_airmass",
                    passed=False,
                    detail=f"target never rises above horizon during dark window (need airmass < {max_am:g}){ephemeris_tag}",
                )
            )
        else:
            ok = min_am < max_am
            checks.append(
                GateCheck(
                    name="max_airmass",
                    passed=ok,
                    detail=f"min_airmass={min_am:.2f} {'<' if ok else '>='} {max_am:g}{ephemeris_tag}",
                )
            )

    if "min_observable_duration_minutes" in criteria:
        min_dur = criteria["min_observable_duration_minutes"]
        dur = alert.get("observable_duration_minutes")
        if dur is None:
            checks.append(
                GateCheck(
                    name="min_observable_duration_minutes",
                    passed=False,
                    detail=f"observable_duration_minutes missing (need >= {min_dur:g} min)",
                )
            )
        else:
            ok = dur >= min_dur
            checks.append(
                GateCheck(
                    name="min_observable_duration_minutes",
                    passed=ok,
                    detail=f"observable_duration={dur:g} min {'>=' if ok else '<'} {min_dur:g} min{ephemeris_tag}",
                )
            )

    # 12. Multi-messenger coincidence gate (e.g. Neutrino + GW/GRB)
    mm = criteria.get("multi_messenger_coincidence")
    if isinstance(mm, dict) and mm.get("required"):
        coinc = alert.get("coincident_trigger")
        if not isinstance(coinc, dict):
            checks.append(
                GateCheck(
                    name="multi_messenger_coincidence",
                    passed=False,
                    detail="no coincident external trigger present",
                )
            )
        else:
            partners = mm.get("partner_messengers") or []
            partner_ok = (not partners) or (coinc.get("messenger") in partners)
            max_dt = mm.get("max_dt_seconds")
            dt = coinc.get("dt_seconds")
            dt_ok = (max_dt is None) or (dt is not None and abs(dt) <= max_dt)
            spatial_ok = (not mm.get("require_spatial_overlap", True)) or bool(
                coinc.get("spatial_overlap_90", False)
            )
            arcmin_ok = (not mm.get("exclude_if_arcmin_localized", False)) or (
                not bool(coinc.get("arcmin_localized", False))
            )
            all_mm_ok = partner_ok and dt_ok and spatial_ok and arcmin_ok
            detail_parts = [
                f"partner={coinc.get('messenger')}",
                f"|dt|={abs(dt):g}s" if dt is not None else "dt=missing",
                f"overlap_90={coinc.get('spatial_overlap_90', False)}",
            ]
            if mm.get("exclude_if_arcmin_localized"):
                detail_parts.append(f"arcmin_localized={coinc.get('arcmin_localized', False)}")
            checks.append(
                GateCheck(
                    name="multi_messenger_coincidence",
                    passed=all_mm_ok,
                    detail=", ".join(detail_parts),
                )
            )

    matched = all(c.passed for c in checks)
    matched_tier_id: str | None = None
    matched_tier: dict[str, Any] | None = None
    if matched and trigger.get("tiers"):
        area_val = alert.get("area_deg2")
        if area_val is None:
            area_val = alert.get("observable_area_90_deg2") or alert.get("area_90_deg2")
        dist_val = alert.get("distance_mpc")
        for tier in trigger.get("tiers") or []:
            if "min_area_deg2" in tier and (area_val is None or area_val <= tier["min_area_deg2"]):
                continue
            if "max_area_deg2" in tier and (area_val is None or area_val > tier["max_area_deg2"]):
                continue
            if "max_distance_mpc" in tier and (
                dist_val is None or dist_val > tier["max_distance_mpc"]
            ):
                continue
            matched_tier = tier
            matched_tier_id = tier["tier_id"]
            break

    gov = plan.get("governance") or {}
    act_mode = gov.get("activation_mode", "automatic")
    advisory_body = gov.get("advisory_body") or "Advisory Board"
    advisory_reason: str | None = None
    if not matched:
        outcome = "fail"
    elif matched_tier is not None and matched_tier.get("requires_advisory_board"):
        outcome = "notify"
        advisory_reason = f"tier '{matched_tier_id}' requires {advisory_body} decision"
    elif act_mode in {"advisory_board_vetted", "notify_only"}:
        outcome = "notify"
        advisory_reason = f"{act_mode} ({advisory_body} decision requested)"
    else:
        outcome = "pass"

    return PlanEvaluation(
        plan_id=plan["plan_id"],
        title=plan["title"],
        priority_rank=int(trigger.get("priority_rank", 99)),
        matched=matched,
        outcome=outcome,
        matched_tier_id=matched_tier_id,
        advisory_reason=advisory_reason,
        checks=checks,
    )


def evaluate_alert(
    alert: dict[str, Any],
    plans: list[dict[str, Any]],
) -> AlertEvaluationReport:
    """Evaluate an alert across all matching-stream plans in priority order with mutual exclusion."""
    a_type = str(alert.get("trigger_type", "unknown"))
    matching_stream_plans = [
        p for p in plans if p["trigger"]["trigger_type"] == a_type and p.get("enabled", True)
    ]
    ordered = sorted(
        matching_stream_plans,
        key=lambda p: (int(p["trigger"].get("priority_rank", 99)), p["plan_id"]),
    )

    claimed_plan_id: str | None = None
    claimed_outcome: str | None = None
    claimed_exclusions: set[str] = set()
    evaluations: list[PlanEvaluation] = []

    for plan in ordered:
        pid = plan["plan_id"]
        plan_exclusions = set(plan["trigger"].get("mutually_exclusive_with") or [])
        if claimed_plan_id is not None and (
            pid in claimed_exclusions or claimed_plan_id in plan_exclusions
        ):
            evaluations.append(
                PlanEvaluation(
                    plan_id=pid,
                    title=plan["title"],
                    priority_rank=int(plan["trigger"].get("priority_rank", 99)),
                    matched=False,
                    outcome="fail",
                    skipped_reason=f"Superseded by higher-priority plan '{claimed_plan_id}'",
                )
            )
            continue

        ev = evaluate_alert_against_plan(alert, plan)
        evaluations.append(ev)
        if ev.matched and claimed_plan_id is None:
            claimed_plan_id = pid
            claimed_outcome = ev.outcome
            claimed_exclusions = plan_exclusions

    return AlertEvaluationReport(
        alert_id=str(alert.get("alert_id", "unnamed-alert")),
        trigger_type=a_type,
        summary=str(alert.get("summary", "")),
        selected_plan_id=claimed_plan_id,
        selected_outcome=claimed_outcome,
        evaluations=evaluations,
    )


def format_report_text(report: AlertEvaluationReport) -> str:
    """Format an AlertEvaluationReport as a readable CLI audit trail."""
    if report.selected_plan_id and report.selected_outcome == "notify":
        decision = f"NOTIFY (human decision) -> {report.selected_plan_id}"
    elif report.selected_plan_id:
        decision = f"TRIGGER -> {report.selected_plan_id}"
    else:
        decision = "NO TRIGGER (all candidate plans rejected)"
    lines = [
        f"=== Alert: {report.alert_id} ({report.trigger_type}) ===",
    ]
    if report.summary:
        lines.append(f"Summary:  {report.summary}")
    lines.append(f"Decision: {decision}")
    for ev in report.evaluations:
        if ev.skipped_reason:
            lines.append(f"  [SKIP] P{ev.priority_rank} {ev.plan_id}: {ev.skipped_reason}")
            continue
        if ev.outcome == "notify":
            tag = "NOTIFY"
            suffix = f" ({ev.advisory_reason})" if ev.advisory_reason else ""
        elif ev.outcome == "pass":
            tag = "PASS"
            suffix = ""
        else:
            tag = "FAIL"
            suffix = ""
        lines.append(f"  [{tag}] P{ev.priority_rank} {ev.plan_id}{suffix}")
        for chk in ev.checks:
            mark = "ok  " if chk.passed else "FAIL"
            lines.append(f"       - {mark} {chk.name}: {chk.detail}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Replay alert JSON snapshots against TDAMM community observing plans."
    )
    parser.add_argument(
        "alerts",
        nargs="+",
        type=Path,
        help="Path(s) to alert JSON snapshot files (e.g. examples/alerts/*.json).",
    )
    parser.add_argument(
        "--plans-dir",
        type=Path,
        default=PLANS_ROOT,
        help="Directory containing validated community observing plan JSON files.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON output.",
    )
    parser.add_argument(
        "--check-expected",
        action="store_true",
        help="Exit non-zero if any replayed alert diverges from expected_plan_id or expected_failed_gates.",
    )
    args = parser.parse_args(argv)

    plans: list[dict[str, Any]] = []
    for ppath in sorted(args.plans_dir.rglob("*.json")):
        plan = load_plan(ppath)
        vrep = validate_plan(plan)
        if not vrep.ok:
            print(f"ERROR: invalid plan {ppath}: {vrep.errors}", file=sys.stderr)
            return 2
        plans.append(plan)

    reports: list[AlertEvaluationReport] = []
    assertion_errors: list[str] = []
    for apath in args.alerts:
        alert = json.loads(apath.read_text(encoding="utf-8"))
        report = evaluate_alert(alert, plans)
        reports.append(report)
        if args.check_expected:
            assertion_errors.extend(check_expected_outcome(alert, report))

    if args.as_json:
        print(json.dumps([r.to_dict() for r in reports], indent=2))
    else:
        print("\n\n".join(format_report_text(r) for r in reports))

    if assertion_errors:
        for err in assertion_errors:
            print(f"ASSERTION FAILED: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
