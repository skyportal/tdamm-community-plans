"""Schema and semantic validator for community coordinated observing plans."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from .resolve import (
    TEMPLATES_ROOT,
    TemplateResolutionError,
    discover_template_paths,
    load_plan,
    resolve_plan,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
_PACKAGE_DATA_ROOT = Path(__file__).resolve().parent / "_data"
SCHEMA_ROOT = (
    REPO_ROOT / "schema" / "v1"
    if (REPO_ROOT / "schema" / "v1").is_dir()
    else _PACKAGE_DATA_ROOT / "schema" / "v1"
)
PLANS_ROOT = (
    REPO_ROOT / "plans"
    if (REPO_ROOT / "plans").is_dir()
    else _PACKAGE_DATA_ROOT / "plans"
)

# Strict minute bounds enforced by SkyPortal for GW campaigns.
GW_PHASES: dict[str, tuple[int, int]] = {
    "prompt": (0, 60),
    "search": (60, 1440),
    "characterization": (1440, 20160),
}

ALL_PHASES: frozenset[str] = frozenset(
    {
        "prompt",
        "search",
        "early_followup",
        "characterization",
        "monitoring",
        "late_time",
        "state_transition",
    }
)


@dataclass
class ValidationReport:
    """Result of validating a campaign plan against JSON Schema and semantic rules."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def load_schema(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_registry(schema_root: Path = SCHEMA_ROOT) -> tuple[Registry, dict[str, dict[str, Any]]]:
    """Load all local schemas into an offline referencing.Registry."""
    resources: list[tuple[str, Resource]] = []
    by_relpath: dict[str, dict[str, Any]] = {}
    for schema_file in sorted(schema_root.rglob("*.schema.json")):
        schema = load_schema(schema_file)
        rel = schema_file.relative_to(schema_root).as_posix()
        by_relpath[rel] = schema
        schema_id = schema.get("$id")
        if schema_id:
            resources.append(
                (schema_id, Resource.from_contents(schema, default_specification=DRAFT202012))
            )
    return Registry().with_resources(resources), by_relpath


def _format_path(path: Any) -> str:
    parts = [str(p) for p in path]
    return ".".join(parts) if parts else "<root>"


def validate_plan(
    plan: dict[str, Any],
    schema_root: Path = SCHEMA_ROOT,
    *,
    base_dir: Path | None = None,
    templates_root: Path = TEMPLATES_ROOT,
) -> ValidationReport:
    """Validate a plan dict against core JSON Schema, facility schemas, and semantic rules.

    Any ``$ref`` step/strategy templates are expanded first before validation.
    """
    report = ValidationReport()
    try:
        plan = resolve_plan(plan, base_dir=base_dir, templates_root=templates_root)
    except TemplateResolutionError as exc:
        report.errors.append(f"template: {exc}")
        return report

    registry, schemas = load_registry(schema_root)

    plan_schema = schemas["core/plan.schema.json"]
    validator = Draft202012Validator(plan_schema, registry=registry)
    for err in sorted(validator.iter_errors(plan), key=lambda e: list(e.path)):
        report.errors.append(f"schema[{_format_path(err.path)}]: {err.message}")

    # Stop before semantic validation if core required containers are malformed.
    if not isinstance(plan, dict) or not isinstance(plan.get("steps"), list):
        return report

    _validate_facility_payloads(plan, schemas, registry, report)
    _validate_semantics(plan, report)
    return report


def _validate_facility_payloads(
    plan: dict[str, Any],
    schemas: dict[str, dict[str, Any]],
    registry: Registry,
    report: ValidationReport,
) -> None:
    for idx, step in enumerate(plan.get("steps", [])):
        if not isinstance(step, dict):
            continue
        key = step.get("key", f"steps[{idx}]")
        facility = step.get("facility") or {}
        facility_id = facility.get("facility_id")
        payload = step.get("payload")
        if not isinstance(payload, dict):
            continue
        if "default" in payload:
            report.errors.append(f"step[{key}]: payload key 'default' is reserved")

        schema_key = f"facilities/{facility_id}.schema.json"
        if facility_id and schema_key in schemas:
            fvalidator = Draft202012Validator(schemas[schema_key], registry=registry)
            for err in sorted(fvalidator.iter_errors(payload), key=lambda e: list(e.path)):
                report.errors.append(
                    f"facility[{key}/{facility_id}][{_format_path(err.path)}]: {err.message}"
                )
        elif facility_id:
            report.warnings.append(
                f"step[{key}]: no dedicated facility schema for '{facility_id}'; payload structure not facility-checked"
            )

        if facility_id == "winter":
            if step.get("request_kind") == "observation_plan" and "schedule_type" not in payload:
                report.errors.append(
                    f"step[{key}]: winter observation_plan steps must use wide-field tiling payload fields"
                )
            elif step.get("request_kind") == "followup" and "filter" not in payload:
                report.errors.append(
                    f"step[{key}]: winter followup steps must specify a WINTERAPI 'filter' payload"
                )


def _check_min_max(
    container: dict[str, Any],
    min_key: str,
    max_key: str,
    label: str,
    report: ValidationReport,
) -> None:
    lo = container.get(min_key)
    hi = container.get(max_key)
    if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and lo >= hi:
        report.errors.append(f"{label}: {min_key} ({lo}) must be less than {max_key} ({hi})")


def _validate_semantics(plan: dict[str, Any], report: ValidationReport) -> None:
    mode = plan.get("mode", "production")
    dry_run = plan.get("dry_run")
    attribution = plan.get("attribution") or {}
    trigger = plan.get("trigger") or {}
    trigger_type = trigger.get("trigger_type", "gw")
    criteria = trigger.get("criteria") or {}
    steps = plan.get("steps") or []
    governance = plan.get("governance") or {}

    if mode == "production" and dry_run is True:
        report.errors.append("mode: production plans cannot enable dry_run")
    if mode == "rehearsal" and attribution.get("auto_publish") is True:
        report.errors.append("attribution.auto_publish: rehearsal plans cannot enable auto_publish")

    # Validate trigger numeric range consistency.
    _check_min_max(criteria, "min_area_deg2", "max_area_deg2", "trigger.criteria", report)
    _check_min_max(criteria, "min_has_ns", "max_has_ns", "trigger.criteria", report)
    _check_min_max(criteria, "min_redshift", "max_redshift", "trigger.criteria", report)
    _check_min_max(
        criteria,
        "min_galactic_latitude_deg",
        "max_galactic_latitude_deg",
        "trigger.criteria",
        report,
    )
    if isinstance(criteria.get("chirp_mass_solar"), dict):
        _check_min_max(
            criteria["chirp_mass_solar"], "min", "max", "trigger.criteria.chirp_mass_solar", report
        )
    if isinstance(criteria.get("duration_t90_sec"), dict):
        _check_min_max(
            criteria["duration_t90_sec"], "min", "max", "trigger.criteria.duration_t90_sec", report
        )

    # Validate trigger tiers.
    declared_tiers: set[str] = set()
    for tier in trigger.get("tiers") or []:
        if not isinstance(tier, dict):
            continue
        tid = tier.get("tier_id")
        if tid in declared_tiers:
            report.errors.append(f"trigger.tiers: duplicate tier_id '{tid}'")
        if tid:
            declared_tiers.add(tid)
        _check_min_max(tier, "min_area_deg2", "max_area_deg2", f"trigger.tiers[{tid}]", report)

    # Validate governance downscoping priorities.
    seen_descope_priorities: set[int] = set()
    for opt in governance.get("downscoping_options") or []:
        if not isinstance(opt, dict):
            continue
        prio = opt.get("priority")
        if prio in seen_descope_priorities:
            report.errors.append(f"governance.downscoping_options: duplicate priority {prio}")
        if isinstance(prio, int):
            seen_descope_priorities.add(prio)

    has_broker_filters = bool(trigger.get("broker_filters") or trigger.get("broker_filter_ids"))
    needs_broker = bool(criteria.get("require_broker_match")) or (
        trigger_type == "gw"
        and any(
            isinstance(step, dict) and step.get("counterpart") == "candidate"
            for step in steps
        )
    )
    if needs_broker and not has_broker_filters:
        report.errors.append(
            "trigger: broker activation and GW candidate-counterpart steps require trigger.broker_filters (or broker_filter_ids)"
        )

    seen_steps: dict[str, dict[str, Any]] = {}
    steps_by_phase: dict[str, list[dict[str, Any]]] = {}

    for step in steps:
        if not isinstance(step, dict):
            continue
        key = step.get("key", "<unknown>")
        phase = step.get("phase")
        start_min = step.get("start_minute")
        end_min = step.get("end_minute")
        req_kind = step.get("request_kind", "observation_plan")
        counterpart = step.get("counterpart")
        payload = step.get("payload") or {}

        if key in seen_steps:
            report.errors.append(f"step[{key}]: duplicate step key")

        if phase not in ALL_PHASES:
            report.errors.append(f"step[{key}]: unknown observing phase '{phase}'")
        elif isinstance(start_min, int) and isinstance(end_min, int):
            if not (0 <= start_min < end_min):
                report.errors.append(
                    f"step[{key}]: start_minute must be nonnegative and < end_minute"
                )
            elif trigger_type == "gw" and phase in GW_PHASES:
                pstart, pend = GW_PHASES[phase]
                if not (pstart <= start_min < end_min <= pend):
                    report.errors.append(
                        f"step[{key}]: {phase} window ({start_min}-{end_min} min) must fall within {pstart}-{pend} min"
                    )

        step_tiers = step.get("tiers") or []
        for tid in step_tiers:
            if declared_tiers and tid not in declared_tiers:
                report.errors.append(
                    f"step[{key}]: tier '{tid}' is not declared in trigger.tiers ({sorted(declared_tiers)})"
                )
            elif not declared_tiers:
                report.errors.append(
                    f"step[{key}]: step references tier '{tid}' but trigger.tiers is not defined"
                )

        if step.get("approval_timeout_minutes") is not None and not step.get("require_approval"):
            report.errors.append(
                f"step[{key}]: approval_timeout_minutes requires require_approval=true"
            )

        if step.get("require_quality_check") and not step.get("accepted_quality", ["pass"]):
            report.errors.append(
                f"step[{key}]: require_quality_check requires at least one accepted_quality status"
            )

        if req_kind == "followup":
            if trigger_type == "gw" and not counterpart:
                report.errors.append(
                    f"step[{key}]: GW followup steps require a counterpart ('candidate' or 'confirmed')"
                )
            if step.get("min_observed_fraction") is not None:
                report.errors.append(
                    f"step[{key}]: min_observed_fraction applies only to observation_plan steps"
                )
        else:
            if counterpart and (
                payload.get("scheduler", "gwemopt") != "gwemopt"
                or payload.get("schedule_strategy") != "tiling"
            ):
                report.errors.append(
                    f"step[{key}]: counterpart observation_plan steps require gwemopt tiling"
                )

        if step.get("check_observability") and trigger_type == "gw" and not counterpart:
            report.errors.append(
                f"step[{key}]: check_observability on GW plans requires a counterpart target"
            )

        if step.get("start_after") and step.get("fallback_for"):
            report.errors.append(f"step[{key}]: cannot combine start_after and fallback_for")

        if step.get("simultaneity_tolerance_minutes") is not None and not step.get(
            "simultaneous_with"
        ):
            report.errors.append(
                f"step[{key}]: simultaneity_tolerance_minutes requires simultaneous_with"
            )

        for dep_field in ("start_after", "fallback_for", "cancel_if_observed", "simultaneous_with"):
            dep = step.get(dep_field)
            if dep is not None and dep not in seen_steps:
                report.errors.append(
                    f"step[{key}]: {dep_field}='{dep}' must reference an earlier step in the plan"
                )

        sim_ref = step.get("simultaneous_with")
        if sim_ref and sim_ref in seen_steps:
            other = seen_steps[sim_ref]
            o_start, o_end = other.get("start_minute"), other.get("end_minute")
            if (
                isinstance(start_min, int)
                and isinstance(end_min, int)
                and isinstance(o_start, int)
                and isinstance(o_end, int)
                and (end_min <= o_start or o_end <= start_min)
            ):
                report.errors.append(
                    f"step[{key}]: simultaneous_with='{sim_ref}' has non-overlapping windows ({start_min}-{end_min} vs {o_start}-{o_end} min)"
                )

        seen_steps[key] = step
        if phase:
            steps_by_phase.setdefault(phase, []).append(step)

    _validate_objectives(plan, steps_by_phase, declared_tiers, report)


def _validate_objectives(
    plan: dict[str, Any],
    steps_by_phase: dict[str, list[dict[str, Any]]],
    declared_tiers: set[str],
    report: ValidationReport,
) -> None:
    objectives = plan.get("objectives") or {}
    phase_objectives = objectives.get("phase_objectives") or []
    seen_scopes: set[tuple[str | None, str | None]] = set()

    for obj in phase_objectives:
        if not isinstance(obj, dict):
            continue
        phase = obj.get("phase")
        tier_id = obj.get("tier_id")
        scope = (phase, tier_id)
        label = f"objectives[{phase}/{tier_id}]" if tier_id else f"objectives[{phase}]"

        if scope in seen_scopes:
            report.errors.append(f"{label}: duplicate phase_objectives entry")
        seen_scopes.add(scope)

        if tier_id and tier_id not in declared_tiers:
            report.errors.append(
                f"{label}: tier_id '{tier_id}' is not declared in trigger.tiers"
            )

        min_fac = obj.get("min_facilities")
        obs_hours = obj.get("observe_within_hours")
        res_hours = obj.get("results_within_hours")
        req_waves = set(obj.get("required_wavelengths") or [])
        req_sim = bool(obj.get("require_strict_simultaneity", False))

        if (
            isinstance(obs_hours, (int, float))
            and isinstance(res_hours, (int, float))
            and obs_hours > res_hours
        ):
            report.errors.append(
                f"{label}: observe_within_hours ({obs_hours}) cannot exceed results_within_hours ({res_hours})"
            )

        if (
            (plan.get("governance") or {}).get("activation_mode") == "notify_only"
            and not plan.get("steps")
        ):
            continue

        phase_steps = [
            s
            for s in steps_by_phase.get(phase, [])
            if tier_id is None or not s.get("tiers") or tier_id in s.get("tiers", [])
        ]

        eligible_facilities: set[str] = set()
        covered_waves: set[str] = set()
        has_simultaneous = False

        for step in phase_steps:
            key = step.get("key", "<unknown>")
            fac = step.get("facility") or {}
            fid = fac.get("facility_id")
            wave = fac.get("wavelength_regime")
            start_min = step.get("start_minute")
            turnaround = step.get("expected_turnaround_hours")

            if step.get("simultaneous_with"):
                has_simultaneous = True

            if isinstance(start_min, int) and isinstance(obs_hours, (int, float)):
                start_hr = start_min / 60.0
                if start_hr < obs_hours:
                    if fid:
                        eligible_facilities.add(fid)
                    if wave:
                        covered_waves.add(wave)
                else:
                    report.errors.append(
                        f"{label}: step '{key}' starts at {start_hr:.1f} h, after observe_within_hours ({obs_hours} h)"
                    )

                if (
                    isinstance(turnaround, (int, float))
                    and isinstance(res_hours, (int, float))
                    and start_hr + turnaround > res_hours
                ):
                    report.errors.append(
                        f"{label}: step '{key}' earliest result ({start_hr + turnaround:.1f} h) exceeds results_within_hours ({res_hours} h)"
                    )

        if isinstance(min_fac, int) and len(eligible_facilities) < min_fac:
            report.errors.append(
                f"{label}: min_facilities={min_fac} requires at least {min_fac} distinct facilities starting before {obs_hours} h, found {len(eligible_facilities)} ({sorted(eligible_facilities)})"
            )

        missing_waves = sorted(req_waves - covered_waves)
        if missing_waves:
            report.errors.append(
                f"{label}: required_wavelengths missing coverage from participating steps: {missing_waves}"
            )

        if req_sim and not has_simultaneous:
            report.errors.append(
                f"{label}: require_strict_simultaneity=true requires at least one step in phase '{phase}' to declare simultaneous_with"
            )


def discover_plan_paths(paths: list[Path] | None = None) -> list[Path]:
    """Expand file and directory paths into a sorted, deduplicated list of plan JSON files."""
    inputs = paths if paths else [PLANS_ROOT]
    found: list[Path] = []
    seen: set[Path] = set()
    for p in inputs:
        if p.is_dir():
            candidates = sorted(p.rglob("*.json"))
        else:
            candidates = [p]
        for cand in candidates:
            key = cand.resolve()
            if key not in seen:
                seen.add(key)
                found.append(cand)
    return found


def validate_plan_file(
    path: Path,
    schema_root: Path = SCHEMA_ROOT,
    *,
    templates_root: Path = TEMPLATES_ROOT,
) -> ValidationReport:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return validate_plan(
        raw,
        schema_root=schema_root,
        base_dir=path.parent,
        templates_root=templates_root,
    )


def validate_template_file(
    path: Path,
    schema_root: Path = SCHEMA_ROOT,
    *,
    templates_root: Path = TEMPLATES_ROOT,
) -> ValidationReport:
    """Validate a reusable step template JSON file and its resolved inheritance chain."""
    report = ValidationReport()
    registry, schemas = load_registry(schema_root)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report.errors.append(f"json: {exc}")
        return report

    tmpl_schema = schemas.get("core/template.schema.json")
    if tmpl_schema is not None:
        validator = Draft202012Validator(tmpl_schema, registry=registry)
        for err in sorted(validator.iter_errors(raw), key=lambda e: list(e.path)):
            report.errors.append(f"template_schema[{_format_path(err.path)}]: {err.message}")

    try:
        resolved = resolve_plan(raw, base_dir=path.parent, templates_root=templates_root)
    except TemplateResolutionError as exc:
        report.errors.append(f"template: {exc}")
        return report

    facility = resolved.get("facility") or {}
    facility_id = facility.get("facility_id")
    payload = resolved.get("payload")
    schema_key = f"facilities/{facility_id}.schema.json"
    if facility_id and isinstance(payload, dict) and schema_key in schemas:
        # Partial base templates may omit required fields supplied by concrete plans
        # (e.g. filters/filter_sequence), so check present properties & forbid unknowns.
        partial_schema = {
            k: v
            for k, v in schemas[schema_key].items()
            if k not in {"required", "anyOf", "oneOf", "allOf"}
        }
        fvalidator = Draft202012Validator(partial_schema, registry=registry)
        for err in sorted(fvalidator.iter_errors(payload), key=lambda e: list(e.path)):
            report.errors.append(
                f"facility[{path.stem}/{facility_id}][{_format_path(err.path)}]: {err.message}"
            )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate coordinated observing campaign plans against JSON Schema and semantic rules."
    )
    parser.add_argument(
        "plans",
        nargs="*",
        type=Path,
        help="Path(s) to campaign plan JSON files or directories (default: plans/).",
    )
    parser.add_argument(
        "--templates",
        action="append",
        type=Path,
        default=None,
        help="Optional template file or directory to validate (repeatable, e.g. --templates templates).",
    )
    parser.add_argument(
        "--schema-root",
        type=Path,
        default=SCHEMA_ROOT,
        help="Override path to schema/v1 directory.",
    )
    args = parser.parse_args(argv)
    plan_paths = discover_plan_paths(args.plans)

    had_error = False
    if args.templates is not None:
        template_paths = discover_template_paths(args.templates or [TEMPLATES_ROOT])
        for tmpl_path in template_paths:
            report = validate_template_file(tmpl_path, schema_root=args.schema_root)
            if report.ok:
                print(f"OK   {tmpl_path}")
            else:
                had_error = True
                print(f"FAIL {tmpl_path}")
                for err in report.errors:
                    print(f"  ERROR: {err}")
            for warn in report.warnings:
                print(f"  WARN:  {warn}")

    for plan_path in plan_paths:
        report = validate_plan_file(plan_path, schema_root=args.schema_root)
        if report.ok:
            print(f"OK   {plan_path}")
        else:
            had_error = True
            print(f"FAIL {plan_path}")
            for err in report.errors:
                print(f"  ERROR: {err}")
        for warn in report.warnings:
            print(f"  WARN:  {warn}")

    return 1 if had_error else 0


if __name__ == "__main__":
    sys.exit(main())
