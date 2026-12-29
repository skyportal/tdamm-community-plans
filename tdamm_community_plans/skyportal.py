"""Compile portable community campaign plans into SkyPortal CampaignPlanInput payloads."""

from __future__ import annotations

import warnings
from collections.abc import Mapping
from typing import Any

from .resolve import resolve_plan
from .validate import GW_PHASES, validate_plan

# GW trigger criteria enforced natively by SkyPortal's GwTriggerCriteria.
SKYPORTAL_GW_CRITERIA_KEYS = frozenset(
    {
        "area_metric",
        "min_area_deg2",
        "max_area_deg2",
        "min_observable_probability",
        "max_distance_mpc",
        "min_has_ns",
        "max_has_ns",
        "max_far_hz",
        "min_bns_nsbh_prob",
        "min_has_remnant",
        "min_has_ssm",
        "min_has_mass_gap",
        "max_nsbh_prob",
        "min_galactic_latitude_deg",
        "chirp_mass_solar",
        "alert_group",
        "alert_search",
        "min_instruments",
        "require_grb",
        "require_broker_match",
        "require_confirmed_counterpart",
    }
)

SKYPORTAL_NEUTRINO_CRITERIA_KEYS = frozenset(
    {
        "min_p_astro",
        "p_astro_metric",
        "min_energy_tev",
        "min_observable_probability",
        "min_galactic_latitude_deg",
        "max_airmass",
        "min_observable_duration_minutes",
        "exclude_data_quality_issues",
        "multi_messenger_coincidence",
    }
)

SKYPORTAL_GRB_CRITERIA_KEYS = frozenset(
    {
        "area_metric",
        "min_area_deg2",
        "max_area_deg2",
        "min_observable_probability",
        "min_galactic_latitude_deg",
        "max_airmass",
        "max_moon_illumination",
        "max_extinction_av_mag",
        "max_redshift",
        "observable_within_hours",
        "duration_t90_sec",
        "min_ep_z_mev",
        "min_ml_merger_probability",
        "require_high_polarization_flag",
        "require_repeated_flaring",
        "min_cluster_overlap_fraction",
        "min_local_galaxy_overlap_fraction",
        "multi_messenger_coincidence",
    }
)

SKYPORTAL_GALACTIC_SN_CRITERIA_KEYS = frozenset(
    {
        "max_galactic_latitude_deg",
        "max_airmass",
    }
)

SKYPORTAL_CRITERIA_KEYS_BY_TRIGGER = {
    "gw": SKYPORTAL_GW_CRITERIA_KEYS,
    "neutrino": SKYPORTAL_NEUTRINO_CRITERIA_KEYS,
    "grb": SKYPORTAL_GRB_CRITERIA_KEYS,
    "galactic_sn": SKYPORTAL_GALACTIC_SN_CRITERIA_KEYS,
}

SKYPORTAL_PHASES_BY_TRIGGER = {
    "gw": frozenset({"prompt", "search", "characterization", "monitoring"}),
    "neutrino": frozenset({"prompt", "search", "early_followup", "characterization", "monitoring"}),
    "grb": frozenset({"prompt", "search", "early_followup", "characterization", "monitoring", "late_time"}),
    "galactic_sn": frozenset({"prompt", "search", "characterization"}),
}

# Facilities whose SkyPortal observation-plan API does not yet implement remote send/remove.
SKYPORTAL_NON_CANCELABLE_OBSPLAN_FACILITIES = frozenset({"rubin"})

# Rubin payload keys that belong to the portable TDAMM spec rather than SkyPortal's MMAAPI schema.
_RUBIN_MMAAPI_KEYS = frozenset(
    {
        "filters",
        "filter_strategy",
        "schedule_type",
        "schedule_strategy",
        "exposure_time",
        "maximum_airmass",
        "integrated_probability",
        "galactic_plane",
        "galactic_latitude",
        "minimum_time_difference",
        "max_nb_tiles",
        "scheduler",
    }
)


def _translate_rubin_obsplan_payload(
    payload: dict[str, Any], *, scheduler: str = "gwemopt"
) -> dict[str, Any]:
    """Translate a portable Rubin ToO payload into SkyPortal MMAAPI (gwemopt or m4opt) schema."""
    out: dict[str, Any] = {}
    if "filters" in payload:
        out["filters"] = payload["filters"]
    elif payload.get("filter_sequence"):
        seen: list[str] = []
        for filt in payload["filter_sequence"]:
            if filt not in seen:
                seen.append(filt)
        out["filters"] = ",".join(seen)

    out["exposure_time"] = payload["exposure_time"]
    out["maximum_airmass"] = payload["maximum_airmass"]
    out["integrated_probability"] = payload.get("integrated_probability", 90)

    if payload.get("galactic_plane_avoidance_deg") is not None:
        out["galactic_plane"] = True
        out["galactic_latitude"] = payload["galactic_plane_avoidance_deg"]

    if scheduler == "m4opt":
        out["scheduler"] = "m4opt"
        out["visits"] = int(
            payload.get("visits") or payload.get("n_scans") or payload.get("n_exposures_per_visit") or 2
        )
        if payload.get("max_fields") is not None:
            out["max_fields"] = int(payload["max_fields"])
        return out

    out["filter_strategy"] = payload.get("filter_strategy", "block")
    out["schedule_type"] = payload.get("schedule_type", "greedy_slew")
    out["schedule_strategy"] = payload.get("schedule_strategy", "tiling")
    if payload.get("min_visit_separation_minutes") is not None:
        out["minimum_time_difference"] = payload["min_visit_separation_minutes"]
    if payload.get("max_fields") is not None:
        out["max_nb_tiles"] = payload["max_fields"]

    return {k: v for k, v in out.items() if k in _RUBIN_MMAAPI_KEYS}


def _translate_m4opt_obsplan_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Translate a gwemopt/portable observation-plan payload into SkyPortal's M4OPT schema."""
    out: dict[str, Any] = {
        "scheduler": "m4opt",
        "filters": payload["filters"],
        "exposure_time": payload["exposure_time"],
        "maximum_airmass": payload["maximum_airmass"],
        "integrated_probability": payload.get("integrated_probability", 90),
        "visits": int(payload.get("visits") or payload.get("n_scans") or 2),
    }
    if payload.get("max_fields") is not None:
        out["max_fields"] = int(payload["max_fields"])
    elif payload.get("max_nb_tiles") is not None:
        out["max_fields"] = int(payload["max_nb_tiles"])
    if payload.get("galactic_plane") is not None:
        out["galactic_plane"] = payload["galactic_plane"]
    if payload.get("galactic_latitude") is not None:
        out["galactic_latitude"] = payload["galactic_latitude"]
    if payload.get("field_ids") is not None:
        out["field_ids"] = list(payload["field_ids"])
    return out


def compile_to_skyportal(
    plan: dict[str, Any],
    *,
    group_id: int,
    allocation_map: Mapping[str, int] | None = None,
    broker_filter_map: Mapping[str, int] | None = None,
    tier_id: str | None = None,
    scheduler: str | None = None,
    validate: bool = True,
    strict: bool = True,
    downgrade_non_cancelable_auto_send: bool = False,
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
    tier_id:
        Optional tier selector (e.g. ``"gold"``, ``"silver"``, ``"bronze"``) when compiling
        a multi-tier plan into a single SkyPortal CampaignPlanInput. Applies both
        ``min_area_deg2`` and ``max_area_deg2`` tier bounds so tiers remain mutually exclusive.
    validate:
        When True (default), validate the community plan first and raise ValueError on errors.
    strict:
        When True (default), raise ``ValueError`` if the plan specifies trigger criteria
        that SkyPortal cannot yet enforce (preventing silent over-triggering) or sets
        ``auto_send=True`` for a production facility without remote cancel support.
        When False, emit ``UserWarning`` for every dropped criterion instead of raising.
    downgrade_non_cancelable_auto_send:
        When True, downgrade ``auto_send=True`` to ``False`` (with a warning) on production
        steps targeting facilities whose SkyPortal API does not yet support remote cancel
        (such as Rubin), allowing observation plans to be generated for manual dispatch.
    """
    if group_id < 1:
        raise ValueError("group_id must be a positive integer")

    plan = resolve_plan(plan)
    if validate:
        report = validate_plan(plan)
        if not report.ok:
            raise ValueError("Invalid campaign plan:\n" + "\n".join(report.errors))

    trigger = plan["trigger"]
    trigger_type = trigger["trigger_type"]
    if trigger_type not in SKYPORTAL_CRITERIA_KEYS_BY_TRIGGER:
        raise ValueError(
            f"SkyPortal CampaignPlanInput currently supports trigger_type in "
            f"{sorted(SKYPORTAL_CRITERIA_KEYS_BY_TRIGGER)} only (got '{trigger_type}')"
        )

    alloc_map = dict(allocation_map or {})
    filter_map = dict(broker_filter_map or {})

    raw_criteria = dict(trigger.get("criteria") or {})
    tier_cfg: dict[str, Any] | None = None
    if tier_id is not None:
        tiers = {t["tier_id"]: t for t in (trigger.get("tiers") or [])}
        if tier_id not in tiers:
            raise ValueError(f"Unknown tier_id '{tier_id}' (available: {sorted(tiers)})")
        tier_cfg = tiers[tier_id]
        if "min_area_deg2" in tier_cfg:
            raw_criteria["min_area_deg2"] = tier_cfg["min_area_deg2"]
        else:
            raw_criteria.pop("min_area_deg2", None)
        if "max_area_deg2" in tier_cfg:
            raw_criteria["max_area_deg2"] = tier_cfg["max_area_deg2"]
        if "max_distance_mpc" in tier_cfg:
            raw_criteria["max_distance_mpc"] = tier_cfg["max_distance_mpc"]

    gov = plan.get("governance") or {}
    activation_mode = gov.get("activation_mode", "automatic")
    tier_requires_board = bool(tier_cfg and tier_cfg.get("requires_advisory_board"))
    if activation_mode == "notify_only":
        decision_mode = "notify_only"
    elif activation_mode == "advisory_board_vetted" or tier_requires_board:
        decision_mode = "advisory"
    else:
        decision_mode = "execute"

    supported_keys = SKYPORTAL_CRITERIA_KEYS_BY_TRIGGER[trigger_type]
    unsupported_criteria = sorted(k for k in raw_criteria if k not in supported_keys)
    if unsupported_criteria:
        msg = (
            f"Plan '{plan['plan_id']}' defines trigger criteria not enforced by SkyPortal "
            f"({', '.join(unsupported_criteria)}); dropping them could cause over-triggering"
        )
        if strict:
            raise ValueError(msg + ". Pass strict=False to compile anyway with warnings.")
        warnings.warn(msg, UserWarning, stacklevel=2)

    criteria = {k: raw_criteria[k] for k in sorted(supported_keys) if k in raw_criteria}
    if trigger_type == "gw":
        # Forward notice_stage constraints (e.g. ["initial"]) to SkyPortal GW trigger rules
        stages = [
            s
            for s in (trigger.get("notice_stage") or [])
            if s != "retraction_excluded"
        ]
        if stages:
            criteria["notice_stage"] = stages
        # If the plan uses max_has_ns (e.g. BBH), Burst-only alert_group, or SSM/MassGap
        # cuts without min_has_ns, explicitly set min_has_ns=None so SkyPortal does not
        # apply its default BNS cut.
        if "min_has_ns" not in criteria and any(
            k in criteria
            for k in ("max_has_ns", "min_has_ssm", "min_has_mass_gap", "alert_group")
        ):
            criteria["min_has_ns"] = None
        if (
            "max_distance_mpc" not in criteria
            and criteria.get("alert_group") == ["Burst"]
        ):
            criteria["max_distance_mpc"] = None
    elif trigger_type == "neutrino":
        if trigger.get("alert_streams"):
            criteria["alert_streams"] = list(trigger["alert_streams"])
        if "retraction_excluded" in (trigger.get("notice_stage") or []):
            criteria["require_not_retracted"] = True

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

    selected_steps = [
        step
        for step in plan["steps"]
        if tier_id is None or not step.get("tiers") or tier_id in step.get("tiers", [])
    ]

    mode = plan.get("mode", "production")
    dry_run = bool(plan.get("dry_run", mode == "rehearsal"))
    is_rehearsal_dry_run = mode == "rehearsal" and dry_run

    compiled_steps: list[dict[str, Any]] = []
    missing_allocs: list[str] = []

    allowed_phases = SKYPORTAL_PHASES_BY_TRIGGER[trigger_type]
    for step in selected_steps:
        key = step["key"]
        phase = step["phase"]
        if phase not in allowed_phases:
            raise ValueError(
                f"Step '{key}' uses extended phase '{phase}' not yet supported by SkyPortal {trigger_type} CampaignPlanInput"
            )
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

        request_kind = step.get("request_kind", "observation_plan")
        auto_send = False if tier_requires_board else bool(step.get("auto_send", False))
        require_approval = bool(step.get("require_approval", False)) or tier_requires_board
        if (
            auto_send
            and not is_rehearsal_dry_run
            and request_kind == "observation_plan"
            and fid in SKYPORTAL_NON_CANCELABLE_OBSPLAN_FACILITIES
        ):
            msg = (
                f"Step '{key}' sets auto_send=true for '{fid}', whose SkyPortal API does not "
                "yet support sending and removing (canceling) observation plans"
            )
            if downgrade_non_cancelable_auto_send:
                warnings.warn(
                    msg + "; downgrading auto_send=false for manual dispatch",
                    UserWarning,
                    stacklevel=2,
                )
                auto_send = False
            elif strict:
                raise ValueError(
                    msg + ". Pass downgrade_non_cancelable_auto_send=True to compile with auto_send=False."
                )

        step_scheduler = scheduler or step["payload"].get("scheduler") or "gwemopt"
        if fid == "rubin" and request_kind == "observation_plan":
            target_sched = "m4opt" if step_scheduler == "m4opt" else "gwemopt"
            payload = _translate_rubin_obsplan_payload(
                step["payload"], scheduler=target_sched
            )
        elif step_scheduler == "m4opt" and request_kind == "observation_plan":
            payload = _translate_m4opt_obsplan_payload(step["payload"])
        else:
            payload = dict(step["payload"])

        compiled_step: dict[str, Any] = {
            "key": key,
            "phase": phase,
            "allocation_id": allocation_id,
            "request_kind": request_kind,
            "start_minute": step["start_minute"],
            "end_minute": step["end_minute"],
            "payload": payload,
            "auto_send": auto_send,
            "require_approval": require_approval,
            "check_observability": bool(step.get("check_observability", False)),
            "require_quality_check": bool(step.get("require_quality_check", False)),
            "accepted_quality": list(step.get("accepted_quality", ["pass"])),
        }

        for optional_key in (
            "approval_timeout_minutes",
            "counterpart",
            "max_candidates",
            "candidate_ranking",
            "cancel_on_confirmed_counterpart",
            "adapt_on_skymap_update",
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

    plan_key = f"{plan['plan_id']}-{tier_id}" if tier_id else plan["plan_id"]

    return {
        "group_id": int(group_id),
        "plan_key": plan_key,
        "enabled": bool(plan.get("enabled", True)),
        "trigger_type": trigger["trigger_type"],
        "mode": mode,
        "decision_mode": decision_mode,
        "dry_run": dry_run,
        "auto_publish": bool((plan.get("attribution") or {}).get("auto_publish", False)),
        "criteria": criteria,
        "broker_filter_ids": broker_filter_ids,
        "steps": compiled_steps,
    }
