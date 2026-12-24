"""Generate Mermaid decision-tree diagrams, Markdown docs, and an interactive HTML site for campaign plans."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

from .evaluate import ALERTS_ROOT, evaluate_alert
from .resolve import load_plan
from .validate import PLANS_ROOT, REPO_ROOT, discover_plan_paths, validate_plan

PLANS_DIR = PLANS_ROOT
DOCS_PLANS_DIR = REPO_ROOT / "docs" / "plans"

TOPIC_ORDER: tuple[str, ...] = (
    "gw",
    "neutrino",
    "grb",
    "solar-system",
    "galactic-sn",
    "tde",
    "xrb",
)

TOPIC_LABELS: dict[str, str] = {
    "gw": "Gravitational Waves",
    "neutrino": "High-Energy Neutrinos",
    "grb": "Gamma-Ray Bursts",
    "solar-system": "Solar System Objects",
    "galactic-sn": "Galactic Supernovae",
    "tde": "Tidal Disruption Events",
    "xrb": "X-Ray Binaries",
}


def _topic_for_plan(path: Path, plan: dict[str, Any]) -> str:
    try:
        rel = path.resolve().relative_to(PLANS_DIR.resolve())
        if len(rel.parts) >= 2:
            return rel.parts[0]
    except ValueError:
        pass
    return str(plan["trigger"]["trigger_type"]).replace("_", "-")


def _topic_sort_key(topic: str) -> tuple[int, str]:
    try:
        return (TOPIC_ORDER.index(topic), topic)
    except ValueError:
        return (len(TOPIC_ORDER), topic)


def _node_id(prefix: str, raw: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_]", "_", raw)
    return f"{prefix}_{slug}"


def _esc(text: str) -> str:
    """Escape text for safe embedding inside quoted Mermaid node labels."""
    cleaned = str(text).replace('"', "'").replace("\n", " ").strip()
    return cleaned


def _format_minutes(minutes: int) -> str:
    if minutes == 0:
        return "T0"
    if minutes < 120:
        return f"T0+{minutes}m"
    hours = minutes / 60.0
    if hours < 48:
        return f"T0+{hours:g}h"
    days = hours / 24.0
    if days < 120:
        return f"T0+{days:g}d"
    return f"T0+{days / 365.25:.1f}yr"


def _summarize_criteria(trigger: dict[str, Any]) -> list[str]:
    """Convert structured trigger criteria into concise human-readable decision lines."""
    c = trigger.get("criteria") or {}
    lines: list[str] = []

    if trigger.get("alert_streams"):
        lines.append("Streams: " + "/".join(trigger["alert_streams"]))
    if trigger.get("notice_stage"):
        lines.append("Notice: " + "/".join(trigger["notice_stage"]))
    if c.get("exclude_data_quality_issues"):
        lines.append("No DQ issues")
    season = trigger.get("active_season_constraint")
    if season and season != "always":
        lines.append(f"Season: {season}")

    if "max_far_hz" in c:
        far = c["max_far_hz"]
        yr = 1.0 / (far * 3.15576e7)
        lines.append(f"FAR ≤ 1/{yr:.1f} yr ({far:.1e} Hz)")
    if "min_bns_nsbh_prob" in c:
        lines.append(f"P(BNS+NSBH) ≥ {c['min_bns_nsbh_prob'] * 100:g}%")
    if "min_has_ns" in c:
        lines.append(f"HasNS ≥ {c['min_has_ns'] * 100:g}%")
    if "max_has_ns" in c:
        lines.append(f"HasNS ≤ {c['max_has_ns'] * 100:g}%")
    if "min_has_remnant" in c:
        lines.append(f"HasRemnant ≥ {c['min_has_remnant'] * 100:g}%")
    if "min_has_ssm" in c:
        lines.append(f"HasSSM ≥ {c['min_has_ssm'] * 100:g}%")
    if "min_has_mass_gap" in c:
        lines.append(f"HasMassGap ≥ {c['min_has_mass_gap'] * 100:g}%")
    if "max_nsbh_prob" in c:
        lines.append(f"P(NSBH) ≤ {c['max_nsbh_prob'] * 100:g}%")
    if isinstance(c.get("chirp_mass_solar"), dict):
        mc = c["chirp_mass_solar"]
        if "min" in mc and "max" in mc:
            lines.append(f"{mc['min']:g} ≤ M_chirp ≤ {mc['max']:g} Msun")
        elif "max" in mc:
            lines.append(f"M_chirp < {mc['max']:g} Msun")
        elif "min" in mc:
            lines.append(f"M_chirp ≥ {mc['min']:g} Msun")
    if "min_p_astro" in c:
        metric_key = c.get("p_astro_metric", "p_astro")
        lines.append(f"{metric_key} ≥ {c['min_p_astro'] * 100:g}%")
    if "min_energy_tev" in c:
        e = c["min_energy_tev"]
        lines.append(f"E ≥ {e / 1000:g} PeV" if e >= 1000 else f"E ≥ {e:g} TeV")
    if isinstance(c.get("duration_t90_sec"), dict):
        t90 = c["duration_t90_sec"]
        if "min" in t90 and "max" in t90:
            lines.append(f"{t90['min']:g}s ≤ T90 ≤ {t90['max']:g}s")
        elif "min" in t90:
            lines.append(f"T90 > {t90['min']:g}s")
        elif "max" in t90:
            lines.append(f"T90 < {t90['max']:g}s")
    if c.get("require_repeated_flaring"):
        lines.append("OR repeated spatial flaring (24h)")
    if "min_ep_z_mev" in c:
        lines.append(f"E_p,z > {c['min_ep_z_mev']:g} MeV")
    if "min_ml_merger_probability" in c:
        lines.append(f"ML merger Π P_i > {c['min_ml_merger_probability']:g}")
    if c.get("require_high_polarization_flag"):
        lines.append("High polarization flag")

    metric = c.get("area_metric", "full_90")
    area_lbl = {
        "observable_90": "Ω_obs(90%)",
        "full_90": "Ω(90%)",
        "full_50": "Ω(50%)",
        "observable_50": "Ω_obs(50%)",
        "single_pointing_90": "90% in 1 pointing",
    }.get(metric, metric)
    if "min_area_deg2" in c and "max_area_deg2" in c:
        lines.append(f"{c['min_area_deg2']:g} < {area_lbl} ≤ {c['max_area_deg2']:g} deg²")
    elif "max_area_deg2" in c:
        lines.append(f"{area_lbl} ≤ {c['max_area_deg2']:g} deg²")
    elif metric == "single_pointing_90":
        lines.append(area_lbl)
    if "trim_to_area_deg2" in c:
        lines.append(f"Trim > {c['trim_to_area_deg2']:g} deg²")
    if "min_observable_probability" in c:
        lines.append(f"P_obs ≥ {c['min_observable_probability'] * 100:g}%")

    if c.get("max_distance_mpc") is not None:
        lines.append(f"D ≤ {c['max_distance_mpc']:g} Mpc")
    if "max_redshift" in c:
        lines.append(f"z < {c['max_redshift']:g}")
    if "min_redshift" in c:
        lines.append(f"z > {c['min_redshift']:g}")
    if "min_galactic_latitude_deg" in c:
        lines.append(f"|b_gal| > {c['min_galactic_latitude_deg']:g}°")
    if "max_galactic_latitude_deg" in c:
        lines.append(f"|b_gal| ≤ {c['max_galactic_latitude_deg']:g}°")
    if "max_extinction_av_mag" in c:
        lines.append(f"A_V < {c['max_extinction_av_mag']:g} mag")
    if "max_airmass" in c:
        lines.append(f"Airmass < {c['max_airmass']:g}")
    if "min_observable_duration_minutes" in c:
        lines.append(f"Obs ≥ {c['min_observable_duration_minutes']:g}m")
    if "max_moon_illumination" in c:
        lines.append(f"Moon < {c['max_moon_illumination'] * 100:g}%")
    if "observable_within_hours" in c:
        lines.append(f"Visible ≤ {c['observable_within_hours']:g}h")
    if c.get("require_grb"):
        lines.append("Coincident GRB required")
    if c.get("require_broker_match"):
        lines.append("Broker counterpart match required")
    if c.get("require_multiwavelength_confirmation"):
        lines.append("Confirm in: " + "+".join(c["require_multiwavelength_confirmation"]))
    if isinstance(c.get("multi_messenger_coincidence"), dict) and c["multi_messenger_coincidence"].get(
        "required"
    ):
        mm = c["multi_messenger_coincidence"]
        partners = "/".join(mm.get("partner_messengers") or [])
        dt = mm.get("max_dt_seconds")
        lines.append(f"MM Coincidence: {partners}" + (f" (|ΔT|<{dt:g}s)" if dt else ""))
    if isinstance(c.get("solar_system_scout"), dict):
        sc = c["solar_system_scout"]
        lines.append(
            f"JPL Scout: neo≥{sc.get('min_neo_score', '?')}, rating≥{sc.get('min_impact_rating', '?')}"
        )

    return lines or ["Default trigger criteria"]


def _summarize_payload(step: dict[str, Any]) -> str:
    p = step.get("payload") or {}
    parts: list[str] = []
    if p.get("filters"):
        parts.append(f"filters={p['filters']}")
    elif p.get("filter_sequence"):
        parts.append("seq=" + ",".join(p["filter_sequence"]))
    elif p.get("filter"):
        parts.append(f"filter={p['filter']}")
    elif p.get("observation_choices"):
        parts.append("bands=" + ",".join(p["observation_choices"]))
    elif p.get("observation_type"):
        parts.append(str(p["observation_type"]))
    elif p.get("instrument_mode"):
        parts.append(",".join(p["instrument_mode"]))
    elif p.get("bands"):
        parts.append("bands=" + ",".join(p["bands"]))

    if p.get("bright_time_filters"):
        parts.append(f"bright={p['bright_time_filters']}")

    if "exposure_time" in p:
        nexp = p.get("n_exposures_per_visit", 1)
        exp_str = f"{nexp}×{p['exposure_time']:g}s" if nexp and nexp > 1 else f"{p['exposure_time']:g}s"
        parts.append(exp_str)
    elif "ObservationTime" in p:
        parts.append(f"{p['ObservationTime']:g} ks")
    elif "exposure_time_minutes" in p:
        parts.append(f"{p['exposure_time_minutes']:g} min")

    if p.get("n_scans", 1) > 1:
        parts.append(f"{p['n_scans']} scans")
    if p.get("subarray_mode"):
        parts.append("sub-array")
    if p.get("polarimetry"):
        parts.append("pol")

    cadence = step.get("cadence") or {}
    if cadence.get("strategy") == "logarithmic" and cadence.get("delta_log_t_dex"):
        parts.append(f"Δlog t={cadence['delta_log_t_dex']:g}")
    elif cadence.get("min_visit_separation_minutes"):
        parts.append(f"Δt≥{cadence['min_visit_separation_minutes']:g}m")

    return " · ".join(parts) if parts else step.get("request_kind", "step")


def render_trigger_decision_tree(plan: dict[str, Any]) -> str:
    """Render a Mermaid flowchart TD showing alert ingestion -> trigger gates -> tier/governance routing."""
    trigger = plan["trigger"]
    gov = plan.get("governance") or {}
    ttype = trigger["trigger_type"].upper()
    subclass = trigger.get("subclass")
    channels = ", ".join(trigger.get("alert_channels") or ["GCN / SkyPortal"])
    mode = plan.get("mode", "production")
    dry_run = plan.get("dry_run", False)

    lines = ["flowchart TD"]
    mode_tag = "REHEARSAL / DRY-RUN" if dry_run else ("REHEARSAL LIVE" if mode == "rehearsal" else "PRODUCTION")
    title = f"{ttype}" + (f" ({subclass})" if subclass else "")
    lines.append(f'    alert(["{_esc(title)} Alert<br/>Streams: {_esc(channels)}<br/>[{mode_tag}]"])')

    # Priority / mutual exclusion gate if present.
    prev_node = "alert"
    if trigger.get("mutually_exclusive_with"):
        excl = ", ".join(trigger["mutually_exclusive_with"])
        prio = trigger.get("priority_rank", 1)
        lines.append(
            f'    prio{{"Priority #{prio}: Not claimed by<br/>{_esc(excl)}?"}}'
        )
        lines.append(f"    {prev_node} --> prio")
        lines.append('    prio_no["Skip (Handled by higher-priority plan)"]')
        lines.append("    prio -->|No| prio_no")
        prev_node = "prio"

    # Quantitative trigger criteria gate.
    crit_lines = _summarize_criteria(trigger)
    crit_html = "<br/>".join(_esc(x) for x in crit_lines)
    lines.append(f'    gate{{"Pass Trigger Criteria?<br/>{crit_html}"}}')
    edge_lbl = "|Yes|" if prev_node == "prio" else ""
    lines.append(f"    {prev_node} -->{edge_lbl} gate")
    lines.append('    no_too["No Campaign / No ToO"]')
    lines.append("    gate -->|No| no_too")

    # Activation governance node.
    act_mode = gov.get("activation_mode", "automatic")
    body = gov.get("advisory_body", "Operator / Trigger Advocate")
    sla = gov.get("review_sla_hours")
    sla_str = f" (SLA ≤ {sla:g}h)" if sla else ""

    tiers = trigger.get("tiers") or []
    if tiers:
        lines.append(f'    tier_eval{{"Select Localization / Strategy Tier"}}')
        lines.append("    gate -->|Yes| tier_eval")
        for tier in tiers:
            tid = tier["tier_id"]
            tnode = _node_id("tier", tid)
            tsteps = [
                s for s in plan["steps"] if not s.get("tiers") or tid in s.get("tiers", [])
            ]
            bounds = []
            if "min_area_deg2" in tier:
                bounds.append(f">{tier['min_area_deg2']:g} deg²")
            if "max_area_deg2" in tier:
                bounds.append(f"≤{tier['max_area_deg2']:g} deg²")
            bound_lbl = " & ".join(bounds) if bounds else tid

            if tier.get("requires_advisory_board"):
                note = _esc(tier.get("notes") or "Advisory Board Decision")
                lines.append(
                    f'    {tnode}["{_esc(tier["title"])}<br/>Escalate to {_esc(body)}{sla_str}<br/>{note}"]'
                )
                lines.append(f'    tier_eval -->|"{_esc(bound_lbl)}"| {tnode}')
                lines.append(f"    style {tnode} fill:#fef3c7,stroke:#d97706,color:#1f2937")
            else:
                step_summary = "<br/>".join(
                    f"• {s['key']}: {_esc(s['facility']['instrument'])} ({_esc(_summarize_payload(s))})"
                    for s in tsteps
                )
                lines.append(
                    f'    {tnode}["{_esc(tier["title"])}<br/>{step_summary or "Execute tier steps"}"]'
                )
                lines.append(f'    tier_eval -->|"{_esc(bound_lbl)}"| {tnode}')
                lines.append(f"    style {tnode} fill:#dcfce7,stroke:#16a34a,color:#1f2937")
    else:
        if act_mode == "notify_only":
            lines.append(
                f'    exec_plan["Notify {_esc(body)}{sla_str}<br/>Human Decision Only (No Auto-Execution)"]'
            )
            lines.append("    gate -->|Notify| exec_plan")
            lines.append("    style exec_plan fill:#fef3c7,stroke:#d97706,color:#1f2937")
        elif act_mode == "advisory_board_vetted":
            lines.append(
                f'    gov_gate{{"{_esc(body)} Approval{sla_str}?"}}'
            )
            lines.append("    gate -->|Notify| gov_gate")
            lines.append('    gov_reject["Declined by Advisory Committee"]')
            lines.append("    gov_gate -->|Reject| gov_reject")
            lines.append(
                f'    exec_plan["Activate Campaign ({len(plan["steps"])} steps)"]'
            )
            lines.append("    gov_gate -->|Approve| exec_plan")
            lines.append("    style gov_gate fill:#fef3c7,stroke:#d97706,color:#1f2937")
            lines.append("    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937")
        else:
            lbl = (
                f"Auto-Activate ({len(plan['steps'])} steps)"
                if act_mode == "automatic"
                else f"Hybrid Activate: Auto First Epoch + {_esc(body)} Oversight{sla_str}"
            )
            lines.append(f'    exec_plan["{lbl}"]')
            lines.append("    gate -->|Yes| exec_plan")
            lines.append("    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937")

    # Add dynamic escalation rules branch if defined.
    escalations = gov.get("escalation_rules") or []
    if escalations:
        lines.append('    subgraph esc["Runtime Escalation & Abort Rules"]')
        for idx, rule in enumerate(escalations):
            rnode = f"esc_{idx}"
            cond = rule["condition"].replace("_", " ")
            act = rule["action"].replace("_", " ")
            lines.append(f'        {rnode}["{_esc(cond)} → {_esc(act)}"]')
            if rule["action"] == "abort_immediately":
                lines.append(f"        style {rnode} fill:#fee2e2,stroke:#dc2626,color:#1f2937")
            else:
                lines.append(f"        style {rnode} fill:#e0f2fe,stroke:#0284c7,color:#1f2937")
        lines.append("    end")

    lines.append("    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937")
    lines.append("    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151")
    return "\n".join(lines)


def render_execution_dag(plan: dict[str, Any]) -> str:
    """Render a Mermaid flowchart LR of phases, responsiveness objectives, facility steps, and edges."""
    objectives_by_phase: dict[str, list[dict[str, Any]]] = {}
    for obj in (plan.get("objectives") or {}).get("phase_objectives") or []:
        objectives_by_phase.setdefault(obj["phase"], []).append(obj)

    steps_by_phase: dict[str, list[dict[str, Any]]] = {}
    phase_order: list[str] = []
    for step in plan["steps"]:
        ph = step["phase"]
        if ph not in steps_by_phase:
            phase_order.append(ph)
            steps_by_phase[ph] = []
        steps_by_phase[ph].append(step)

    lines = ["flowchart LR"]

    for ph in phase_order:
        objs = objectives_by_phase.get(ph) or []
        badge_parts = []
        if objs:
            first = objs[0]
            badge_parts.append(f"X≥{first['min_facilities']} fac")
            badge_parts.append(f"obs≤{first['observe_within_hours']:g}h")
            badge_parts.append(f"res≤{first['results_within_hours']:g}h")
            if first.get("required_wavelengths"):
                badge_parts.append("+".join(first["required_wavelengths"]))
            if first.get("require_strict_simultaneity"):
                badge_parts.append("STRICT SIMULTANEOUS")
        sg_id = _node_id("phase", ph)
        sg_title = f"{ph.replace('_', ' ').title()}" + (
            f" ({' | '.join(badge_parts)})" if badge_parts else ""
        )
        lines.append(f'    subgraph {sg_id}["{_esc(sg_title)}"]')

        for step in steps_by_phase[ph]:
            snode = _node_id("step", step["key"])
            fac = step["facility"]
            win = f"{_format_minutes(step['start_minute'])}..{_format_minutes(step['end_minute'])}"
            tier_tag = f" [{'/'.join(step['tiers'])}]" if step.get("tiers") else ""
            flags = []
            if step.get("counterpart"):
                flags.append(f"cp:{step['counterpart']}")
            if step.get("check_observability"):
                flags.append("vis-check")
            if step.get("require_approval"):
                to = step.get("approval_timeout_minutes")
                flags.append(f"approval≤{to}m" if to else "approval")
            if step.get("require_quality_check"):
                flags.append("QA:" + "/".join(step.get("accepted_quality", ["pass"])))
            if step.get("expected_turnaround_hours"):
                flags.append(f"SLA≤{step['expected_turnaround_hours']:g}h")
            if not step.get("auto_send", False):
                flags.append("manual-send")

            label_parts = [
                f"{step['key']}{tier_tag}",
                f"{fac['instrument']} ({step['request_kind']})",
                win,
                _summarize_payload(step),
            ]
            if flags:
                label_parts.append(" · ".join(flags))
            label = "<br/>".join(_esc(p) for p in label_parts)
            lines.append(f'        {snode}["{label}"]')

            if step.get("fallback_for"):
                lines.append(f"        style {snode} fill:#fef3c7,stroke:#d97706,color:#1f2937")
            elif step.get("require_approval"):
                lines.append(f"        style {snode} fill:#ede9fe,stroke:#7c3aed,color:#1f2937")
            else:
                lines.append(f"        style {snode} fill:#ecfdf5,stroke:#059669,color:#1f2937")

        lines.append("    end")

    # Add inter-step coordination edges.
    for step in plan["steps"]:
        dst = _node_id("step", step["key"])
        if step.get("start_after"):
            src = _node_id("step", step["start_after"])
            lines.append(f"    {src} -->|start_after| {dst}")
        if step.get("fallback_for"):
            src = _node_id("step", step["fallback_for"])
            lines.append(f"    {src} -.->|fallback_for| {dst}")
        if step.get("cancel_if_observed"):
            src = _node_id("step", step["cancel_if_observed"])
            lines.append(f"    {src} --x|cancel_if_observed| {dst}")
        if step.get("simultaneous_with"):
            src = _node_id("step", step["simultaneous_with"])
            tol = step.get("simultaneity_tolerance_minutes")
            elbl = f"simultaneous ±{tol:g}m" if tol else "simultaneous"
            lines.append(f'    {src} <-->|"{elbl}"| {dst}')

    return "\n".join(lines)


def render_master_overview_tree(plans: list[dict[str, Any]]) -> str:
    """Render a cross-plan Mermaid flowchart routing incoming alerts across all community plans."""
    lines = ["flowchart TD"]
    lines.append('    root(["Incoming Astronomical Alert<br/>GCN Kafka · SCiMMA · TNS · ATel · SNEWS · JPL Scout"])')

    by_type: dict[str, list[dict[str, Any]]] = {}
    for p in plans:
        by_type.setdefault(p["trigger"]["trigger_type"], []).append(p)

    for ttype in sorted(by_type):
        tnode = _node_id("stream", ttype)
        lines.append(f'    {tnode}{{"{ttype.upper()} Stream"}}')
        lines.append(f"    root --> {tnode}")
        group = sorted(
            by_type[ttype],
            key=lambda x: (x["trigger"].get("priority_rank", 99), x["plan_id"]),
        )
        for p in group:
            pnode = _node_id("plan", p["plan_id"])
            mode = p.get("mode", "production")
            nsteps = len(p["steps"])
            tiers = p["trigger"].get("tiers") or []
            tier_info = f" · {len(tiers)} tiers" if tiers else ""
            prio = p["trigger"].get("priority_rank")
            prio_str = f"P{prio} · " if prio else ""
            lines.append(
                f'    {pnode}["{_esc(p["plan_id"])}<br/>{prio_str}{mode} · {nsteps} steps{tier_info}"]'
            )
            lines.append(f"    {tnode} --> {pnode}")
            if mode == "rehearsal":
                lines.append(f"    style {pnode} fill:#f3f4f6,stroke:#6b7280,color:#1f2937")
            else:
                lines.append(f"    style {pnode} fill:#dbeafe,stroke:#2563eb,color:#1f2937")

    lines.append("    style root fill:#1e293b,stroke:#0f172a,color:#f8fafc")
    return "\n".join(lines)


def render_plan_markdown(plan: dict[str, Any], source_relpath: str | None = None) -> str:
    """Render a complete GitHub-ready Markdown document for one observing plan."""
    trigger = plan["trigger"]
    objectives = plan.get("objectives") or {}
    gov = plan.get("governance") or {}
    attr = plan.get("attribution") or {}

    md: list[str] = [
        f"# {plan['title']}",
        "",
        f"- **Plan ID:** `{plan['plan_id']}` · **Version:** `{plan['version']}` · **Status:** `{plan['status']}` · **Mode:** `{plan['mode']}` (dry-run: `{plan['dry_run']}`)",
        f"- **Trigger:** `{trigger['trigger_type']}`"
        + (f" / `{trigger['subclass']}`" if trigger.get("subclass") else "")
        + f" · **Science Case:** `{objectives.get('science_case', 'custom')}`",
        f"- **Data Release:** `{attr.get('data_release_policy', 'unspecified')}` (proprietary period: `{attr.get('proprietary_period_hours', 0)} h`, auto-publish: `{attr.get('auto_publish', False)}`)",
    ]
    if source_relpath:
        md.append(f"- **Source JSON:** [`{source_relpath}`](../../{source_relpath})")
    if plan.get("description"):
        md.extend(["", plan["description"]])

    md.extend(
        [
            "",
            "## Trigger & Tier Decision Tree",
            "",
            "```mermaid",
            render_trigger_decision_tree(plan),
            "```",
            "",
            "## Multi-Facility Execution Flow",
            "",
            "```mermaid",
            render_execution_dag(plan),
            "```",
            "",
            "## Phase Responsiveness Objectives",
            "",
            "| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |",
            "|---|---|---:|---:|---:|---|---|---|",
        ]
    )
    for obj in objectives.get("phase_objectives") or []:
        waves = ", ".join(obj.get("required_wavelengths") or ["—"])
        md.append(
            f"| `{obj['phase']}` | `{obj.get('tier_id') or 'all'}` | {obj['min_facilities']} | "
            f"{obj['observe_within_hours']:g} h | {obj['results_within_hours']:g} h | {waves} | "
            f"{'yes' if obj.get('require_strict_simultaneity') else 'no'} | "
            f"{'yes' if obj.get('cancel_excess_on_quorum') else 'no'} |"
        )

    budget = gov.get("resource_budget")
    if budget:
        md.extend(
            [
                "",
                "## Resource Budget & Downscoping",
                "",
                f"- **Expected triggers/year:** `{budget.get('expected_triggers_per_year', '—')}` · "
                f"**Hours/trigger:** `{budget.get('hours_per_trigger', '—')}` · "
                f"**Annual budget:** `{budget.get('annual_time_budget_hours', '—')} h`",
            ]
        )
    downscoping = gov.get("downscoping_options") or []
    if downscoping:
        md.append("")
        for opt in sorted(downscoping, key=lambda x: x["priority"]):
            impact = f" *(Impact: {opt['science_impact']})*" if opt.get("science_impact") else ""
            md.append(f"{opt['priority']}. {opt['description']}{impact}")

    if plan.get("references"):
        md.extend(["", "## References", ""])
        for ref in plan["references"]:
            md.append(f"- {ref}")

    md.append("")
    return "\n".join(md)


def render_index_markdown(plans: list[tuple[Path, dict[str, Any]]]) -> str:
    """Render docs/plans/README.md with master decision tree and topic-grouped catalog."""
    plan_dicts = [p for _, p in plans]
    md: list[str] = [
        "# TDAMM Community Observing Plan Decision Trees",
        "",
        "Auto-generated from [`plans/<topic>/*.json`](../../plans/) by `tdamm-plans-visualize`.",
        "",
        "## Cross-Stream Alert Routing",
        "",
        "```mermaid",
        render_master_overview_tree(plan_dicts),
        "```",
        "",
        "## Catalog of Community Observing Plans",
    ]
    by_topic: dict[str, list[tuple[Path, dict[str, Any]]]] = {}
    for path, plan in plans:
        by_topic.setdefault(_topic_for_plan(path, plan), []).append((path, plan))

    for topic in sorted(by_topic, key=_topic_sort_key):
        heading = TOPIC_LABELS.get(topic, topic.replace("-", " ").title())
        md.extend(
            [
                "",
                f"### {heading} (`plans/{topic}/`)",
                "",
                "| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |",
                "|---|---|---|---|---:|---|---|",
            ]
        )
        for _, plan in sorted(by_topic[topic], key=lambda item: item[1]["plan_id"]):
            pid = plan["plan_id"]
            ttype = plan["trigger"]["trigger_type"]
            sub = plan["trigger"].get("subclass")
            trig_lbl = f"`{ttype}/{sub}`" if sub else f"`{ttype}`"
            gov_mode = (plan.get("governance") or {}).get("activation_mode", "automatic")
            policy = (plan.get("attribution") or {}).get("data_release_policy", "—")
            md.append(
                f"| **{plan['title']}** | {trig_lbl} | `{plan['mode']}` | `{gov_mode}` | "
                f"{len(plan['steps'])} | `{policy}` | [View Decision Tree]({pid}.md) |"
            )
    md.append("")
    return "\n".join(md)


def render_html_dashboard(
    plans: list[tuple[Path, dict[str, Any]]],
    alert_paths: list[Path] | None = None,
) -> str:
    """Render a standalone interactive HTML dashboard (GitHub Pages ready) using Mermaid.js."""
    plan_dicts = [p for _, p in plans]
    master_mmd = render_master_overview_tree(plan_dicts)

    if alert_paths is None and ALERTS_ROOT.is_dir():
        alert_paths = sorted(ALERTS_ROOT.glob("*.json"))
    alert_replays = []
    for apath in alert_paths or []:
        alert_obj = json.loads(apath.read_text(encoding="utf-8"))
        alert_replays.append(evaluate_alert(alert_obj, plan_dicts).to_dict())

    items_payload = []
    for path, plan in sorted(
        plans,
        key=lambda item: (_topic_sort_key(_topic_for_plan(item[0], item[1])), item[1]["plan_id"]),
    ):
        topic = _topic_for_plan(path, plan)
        items_payload.append(
            {
                "plan_id": plan["plan_id"],
                "topic": topic,
                "topic_label": TOPIC_LABELS.get(topic, topic.replace("-", " ").title()),
                "title": plan["title"],
                "description": plan.get("description", ""),
                "version": plan["version"],
                "status": plan["status"],
                "mode": plan["mode"],
                "dry_run": plan["dry_run"],
                "trigger_type": plan["trigger"]["trigger_type"],
                "subclass": plan["trigger"].get("subclass", ""),
                "science_case": plan["objectives"]["science_case"],
                "governance": plan.get("governance") or {},
                "objectives": plan.get("objectives") or {},
                "attribution": plan.get("attribution") or {},
                "references": plan.get("references") or [],
                "trigger_tree": render_trigger_decision_tree(plan),
                "execution_dag": render_execution_dag(plan),
                "raw_json": json.dumps(plan, indent=2),
            }
        )

    data_json = json.dumps(
        {"master_tree": master_mmd, "plans": items_payload, "alert_replays": alert_replays},
        ensure_ascii=False,
    ).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TDAMM Community Observing Plans — Interactive Decision Trees</title>
  <style>
    :root {{
      --bg: #0f172a; --panel: #1e293b; --card: #ffffff; --ink: #0f172a;
      --muted: #64748b; --border: #e2e8f0; --accent: #2563eb;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f8fafc; color: var(--ink); display: flex; min-height: 100vh;
    }}
    aside {{
      width: 300px; flex-shrink: 0; background: var(--bg); color: #f8fafc;
      padding: 20px 16px; display: flex; flex-direction: column; gap: 12px;
      position: sticky; top: 0; height: 100vh; overflow-y: auto;
    }}
    aside h1 {{ font-size: 1.05rem; margin: 0; letter-spacing: 0.01em; }}
    aside p {{ font-size: 0.82rem; color: #94a3b8; margin: 0; line-height: 1.4; }}
    #search {{
      width: 100%; padding: 8px 10px; border-radius: 6px; border: 1px solid #334155;
      background: #1e293b; color: #f8fafc; font-size: 0.85rem;
    }}
    .nav-btn {{
      text-align: left; width: 100%; padding: 10px 12px; border: 1px solid transparent;
      border-radius: 8px; background: transparent; color: #e2e8f0; cursor: pointer;
      display: flex; flex-direction: column; gap: 3px; font-size: 0.86rem;
    }}
    .nav-btn:hover {{ background: #1e293b; }}
    .nav-btn.active {{ background: #1d4ed8; color: #ffffff; }}
    .nav-meta {{ font-size: 0.72rem; opacity: 0.8; }}
    .nav-group {{
      font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em;
      color: #94a3b8; margin: 10px 6px 4px;
    }}
    main {{ flex: 1; padding: 28px 36px; max-width: 1280px; width: 100%; }}
    .card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 12px;
      padding: 20px 24px; margin-bottom: 20px; box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    }}
    .badges {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 14px; }}
    .badge {{
      display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 0.76rem;
      font-weight: 600; background: #e2e8f0; color: #1e293b;
    }}
    .badge.prod {{ background: #dcfce7; color: #166534; }}
    .badge.rehearsal {{ background: #fef3c7; color: #92400e; }}
    .badge.stream {{ background: #dbeafe; color: #1e40af; }}
    h2 {{ margin-top: 0; font-size: 1.35rem; }}
    h3 {{ margin: 0 0 12px; font-size: 1.02rem; color: #1e293b; }}
    .diagram-wrap {{ overflow-x: auto; padding: 8px 0; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.86rem; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
    th {{ background: #f8fafc; font-weight: 600; }}
    details pre {{
      background: #0f172a; color: #e2e8f0; padding: 14px; border-radius: 8px;
      overflow-x: auto; font-size: 0.78rem; line-height: 1.45;
    }}
    @media (max-width: 860px) {{
      body {{ flex-direction: column; }}
      aside {{ width: 100%; height: auto; position: static; }}
      main {{ padding: 18px; }}
    }}
  </style>
  <script type="module">
    import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
    mermaid.initialize({{ startOnLoad: false, theme: "default", securityLevel: "strict" }});
    window.__mermaid = mermaid;
    window.dispatchEvent(new Event("mermaid-ready"));
  </script>
</head>
<body>
  <aside>
    <h1>TDAMM Community Plans</h1>
    <p>Interactive decision-tree viewer for Time-Domain &amp; Multi-Messenger observing plans, trigger cuts, localization tiers, and multi-facility DAGs.</p>
    <input id="search" type="search" placeholder="Filter plans (gw, rubin, grb, tde...)" />
    <div id="nav"></div>
  </aside>
  <main id="content"></main>
  <script>
    const DATA = {data_json};
    let selectedId = "__overview__";

    function escHtml(s) {{
      return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
    }}

    function renderNav(filterText = "") {{
      const q = filterText.trim().toLowerCase();
      const nav = document.getElementById("nav");
      const buttons = [
        `<button class="nav-btn ${{selectedId === '__overview__' ? 'active' : ''}}" data-id="__overview__">
          <strong>Overview &amp; Alert Routing</strong>
          <span class="nav-meta">${{DATA.plans.length}} community observing plans</span>
        </button>`
      ];
      let currentTopic = null;
      for (const p of DATA.plans) {{
        const hay = `${{p.plan_id}} ${{p.title}} ${{p.topic}} ${{p.topic_label}} ${{p.trigger_type}} ${{p.subclass}} ${{p.science_case}}`.toLowerCase();
        if (q && !hay.includes(q)) continue;
        if (p.topic !== currentTopic) {{
          currentTopic = p.topic;
          buttons.push(`<div class="nav-group">${{escHtml(p.topic_label)}}</div>`);
        }}
        buttons.push(
          `<button class="nav-btn ${{selectedId === p.plan_id ? 'active' : ''}}" data-id="${{escHtml(p.plan_id)}}">
            <strong>${{escHtml(p.plan_id)}}</strong>
            <span class="nav-meta">${{escHtml(p.subclass || p.trigger_type)}} · ${{escHtml(p.mode)}} · v${{escHtml(p.version)}}</span>
          </button>`
        );
      }}
      nav.innerHTML = buttons.join("");
      nav.querySelectorAll(".nav-btn").forEach(btn => {{
        btn.onclick = () => {{ selectedId = btn.dataset.id; renderNav(document.getElementById("search").value); renderMain(); }};
      }});
    }}

    async function renderDiagrams() {{
      if (!window.__mermaid) return;
      const nodes = document.querySelectorAll(".mermaid");
      for (const el of nodes) {{
        el.removeAttribute("data-processed");
      }}
      await window.__mermaid.run({{ nodes }});
    }}

    function renderMain() {{
      const main = document.getElementById("content");
      if (selectedId === "__overview__") {{
        const rows = DATA.plans.map(p => `
          <tr>
            <td><code>plans/${{escHtml(p.topic)}}/</code></td>
            <td><a href="#${{escHtml(p.plan_id)}}" data-jump="${{escHtml(p.plan_id)}}"><strong>${{escHtml(p.plan_id)}}</strong></a></td>
            <td>${{escHtml(p.trigger_type.toUpperCase())}}${{p.subclass ? " / " + escHtml(p.subclass) : ""}}</td>
            <td>${{escHtml(p.mode)}}</td>
            <td>${{escHtml((p.governance && p.governance.activation_mode) || "automatic")}}</td>
            <td>${{escHtml((p.attribution && p.attribution.data_release_policy) || "—")}}</td>
          </tr>`).join("");
        const replayCards = (DATA.alert_replays || []).map(r => {{
          const decBadge = r.selected_plan_id
            ? r.selected_outcome === "notify"
              ? `<span class="badge rehearsal">NOTIFY → ${{escHtml(r.selected_plan_id)}}</span>`
              : `<span class="badge prod">TRIGGER → ${{escHtml(r.selected_plan_id)}}</span>`
            : `<span class="badge rehearsal">NO TRIGGER</span>`;
          const evalRows = (r.evaluations || []).map(ev => {{
            if (ev.skipped_reason) {{
              return `<li><code>P${{ev.priority_rank}} ${{escHtml(ev.plan_id)}}</code>: <em>${{escHtml(ev.skipped_reason)}}</em></li>`;
            }}
            const failed = (ev.checks || []).filter(c => !c.passed);
            const detail = ev.outcome === "notify"
              ? `<strong style="color:#b45309">NOTIFY</strong> — ${{escHtml(ev.advisory_reason || "human decision requested")}}`
              : ev.matched
                ? `<strong style="color:#166534">PASS</strong> (all ${{(ev.checks || []).length}} gates passed)`
                : `<strong style="color:#b91c1c">FAIL</strong> — ${{failed.map(c => `${{escHtml(c.name)}}: ${{escHtml(c.detail)}}`).join("; ")}}`;
            return `<li><code>P${{ev.priority_rank}} ${{escHtml(ev.plan_id)}}</code>: ${{detail}}</li>`;
          }}).join("");
          return `
            <div style="border:1px solid var(--border);border-radius:8px;padding:12px 14px;margin-bottom:10px;background:#f8fafc">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
                <strong>${{escHtml(r.alert_id)}}</strong>
                ${{decBadge}}
              </div>
              <p style="margin:6px 0 8px;font-size:0.84rem;color:#334155">${{escHtml(r.summary)}}</p>
              <ul style="margin:0;padding-left:18px;font-size:0.82rem;line-height:1.5">${{evalRows}}</ul>
            </div>`;
        }}).join("");
        main.innerHTML = `
          <div class="card">
            <h2>Cross-Stream Alert Routing</h2>
            <p style="color:var(--muted);margin-top:0">All validated community observing plans in <code>plans/&lt;topic&gt;/*.json</code>.</p>
            <div class="diagram-wrap"><div class="mermaid">${{escHtml(DATA.master_tree)}}</div></div>
          </div>
          ${{replayCards ? `<div class="card"><h3>Real-World Alert Replay Traces</h3><p style="color:var(--muted);margin-top:0">Gate-by-gate evaluation of real and illustrative IceCube neutrino triggers against the mutually exclusive priority cascade.</p>${{replayCards}}</div>` : ""}}
          <div class="card">
            <h3>Catalog of Plans</h3>
            <table>
              <thead><tr><th>Topic</th><th>Plan ID</th><th>Trigger</th><th>Mode</th><th>Governance</th><th>Data Release</th></tr></thead>
              <tbody>${{rows}}</tbody>
            </table>
          </div>`;
        main.querySelectorAll("[data-jump]").forEach(a => {{
          a.onclick = (e) => {{ e.preventDefault(); selectedId = a.dataset.jump; renderNav(document.getElementById("search").value); renderMain(); }};
        }});
      }} else {{
        const p = DATA.plans.find(x => x.plan_id === selectedId);
        if (!p) return;
        const modeCls = p.mode === "rehearsal" ? "rehearsal" : "prod";
        const objRows = ((p.objectives && p.objectives.phase_objectives) || []).map(o => `
          <tr>
            <td><code>${{escHtml(o.phase)}}</code></td>
            <td><code>${{escHtml(o.tier_id || "all")}}</code></td>
            <td>${{o.min_facilities}}</td>
            <td>${{o.observe_within_hours}} h</td>
            <td>${{o.results_within_hours}} h</td>
            <td>${{escHtml((o.required_wavelengths || ["—"]).join(", "))}}</td>
            <td>${{o.require_strict_simultaneity ? "Yes" : "No"}}</td>
          </tr>`).join("");
        const descopeItems = ((p.governance && p.governance.downscoping_options) || [])
          .sort((a,b) => a.priority - b.priority)
          .map(d => `<li><strong>P${{d.priority}}:</strong> ${{escHtml(d.description)}}${{d.science_impact ? " <em>(" + escHtml(d.science_impact) + ")</em>" : ""}}</li>`)
          .join("");
        main.innerHTML = `
          <div class="card">
            <h2>${{escHtml(p.title)}}</h2>
            <div class="badges">
              <span class="badge stream">${{escHtml(p.trigger_type.toUpperCase())}}${{p.subclass ? " / " + escHtml(p.subclass) : ""}}</span>
              <span class="badge ${{modeCls}}">${{escHtml(p.mode)}}${{p.dry_run ? " (dry-run)" : ""}}</span>
              <span class="badge">v${{escHtml(p.version)}} · ${{escHtml(p.status)}}</span>
              <span class="badge">Release: ${{escHtml(p.attribution.data_release_policy || "—")}}</span>
            </div>
            <p style="color:#334155;line-height:1.5">${{escHtml(p.description)}}</p>
          </div>
          <div class="card">
            <h3>Trigger &amp; Tier Decision Tree</h3>
            <div class="diagram-wrap"><div class="mermaid">${{escHtml(p.trigger_tree)}}</div></div>
          </div>
          <div class="card">
            <h3>Multi-Facility Execution DAG</h3>
            <div class="diagram-wrap"><div class="mermaid">${{escHtml(p.execution_dag)}}</div></div>
          </div>
          <div class="card">
            <h3>Phase Responsiveness Objectives (X facilities / Y hours)</h3>
            <table>
              <thead><tr><th>Phase</th><th>Tier</th><th>Min Facilities (X)</th><th>Observe Within</th><th>Results Within (Y)</th><th>Wavelengths</th><th>Simultaneous</th></tr></thead>
              <tbody>${{objRows}}</tbody>
            </table>
            ${{descopeItems ? "<h3 style='margin-top:18px'>Downscoping Options</h3><ol style='padding-left:20px;line-height:1.5'>" + descopeItems + "</ol>" : ""}}
          </div>
          <div class="card">
            <details>
              <summary style="cursor:pointer;font-weight:600">View Source Plan JSON</summary>
              <pre>${{escHtml(p.raw_json)}}</pre>
            </details>
          </div>`;
      }}
      renderDiagrams();
    }}

    document.getElementById("search").addEventListener("input", e => renderNav(e.target.value));
    window.addEventListener("mermaid-ready", renderDiagrams);
    renderNav();
    renderMain();
  </script>
</body>
</html>
"""


def load_plans(paths: list[Path]) -> list[tuple[Path, dict[str, Any]]]:
    loaded: list[tuple[Path, dict[str, Any]]] = []
    for p in discover_plan_paths(paths):
        plan = load_plan(p)
        report = validate_plan(plan)
        if not report.ok:
            raise ValueError(f"{p} failed validation:\n" + "\n".join(report.errors))
        loaded.append((p, plan))
    return loaded


def generate_visualizations(
    plan_paths: list[Path],
    *,
    out_dir: Path | None = None,
    html_out: Path | None = None,
    summary_out: Path | None = None,
) -> list[Path]:
    """Generate Markdown decision trees, optional HTML dashboard, and optional GitHub summary."""
    plans = load_plans(plan_paths)
    written: list[Path] = []

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        index_path = out_dir / "README.md"
        index_path.write_text(render_index_markdown(plans), encoding="utf-8")
        written.append(index_path)

        for path, plan in plans:
            try:
                rel = path.resolve().relative_to(REPO_ROOT).as_posix()
            except ValueError:
                rel = path.name
            md_path = out_dir / f"{plan['plan_id']}.md"
            md_path.write_text(render_plan_markdown(plan, source_relpath=rel), encoding="utf-8")
            written.append(md_path)

    if html_out is not None:
        html_out.parent.mkdir(parents=True, exist_ok=True)
        html_out.write_text(render_html_dashboard(plans), encoding="utf-8")
        written.append(html_out)

    if summary_out is not None:
        parts = [
            "## Campaign Plan Decision Trees",
            "",
            "```mermaid",
            render_master_overview_tree([p for _, p in plans]),
            "```",
        ]
        for _, plan in plans:
            parts.extend(
                [
                    "",
                    f"<details><summary><strong>{html.escape(plan['plan_id'])}</strong> — {html.escape(plan['title'])}</summary>",
                    "",
                    "### Trigger & Tier Decision Tree",
                    "",
                    "```mermaid",
                    render_trigger_decision_tree(plan),
                    "```",
                    "",
                    "### Multi-Facility Execution Flow",
                    "",
                    "```mermaid",
                    render_execution_dag(plan),
                    "```",
                    "",
                    "</details>",
                ]
            )
        summary_out.parent.mkdir(parents=True, exist_ok=True)
        summary_out.write_text("\n".join(parts) + "\n", encoding="utf-8")
        written.append(summary_out)

    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate Mermaid decision trees, Markdown docs, and HTML dashboards for campaign plans."
    )
    parser.add_argument(
        "plans",
        nargs="*",
        type=Path,
        help="Path(s) to campaign plan JSON files or directories (default: plans/).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory to write docs/plans/README.md and per-plan <plan_id>.md files.",
    )
    parser.add_argument(
        "--html",
        type=Path,
        default=None,
        help="Path to write standalone interactive HTML dashboard (e.g. docs/index.html).",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=None,
        help="Path to write collapsible GitHub Markdown summary (for $GITHUB_STEP_SUMMARY or PR comment).",
    )
    args = parser.parse_args(argv)

    written = generate_visualizations(
        args.plans,
        out_dir=args.out_dir,
        html_out=args.html,
        summary_out=args.summary,
    )
    for path in written:
        print(f"WROTE {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
