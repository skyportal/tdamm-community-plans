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

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_ROOT = REPO_ROOT / "schema" / "v1"

GW_PHASES: dict[str, tuple[int, int]] = {
    "prompt": (0, 60),
    "search": (60, 1440),
    "characterization": (1440, 20160),
}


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
            resources.append((schema_id, Resource.from_contents(schema, default_specification=DRAFT202012)))
    return Registry().with_resources(resources), by_relpath


def _format_path(path: Any) -> str:
    parts = [str(p) for p in path]
    return ".".join(parts) if parts else "<root>"


def validate_plan(plan: dict[str, Any], schema_root: Path = SCHEMA_ROOT) -> ValidationReport:
    """Validate a plan dict against core JSON Schema, facility schemas, and semantic rules."""
    report = ValidationReport()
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
        elif step.get("request_kind") == "observation_plan":
            # Fall back to shared gwemopt-tiling schema for unregistered wide-field facilities.
            tvalidator = Draft202012Validator(
                schemas["facilities/gwemopt-tiling.schema.json"], registry=registry
            )
            for err in sorted(tvalidator.iter_errors(payload), key=lambda e: list(e.path)):
                report.errors.append(
                    f"facility[{key}/gwemopt-tiling][{_format_path(err.path)}]: {err.message}"
                )
            if facility_id:
                report.warnings.append(
                    f"step[{key}]: no dedicated facility schema for '{facility_id}'; validated against generic gwemopt-tiling"
                )
        elif facility_id:
            report.warnings.append(
                f"step[{key}]: no dedicated facility schema for '{facility_id}'; payload structure not facility-checked"
            )

        # Ensure request_kind and payload style agree for dual-mode facilities like WINTER.
        if facility_id == "winter":
            if step.get("request_kind") == "observation_plan" and "schedule_type" not in payload:
                report.errors.append(
                    f"step[{key}]: winter observation_plan steps must use gwemopt-tiling payload fields"
                )
            elif step.get("request_kind") == "followup" and "filter" not in payload:
                report.errors.append(
                    f"step[{key}]: winter followup steps must specify a WINTERAPI 'filter' payload"
                )


def _validate_semantics(plan: dict[str, Any], report: ValidationReport) -> None:
    mode = plan.get("mode", "production")
    dry_run = plan.get("dry_run")
    attribution = plan.get("attribution") or {}
    trigger = plan.get("trigger") or {}
    criteria = trigger.get("criteria") or {}
    steps = plan.get("steps") or []

    if mode == "production" and dry_run is True:
        report.errors.append("mode: production plans cannot enable dry_run")
    if mode == "rehearsal" and attribution.get("auto_publish") is True:
        report.errors.append("attribution.auto_publish: rehearsal plans cannot enable auto_publish")

    has_broker_filters = bool(trigger.get("broker_filters") or trigger.get("broker_filter_ids"))
    needs_broker = bool(criteria.get("require_broker_match")) or any(
        isinstance(step, dict) and step.get("counterpart") for step in steps
    )
    if needs_broker and not has_broker_filters:
        report.errors.append(
            "trigger: broker activation and counterpart steps require trigger.broker_filters (or broker_filter_ids)"
        )

    seen_keys: set[str] = set()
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

        if key in seen_keys:
            report.errors.append(f"step[{key}]: duplicate step key")

        bounds = GW_PHASES.get(phase)
        if bounds is None:
            report.errors.append(f"step[{key}]: unknown GW observing phase '{phase}'")
        elif isinstance(start_min, int) and isinstance(end_min, int):
            pstart, pend = bounds
            if not (0 <= start_min < end_min):
                report.errors.append(f"step[{key}]: start_minute must be nonnegative and < end_minute")
            elif not (pstart <= start_min < end_min <= pend):
                report.errors.append(
                    f"step[{key}]: {phase} window ({start_min}-{end_min} min) must fall within {pstart}-{pend} min"
                )

        if step.get("approval_timeout_minutes") is not None and not step.get("require_approval"):
            report.errors.append(f"step[{key}]: approval_timeout_minutes requires require_approval=true")

        if step.get("require_quality_check") and not step.get("accepted_quality", ["pass"]):
            report.errors.append(
                f"step[{key}]: require_quality_check requires at least one accepted_quality status"
            )

        if req_kind == "followup":
            if not counterpart:
                report.errors.append(f"step[{key}]: followup steps require a counterpart ('candidate' or 'confirmed')")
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

        if step.get("check_observability") and not counterpart:
            report.errors.append(f"step[{key}]: check_observability requires a counterpart target")

        if step.get("start_after") and step.get("fallback_for"):
            report.errors.append(f"step[{key}]: cannot combine start_after and fallback_for")

        for dep_field in ("start_after", "fallback_for", "cancel_if_observed"):
            dep = step.get(dep_field)
            if dep is not None and dep not in seen_keys:
                report.errors.append(
                    f"step[{key}]: {dep_field}='{dep}' must reference an earlier step in the plan"
                )

        seen_keys.add(key)
        if phase:
            steps_by_phase.setdefault(phase, []).append(step)

    _validate_objectives(plan, steps_by_phase, report)


def _validate_objectives(
    plan: dict[str, Any],
    steps_by_phase: dict[str, list[dict[str, Any]]],
    report: ValidationReport,
) -> None:
    objectives = plan.get("objectives") or {}
    phase_objectives = objectives.get("phase_objectives") or []
    seen_phases: set[str] = set()

    for obj in phase_objectives:
        if not isinstance(obj, dict):
            continue
        phase = obj.get("phase")
        if phase in seen_phases:
            report.errors.append(f"objectives: duplicate phase_objectives entry for '{phase}'")
        seen_phases.add(phase)

        min_fac = obj.get("min_facilities")
        obs_hours = obj.get("observe_within_hours")
        res_hours = obj.get("results_within_hours")

        if (
            isinstance(obs_hours, (int, float))
            and isinstance(res_hours, (int, float))
            and obs_hours > res_hours
        ):
            report.errors.append(
                f"objectives[{phase}]: observe_within_hours ({obs_hours}) cannot exceed results_within_hours ({res_hours})"
            )

        phase_steps = steps_by_phase.get(phase, [])
        eligible_facilities: set[str] = set()
        for step in phase_steps:
            key = step.get("key", "<unknown>")
            fid = (step.get("facility") or {}).get("facility_id")
            start_min = step.get("start_minute")
            turnaround = step.get("expected_turnaround_hours")

            if isinstance(start_min, int) and isinstance(obs_hours, (int, float)):
                start_hr = start_min / 60.0
                if start_hr < obs_hours and fid:
                    eligible_facilities.add(fid)
                elif start_hr >= obs_hours:
                    report.errors.append(
                        f"objectives[{phase}]: step '{key}' starts at {start_hr:.1f} h, after observe_within_hours ({obs_hours} h)"
                    )

                if (
                    isinstance(turnaround, (int, float))
                    and isinstance(res_hours, (int, float))
                    and start_hr + turnaround > res_hours
                ):
                    report.errors.append(
                        f"objectives[{phase}]: step '{key}' earliest result ({start_hr + turnaround:.1f} h) exceeds results_within_hours ({res_hours} h)"
                    )

        if isinstance(min_fac, int) and len(eligible_facilities) < min_fac:
            report.errors.append(
                f"objectives[{phase}]: min_facilities={min_fac} requires at least {min_fac} distinct facilities starting before {obs_hours} h, found {len(eligible_facilities)} ({sorted(eligible_facilities)})"
            )


def validate_plan_file(path: Path, schema_root: Path = SCHEMA_ROOT) -> ValidationReport:
    plan = json.loads(path.read_text(encoding="utf-8"))
    return validate_plan(plan, schema_root=schema_root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate coordinated observing campaign plans against JSON Schema and semantic rules."
    )
    parser.add_argument(
        "plans",
        nargs="+",
        type=Path,
        help="Path(s) to campaign plan JSON files.",
    )
    parser.add_argument(
        "--schema-root",
        type=Path,
        default=SCHEMA_ROOT,
        help="Override path to schema/v1 directory.",
    )
    args = parser.parse_args(argv)

    had_error = False
    for plan_path in args.plans:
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
