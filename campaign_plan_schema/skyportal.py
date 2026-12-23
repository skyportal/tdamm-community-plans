"""Compile portable community campaign plans into SkyPortal CampaignPlanInput payloads."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .validate import validate_plan


def compile_to_skyportal(
    plan: dict[str, Any],
    *,
    group_id: int,
    allocation_map: Mapping[str, int] | None = None,
    broker_filter_map: Mapping[str, int] | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    """Translate a portable community campaign plan into a SkyPortal POST /api/campaign_plans/{group_id} body.

    Parameters
    ----------
    plan:
        Community observing plan dict conforming to schema/v1/core/plan.schema.json.
    group_id:
        Target SkyPortal group ID holding the participating allocations.
    allocation_map:
        Mapping from portable ``facility.facility_id`` (or ``step.key``) to local
        SkyPortal ``allocation_id`` integers. Step-key overrides take precedence over
        ``facility_id`` entries, which take precedence over an inline ``facility.allocation_id``.
    broker_filter_map:
        Mapping from portable ``trigger.broker_filters`` names (e.g. ``"boom:gw-kilonova-fast"``)
        to local SkyPortal ``Filter.id`` integers.
    validate:
        When True (default), validate the community plan first and raise ValueError on errors.
    """
    if group_id < 1:
        raise ValueError("group_id must be a positive integer")

    if validate:
        report = validate_plan(plan)
        if not report.ok:
            raise ValueError("Invalid campaign plan:\n" + "\n".join(report.errors))

    alloc_map = dict(allocation_map or {})
    filter_map = dict(broker_filter_map or {})

    trigger = plan["trigger"]
    criteria = dict(trigger.get("criteria") or {})

    broker_filter_ids: list[int] = list(trigger.get("broker_filter_ids") or [])
    missing_filters: list[str] = []
    for name in trigger.get("broker_filters") or []:
        if name in filter_map:
            fid = int(filter_map[name])
            if fid not in broker_filter_ids:
                broker_filter_ids.append(fid)
        elif not broker_filter_ids:
            missing_filters.append(name)

    if missing_filters:
        raise ValueError(
            f"Missing broker_filter_map entries for portable filters: {', '.join(missing_filters)}"
        )

    compiled_steps: list[dict[str, Any]] = []
    missing_allocs: list[str] = []

    for step in plan["steps"]:
        key = step["key"]
        facility = step["facility"]
        fid = facility["facility_id"]

        if key in alloc_map:
            allocation_id = int(alloc_map[key])
        elif fid in alloc_map:
            allocation_id = int(alloc_map[fid])
        elif facility.get("allocation_id") is not None:
            allocation_id = int(facility["allocation_id"])
        else:
            missing_allocs.append(f"{key} ({fid})")
            continue

        compiled_step: dict[str, Any] = {
            "key": key,
            "phase": step["phase"],
            "allocation_id": allocation_id,
            "request_kind": step.get("request_kind", "observation_plan"),
            "start_minute": step["start_minute"],
            "end_minute": step["end_minute"],
            "payload": dict(step["payload"]),
            "auto_send": bool(step.get("auto_send", False)),
            "require_approval": bool(step.get("require_approval", False)),
            "check_observability": bool(step.get("check_observability", False)),
            "require_quality_check": bool(step.get("require_quality_check", False)),
            "accepted_quality": list(step.get("accepted_quality", ["pass"])),
        }

        for optional_key in (
            "approval_timeout_minutes",
            "counterpart",
            "min_observed_fraction",
            "start_after",
            "cancel_if_observed",
            "fallback_for",
        ):
            if step.get(optional_key) is not None:
                compiled_step[optional_key] = step[optional_key]

        compiled_steps.append(compiled_step)

    if missing_allocs:
        raise ValueError(
            f"Missing allocation_map entries for steps: {', '.join(missing_allocs)}"
        )

    return {
        "group_id": int(group_id),
        "enabled": bool(plan.get("enabled", True)),
        "trigger_type": trigger["trigger_type"],
        "mode": plan.get("mode", "production"),
        "dry_run": bool(plan.get("dry_run", plan.get("mode") == "rehearsal")),
        "auto_publish": bool((plan.get("attribution") or {}).get("auto_publish", False)),
        "criteria": criteria,
        "broker_filter_ids": broker_filter_ids,
        "steps": compiled_steps,
    }
