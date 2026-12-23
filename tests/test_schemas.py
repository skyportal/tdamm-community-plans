"""Tests for JSON Schemas, worked community plans, semantic rules, and SkyPortal compiler."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from campaign_plan_schema import (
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


@pytest.mark.parametrize("plan_path", sorted(PLANS_DIR.glob("*.json")))
def test_all_worked_plans_pass_validation(plan_path: Path) -> None:
    report = validate_plan_file(plan_path)
    assert report.ok, f"{plan_path.name} failed validation:\n" + "\n".join(report.errors)


def _load_prod_plan() -> dict:
    return json.loads((PLANS_DIR / "gw-bns-ir1-production.json").read_text(encoding="utf-8"))


def test_rejects_production_dry_run() -> None:
    plan = _load_prod_plan()
    plan["dry_run"] = True
    report = validate_plan(plan)
    assert not report.ok
    assert any("dry_run" in err for err in report.errors)


def test_rejects_rehearsal_auto_publish() -> None:
    plan = json.loads((PLANS_DIR / "gw-bns-ir1-rehearsal.json").read_text(encoding="utf-8"))
    plan["attribution"]["auto_publish"] = True
    report = validate_plan(plan)
    assert not report.ok
    assert any("auto_publish" in err for err in report.errors)


def test_rejects_forward_dependency_reference() -> None:
    plan = _load_prod_plan()
    plan["steps"][0]["start_after"] = "lco-rapid-phot"
    report = validate_plan(plan)
    assert not report.ok
    assert any("earlier step" in err for err in report.errors)


def test_rejects_impossible_facility_quorum() -> None:
    plan = _load_prod_plan()
    # Search phase has 3 distinct facilities (ztf, winter, lco-sinistro); requiring 4 must fail.
    plan["objectives"]["phase_objectives"][0]["min_facilities"] = 4
    report = validate_plan(plan)
    assert not report.ok
    assert any("min_facilities=4" in err for err in report.errors)


def test_rejects_turnaround_violating_results_deadline() -> None:
    plan = _load_prod_plan()
    # Search results_within_hours is 24 h; a step starting at 1 h with 30 h turnaround violates SLA.
    plan["steps"][0]["expected_turnaround_hours"] = 30
    report = validate_plan(plan)
    assert not report.ok
    assert any("exceeds results_within_hours" in err for err in report.errors)


def test_rejects_observe_deadline_after_results_deadline() -> None:
    plan = _load_prod_plan()
    plan["objectives"]["phase_objectives"][0]["observe_within_hours"] = 30
    report = validate_plan(plan)
    assert not report.ok
    assert any("cannot exceed results_within_hours" in err for err in report.errors)


def test_rejects_invalid_facility_payload() -> None:
    plan = _load_prod_plan()
    # LCO Sinistro does not accept "ztfg" as an observation choice.
    lco_step = next(s for s in plan["steps"] if s["key"] == "lco-rapid-phot")
    lco_step["payload"]["observation_choices"] = ["ztfg"]
    report = validate_plan(plan)
    assert not report.ok
    assert any("lco-sinistro" in err for err in report.errors)


def test_rejects_step_window_outside_gw_phase() -> None:
    plan = _load_prod_plan()
    plan["steps"][0]["start_minute"] = 15  # search phase starts at minute 60
    report = validate_plan(plan)
    assert not report.ok
    assert any("60-1440" in err for err in report.errors)


def test_compile_to_skyportal_produces_valid_payload() -> None:
    plan = _load_prod_plan()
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


def test_compile_to_skyportal_reports_missing_mappings() -> None:
    plan = copy.deepcopy(_load_prod_plan())
    with pytest.raises(ValueError, match="Missing allocation_map"):
        compile_to_skyportal(
            plan,
            group_id=42,
            allocation_map={"ztf": 101},
            broker_filter_map={"boom:gw-kilonova-fast": 7},
        )
