"""Compile TDAMM community Rubin plans into rubin_scheduler ToOScriptedSurvey configs.

Mirrors the parameter contract of ``rubin_scheduler.scheduler.example.too_surveys``
(``ToOScriptedSurvey`` and ``BandPickToODetailer``) without requiring
``rubin_scheduler`` to be installed at compile time.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .resolve import load_plan, resolve_plan


def _step_epoch_hours(step: dict[str, Any]) -> list[float]:
    cadence = step.get("cadence") or {}
    payload = step.get("payload") or {}
    if cadence.get("epoch_offsets_hours"):
        return [float(h) for h in cadence["epoch_offsets_hours"]]
    epoch_nights = payload.get("epoch_nights")
    start_hr = float(step.get("start_minute", 0)) / 60.0
    if epoch_nights:
        hours: list[float] = []
        for night in epoch_nights:
            if int(night) == 0:
                hours.append(round(start_hr, 4))
            else:
                hours.append(float(int(night) * 24))
        return hours
    return [round(start_hr, 4)]


def _step_filter_entries(step: dict[str, Any]) -> list[tuple[float, str]]:
    """Return (intra-epoch offset hours, band string) tuples for a single step."""
    payload = step.get("payload") or {}
    cadence = step.get("cadence") or {}
    sep_min = payload.get("min_visit_separation_minutes") or cadence.get(
        "min_visit_separation_minutes"
    )
    sep_hr = float(sep_min) / 60.0 if sep_min else 0.0

    filter_seq = payload.get("filter_sequence")
    if filter_seq:
        # Repeat filters in one sequence (e.g. ["r", "g", "r", "z"]) must be
        # emitted as separate timed entries so Rubin executes them in order.
        has_repeats = len(filter_seq) != len(set(filter_seq))
        if has_repeats:
            return [(round(idx * sep_hr, 4), band) for idx, band in enumerate(filter_seq)]
        return [(0.0, "".join(filter_seq))]

    filters_str = str(payload.get("filters") or "")
    bands = "".join(part.strip() for part in filters_str.split(",") if part.strip())
    return [(0.0, bands)]


def _band_pick_detailer_dicts(rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    detailers: list[dict[str, Any]] = []
    for rule in rules:
        max_dist_mpc = rule.get("max_distance_mpc")
        # BandPickToODetailer expects distance_limit in kpc (30e10 kpc = unbounded).
        distance_limit_kpc = (
            float(max_dist_mpc) * 1000.0 if max_dist_mpc is not None else 30e10
        )
        detailers.append(
            {
                "detailer": "BandPickToODetailer",
                "band_start": rule["band_start"],
                "band_end": rule["band_end"],
                "distance_limit": distance_limit_kpc,
                "check_mounted": bool(rule.get("check_mounted", True)),
                "require_dark": bool(rule.get("require_dark", True)),
            }
        )
    return detailers


def compile_to_rubin_fbs(
    plan: dict[str, Any],
    *,
    tier_id: str | None = None,
    science_program: str | None = None,
) -> list[dict[str, Any]]:
    """Compile Rubin steps of a community plan into ``ToOScriptedSurvey`` dicts.

    If a plan defines multiple tiers (e.g. Gold / Silver / Bronze) and
    ``tier_id`` is omitted, returns one survey specification per tier that has
    Rubin steps.
    """
    plan = resolve_plan(plan)
    rubin_steps = [
        step
        for step in plan.get("steps", [])
        if (step.get("facility") or {}).get("facility_id") == "rubin"
    ]
    if not rubin_steps:
        raise ValueError(
            f"Plan '{plan.get('plan_id')}' has no Rubin ('rubin') observing steps."
        )

    tiers = [t["tier_id"] for t in (plan.get("trigger") or {}).get("tiers") or []]
    if tier_id is not None:
        groups: list[tuple[str | None, list[dict[str, Any]]]] = [
            (
                tier_id,
                [
                    s
                    for s in rubin_steps
                    if not s.get("tiers") or tier_id in s.get("tiers", [])
                ],
            )
        ]
    elif tiers:
        groups = []
        for tid in tiers:
            matched = [
                s for s in rubin_steps if not s.get("tiers") or tid in s.get("tiers", [])
            ]
            if matched:
                groups.append((tid, matched))
    else:
        groups = [(None, rubin_steps)]

    plan_id = str(plan.get("plan_id") or "rubin_too")
    surveys: list[dict[str, Any]] = []
    for grp_tier, steps in groups:
        if not steps:
            continue
        entries: list[tuple[float, str, int, float]] = []
        too_types: list[str] = []
        detailers_seen: list[dict[str, Any]] = []
        flushtime_hours = 48.0
        n_snaps = 1
        program_hint = science_program

        for step in steps:
            payload = step.get("payload") or {}
            if payload.get("rubin_too_type"):
                tt = str(payload["rubin_too_type"])
                if tt not in too_types:
                    too_types.append(tt)
            if payload.get("flushtime_hours") is not None:
                flushtime_hours = max(
                    flushtime_hours, float(payload["flushtime_hours"])
                )
            if payload.get("n_snaps") is not None:
                n_snaps = int(payload["n_snaps"])
            if program_hint is None and (step.get("facility") or {}).get(
                "program_hint"
            ):
                program_hint = str(step["facility"]["program_hint"])
            if payload.get("band_pick_rules"):
                for det in _band_pick_detailer_dicts(payload["band_pick_rules"]):
                    if det not in detailers_seen:
                        detailers_seen.append(det)

            n_vis = int(
                payload.get("n_visits") or payload.get("n_exposures_per_visit") or 1
            )
            exptime = float(payload["exposure_time"])
            epoch_hours = _step_epoch_hours(step)
            filter_entries = _step_filter_entries(step)
            for t_hr in epoch_hours:
                for dt_hr, bands in filter_entries:
                    entries.append((round(t_hr + dt_hr, 4), bands, n_vis, exptime))

        entries.sort(key=lambda item: item[0])
        if not too_types:
            fallback_type = f"{plan_id}_{grp_tier}" if grp_tier else plan_id
            too_types = [fallback_type]
        primary_type = too_types[0]
        obs_reason = f"too_{primary_type.lower().replace('-', '_')}"

        survey_spec: dict[str, Any] = {
            "survey_class": "ToOScriptedSurvey",
            "plan_id": plan_id,
            "plan_version": plan.get("version"),
            "tier_id": grp_tier,
            "too_types_to_follow": too_types,
            "survey_name": f"ToO, {primary_type}",
            "target_name_base": primary_type,
            "observation_reason": obs_reason,
            "science_program": program_hint or "Rubin ToO",
            "times": [e[0] for e in entries],
            "bands_at_times": [e[1] for e in entries],
            "nvis": [e[2] for e in entries],
            "exptimes": [e[3] for e in entries],
            "flushtime": flushtime_hours,
            "n_snaps": n_snaps,
            "event_gen_detailers": detailers_seen or None,
        }
        surveys.append(survey_spec)

    return surveys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compile a TDAMM community plan into rubin_scheduler ToOScriptedSurvey JSON."
    )
    parser.add_argument("plan", type=Path, help="Path to a community observing plan JSON.")
    parser.add_argument("--tier", default=None, help="Optional tier_id to compile.")
    parser.add_argument(
        "--science-program", default=None, help="Override Rubin science_program tag."
    )
    args = parser.parse_args(argv)
    plan = load_plan(args.plan)
    surveys = compile_to_rubin_fbs(
        plan, tier_id=args.tier, science_program=args.science_program
    )
    print(json.dumps(surveys, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
