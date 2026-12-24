"""Tests for JSON Schemas, worked community plans, semantic rules, and SkyPortal compiler."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from tdamm_community_plans import (
    SCHEMA_ROOT,
    compile_to_skyportal,
    validate_plan,
    validate_plan_file,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
PLANS_DIR = REPO_ROOT / "plans"


@pytest.mark.parametrize("schema_path", sorted(SCHEMA_ROOT.rglob("*.schema.json")))
def test_all_schemas_are_valid_draft_2020_12(schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema"
    assert schema.get("$id"), f"{schema_path} must declare an $id"


@pytest.mark.parametrize("plan_path", sorted(PLANS_DIR.rglob("*.json")))
def test_all_worked_plans_pass_validation(plan_path: Path) -> None:
    report = validate_plan_file(plan_path)
    assert report.ok, f"{plan_path.name} failed validation:\n" + "\n".join(report.errors)


def _load_plan(name: str) -> dict:
    direct = PLANS_DIR / name
    if direct.is_file():
        return json.loads(direct.read_text(encoding="utf-8"))
    matches = list(PLANS_DIR.rglob(name))
    assert len(matches) == 1, f"Expected 1 plan named {name}, found {matches}"
    return json.loads(matches[0].read_text(encoding="utf-8"))


def test_rejects_production_dry_run() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    plan["dry_run"] = True
    report = validate_plan(plan)
    assert not report.ok
    assert any("dry_run" in err for err in report.errors)


def test_rejects_rehearsal_auto_publish() -> None:
    plan = _load_plan("gw-bns-ir1-rehearsal.json")
    plan["attribution"]["auto_publish"] = True
    report = validate_plan(plan)
    assert not report.ok
    assert any("auto_publish" in err for err in report.errors)


def test_rejects_forward_dependency_reference() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    plan["steps"][0]["start_after"] = "lco-rapid-phot"
    report = validate_plan(plan)
    assert not report.ok
    assert any("earlier step" in err for err in report.errors)


def test_rejects_impossible_facility_quorum() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    plan["objectives"]["phase_objectives"][0]["min_facilities"] = 4
    report = validate_plan(plan)
    assert not report.ok
    assert any("min_facilities=4" in err for err in report.errors)


def test_rejects_turnaround_violating_results_deadline() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    plan["steps"][0]["expected_turnaround_hours"] = 30
    report = validate_plan(plan)
    assert not report.ok
    assert any("exceeds results_within_hours" in err for err in report.errors)


def test_rejects_observe_deadline_after_results_deadline() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    plan["objectives"]["phase_objectives"][0]["observe_within_hours"] = 30
    report = validate_plan(plan)
    assert not report.ok
    assert any("cannot exceed results_within_hours" in err for err in report.errors)


def test_rejects_invalid_facility_payload() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    lco_step = next(s for s in plan["steps"] if s["key"] == "lco-rapid-phot")
    lco_step["payload"]["observation_choices"] = ["ztfg"]
    report = validate_plan(plan)
    assert not report.ok
    assert any("lco-sinistro" in err for err in report.errors)


def test_rejects_step_window_outside_gw_phase() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    plan["steps"][0]["start_minute"] = 15
    report = validate_plan(plan)
    assert not report.ok
    assert any("60-1440" in err for err in report.errors)


def test_rejects_undeclared_tier_on_step() -> None:
    plan = _load_plan("rubin-gw-bns-ir1.json")
    plan["steps"][0]["tiers"] = ["platinum"]
    report = validate_plan(plan)
    assert not report.ok
    assert any("platinum" in err for err in report.errors)


def test_rejects_missing_required_wavelength_in_phase() -> None:
    plan = _load_plan("tdamm-tde-nearby.json")
    plan["objectives"]["phase_objectives"][0]["required_wavelengths"].append("uv")
    report = validate_plan(plan)
    assert not report.ok
    assert any("required_wavelengths missing coverage" in err for err in report.errors)


def test_rejects_non_overlapping_simultaneous_steps() -> None:
    plan = _load_plan("tdamm-xrb-outburst-simultaneous.json")
    vla_step = next(s for s in plan["steps"] if s["key"] == "vla-xrb-rise-sim")
    vla_step["start_minute"] = 3000
    vla_step["end_minute"] = 4000
    report = validate_plan(plan)
    assert not report.ok
    assert any("non-overlapping windows" in err for err in report.errors)


def test_rejects_strict_simultaneity_without_simultaneous_step() -> None:
    plan = _load_plan("tdamm-xrb-outburst-simultaneous.json")
    for step in plan["steps"]:
        if step["phase"] == "state_transition":
            step.pop("simultaneous_with", None)
            step.pop("simultaneity_tolerance_minutes", None)
    report = validate_plan(plan)
    assert not report.ok
    assert any("require_strict_simultaneity" in err for err in report.errors)


def test_rejects_invalid_rubin_filter() -> None:
    plan = _load_plan("rubin-gw-bns-ir1.json")
    plan["steps"][0]["payload"]["filters"] = "J,H"
    report = validate_plan(plan)
    assert not report.ok
    assert any("rubin" in err for err in report.errors)


def test_compile_to_skyportal_produces_valid_payload() -> None:
    plan = _load_plan("gw-bns-ir1-production.json")
    compiled = compile_to_skyportal(
        plan,
        group_id=42,
        allocation_map={
            "ztf": 101,
            "winter": 102,
            "lco-sinistro": 103,
            "sedm": 104,
            "soar-ghts": 105,
            "nicer": 106,
        },
        broker_filter_map={"boom:gw-kilonova-fast": 7},
    )
    assert compiled["group_id"] == 42
    assert compiled["mode"] == "production"
    assert compiled["dry_run"] is False
    assert compiled["auto_publish"] is True
    assert compiled["broker_filter_ids"] == [7]
    assert len(compiled["steps"]) == len(plan["steps"])
    assert compiled["steps"][0]["allocation_id"] == 101
    assert compiled["steps"][-1]["allocation_id"] == 106
    assert "objectives" not in compiled
    assert "facility" not in compiled["steps"][0]


def test_compile_to_skyportal_with_tier_selection_and_strict_warnings() -> None:
    plan = _load_plan("rubin-gw-bns-ir1.json")

    # Strict mode refuses to silently drop unsupported SkyPortal criteria (area_metric, trim_to_area_deg2, min_observable_probability)
    with pytest.raises(ValueError, match="not enforced by SkyPortal"):
        compile_to_skyportal(
            plan,
            group_id=42,
            tier_id="gold",
            allocation_map={"rubin": 201},
            broker_filter_map={"boom:rubin-gw-kilonova": 9},
        )

    # Non-strict mode emits explicit UserWarnings for dropped criteria and preserves all supported cuts + MMAAPI fields
    with pytest.warns(UserWarning, match="not enforced by SkyPortal"):
        gold = compile_to_skyportal(
            plan,
            group_id=42,
            tier_id="gold",
            allocation_map={"rubin": 201},
            broker_filter_map={"boom:rubin-gw-kilonova": 9},
            strict=False,
            downgrade_non_cancelable_auto_send=True,
        )
    assert gold["plan_key"] == "rubin-gw-bns-ir1-gold"
    assert gold["criteria"]["max_area_deg2"] == 100
    assert "min_area_deg2" not in gold["criteria"]
    assert gold["criteria"]["max_far_hz"] == 1.6e-08
    assert gold["criteria"]["min_bns_nsbh_prob"] == 0.9
    assert gold["criteria"]["min_has_remnant"] == 0.1
    assert gold["criteria"]["min_galactic_latitude_deg"] == 10
    assert gold["criteria"]["chirp_mass_solar"] == {"max": 2.3, "min_probability": 0.9}
    assert [s["key"] for s in gold["steps"]] == ["rubin-gold-n0", "rubin-gold-n123"]
    assert gold["steps"][0]["auto_send"] is False
    for req_key in ("filters", "filter_strategy", "schedule_type", "schedule_strategy", "integrated_probability"):
        assert req_key in gold["steps"][0]["payload"]

    # Silver and Bronze carry explicit lower bounds (min_area_deg2) so a Gold event cannot trigger them
    with pytest.warns(UserWarning):
        silver = compile_to_skyportal(
            plan,
            group_id=42,
            tier_id="silver",
            allocation_map={"rubin": 201},
            broker_filter_map={"boom:rubin-gw-kilonova": 9},
            strict=False,
            downgrade_non_cancelable_auto_send=True,
        )
    assert silver["plan_key"] == "rubin-gw-bns-ir1-silver"
    assert silver["criteria"]["min_area_deg2"] == 100
    assert silver["criteria"]["max_area_deg2"] == 500

    with pytest.warns(UserWarning):
        bronze = compile_to_skyportal(
            plan,
            group_id=42,
            tier_id="bronze",
            allocation_map={"rubin": 201},
            broker_filter_map={"boom:rubin-gw-kilonova": 9},
            strict=False,
            downgrade_non_cancelable_auto_send=True,
        )
    assert bronze["plan_key"] == "rubin-gw-bns-ir1-bronze"
    assert bronze["criteria"]["min_area_deg2"] == 500
    assert bronze["criteria"]["max_area_deg2"] == 1500
    assert [s["key"] for s in bronze["steps"]] == ["rubin-bronze-n0", "rubin-bronze-n123"]


def test_compile_bbh_plan_uses_max_has_ns_and_allows_zero_has_ns() -> None:
    plan = _load_plan("gw-bbh-agn.json")
    compiled = compile_to_skyportal(
        plan,
        group_id=42,
        allocation_map={"lco-sinistro": 301, "winter": 302, "soar-ghts": 303},
        broker_filter_map={"boom:gw-agn-flare": 12},
    )
    assert compiled["plan_key"] == "gw-bbh-agn-flare"
    assert compiled["criteria"]["max_has_ns"] == 0.1
    assert compiled["criteria"]["min_has_ns"] is None


def test_compile_to_skyportal_stage2_m4opt_scheduler() -> None:
    plan = _load_plan("rubin-gw-bns-ir1.json")
    with pytest.warns(UserWarning):
        gold_m4opt = compile_to_skyportal(
            plan,
            group_id=42,
            tier_id="gold",
            scheduler="m4opt",
            allocation_map={"rubin": 201},
            broker_filter_map={"boom:rubin-gw-kilonova": 9},
            strict=False,
            downgrade_non_cancelable_auto_send=True,
        )
    step0 = gold_m4opt["steps"][0]["payload"]
    assert step0["scheduler"] == "m4opt"
    assert step0["visits"] == 3
    for gwemopt_only in ("schedule_type", "schedule_strategy", "filter_strategy"):
        assert gwemopt_only not in step0


def test_compile_to_skyportal_reports_missing_mappings() -> None:
    plan = copy.deepcopy(_load_plan("gw-bns-ir1-production.json"))
    with pytest.raises(ValueError, match="Missing allocation_map"):
        compile_to_skyportal(
            plan,
            group_id=42,
            allocation_map={"ztf": 101},
            broker_filter_map={"boom:gw-kilonova-fast": 7},
        )


def test_compile_layered_search_triage_and_characterization_plans() -> None:
    ztf_search = compile_to_skyportal(
        _load_plan("ztf-gw-bns-nsbh-search.json"),
        group_id=42,
        allocation_map={"ztf": 101},
    )
    assert ztf_search["plan_key"] == "ztf-gw-bns-nsbh-search"
    assert ztf_search["criteria"]["min_has_ns"] == 0.01
    assert ztf_search["criteria"]["max_area_deg2"] == 2000
    assert ztf_search["criteria"]["max_far_hz"] == 3.858e-07
    assert ztf_search["steps"][0]["cancel_on_confirmed_counterpart"] is True
    assert ztf_search["steps"][0]["adapt_on_skymap_update"] is True
    assert ztf_search["steps"][0]["payload"]["program_id"] == "Partnership"
    assert ztf_search["steps"][0]["payload"]["subprogram_name"] == "GW"
    assert ztf_search["steps"][0]["payload"]["filters"] == "ztfg,ztfr"

    triage = compile_to_skyportal(
        _load_plan("gw-candidate-triage.json"),
        group_id=42,
        allocation_map={"lco-sinistro": 102, "winter": 103, "sedm": 104, "soar-ghts": 105},
        broker_filter_map={"boom:gw-kilonova-fast": 7},
    )
    assert triage["plan_key"] == "gw-candidate-triage"
    assert triage["criteria"]["require_broker_match"] is True
    assert triage["steps"][0]["max_candidates"] == 10
    assert triage["steps"][0]["candidate_ranking"] == "skymap_probability"
    assert all(s["cancel_on_confirmed_counterpart"] is True for s in triage["steps"])

    char = compile_to_skyportal(
        _load_plan("gw-counterpart-characterization.json"),
        group_id=42,
        allocation_map={"soar-ghts": 105, "lco-sinistro": 102, "nicer": 106},
    )
    assert char["plan_key"] == "gw-counterpart-characterization"
    assert char["criteria"]["require_confirmed_counterpart"] is True
    assert all(s["counterpart"] == "confirmed" for s in char["steps"])


def test_compile_rubin_gw_neutrino_grb_and_galactic_sn_plans() -> None:
    alloc_map = {"rubin": 201}
    filter_map = {
        "boom:rubin-gw-kilonova": 10,
        "boom:rubin-gw-agn-flare": 11,
        "boom:rubin-lensed-kilonova": 12,
        "boom:rubin-galactic-sn": 13,
        "boom:rubin-grb-afterglow": 14,
        "ampel:rubin-neutrino-counterpart": 17,
    }
    compiled_count = 0
    for path in sorted(PLANS_DIR.rglob("rubin-*.json")):
        plan = json.loads(path.read_text(encoding="utf-8"))
        if plan["trigger"]["trigger_type"] == "solar_system":
            continue
        tiers = [
            t["tier_id"]
            for t in (plan["trigger"].get("tiers") or [])
            if not t.get("requires_advisory_board")
        ]
        for tid in tiers or [None]:
            out = compile_to_skyportal(
                plan,
                group_id=42,
                tier_id=tid,
                allocation_map=alloc_map,
                broker_filter_map=filter_map,
                strict=False,
                downgrade_non_cancelable_auto_send=True,
            )
            assert out["trigger_type"] == plan["trigger"]["trigger_type"]
            assert out["steps"]
            compiled_count += 1
    assert compiled_count >= 22
