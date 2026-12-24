"""Tests for reusable strategy templates and $ref resolution."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tdamm_community_plans import (
    PLANS_ROOT,
    TEMPLATES_ROOT,
    TemplateResolutionError,
    collect_template_refs,
    discover_template_paths,
    load_plan,
    resolve_plan,
    validate_plan,
    validate_template_file,
)
from tdamm_community_plans.resolve import main as resolve_main

ALL_TEMPLATE_PATHS = discover_template_paths([TEMPLATES_ROOT])


def test_templates_directory_has_rubin_shared_strategies() -> None:
    assert len(ALL_TEMPLATE_PATHS) >= 9
    rel_names = {p.relative_to(TEMPLATES_ROOT).as_posix() for p in ALL_TEMPLATE_PATHS}
    assert "rubin/base-tiling.json" in rel_names
    assert "rubin/grb-night0-tiling.json" in rel_names
    assert "rubin/grb-night1-tiling.json" in rel_names
    assert "rubin/gw-gold-night0.json" in rel_names
    assert "rubin/gw-silver-night0.json" in rel_names
    assert "rubin/gw-bronze-night0.json" in rel_names


@pytest.mark.parametrize("template_path", ALL_TEMPLATE_PATHS)
def test_all_templates_pass_schema_and_facility_validation(template_path: Path) -> None:
    report = validate_template_file(template_path)
    assert report.ok, f"{template_path} failed validation:\n" + "\n".join(report.errors)


def test_rubin_grb_and_gw_plans_reference_shared_templates() -> None:
    raw_sgrb = load_plan(PLANS_ROOT / "grb" / "rubin-grb-short.json", resolve=False)
    refs = collect_template_refs(raw_sgrb)
    assert refs == {
        "rubin-sgrb-n0": "../../templates/rubin/grb-night0-tiling.json",
        "rubin-sgrb-n1": "../../templates/rubin/grb-night1-tiling.json",
    }

    resolved_sgrb = load_plan(PLANS_ROOT / "grb" / "rubin-grb-short.json", resolve=True)
    n0 = resolved_sgrb["steps"][0]
    assert "$ref" not in n0
    assert "template_id" not in n0
    # Inherited through chained $ref: base-tiling -> grb-night0-tiling -> rubin-grb-short
    assert n0["facility"]["facility_id"] == "rubin"
    assert n0["facility"]["program_hint"] == "Rubin ToO Short GRB"
    assert n0["payload"]["scheduler"] == "rubin_fbs"
    assert n0["payload"]["exposure_time"] == 30
    assert n0["payload"]["maximum_airmass"] == 2.0
    assert n0["payload"]["flushtime_hours"] == 24
    assert n0["payload"]["filter_sequence"] == ["r", "z", "r"]


def test_editing_single_template_propagates_to_all_referencing_plans(tmp_path: Path) -> None:
    tmpl_dir = tmp_path / "templates" / "rubin"
    tmpl_dir.mkdir(parents=True)
    (tmpl_dir / "base.json").write_text(
        json.dumps(
            {
                "template_id": "rubin/base",
                "request_kind": "observation_plan",
                "facility": {"facility_id": "rubin", "instrument": "LSSTCam"},
                "payload": {"exposure_time": 45, "maximum_airmass": 1.8},
            }
        ),
        encoding="utf-8",
    )
    (tmpl_dir / "night0.json").write_text(
        json.dumps(
            {
                "$ref": "base.json",
                "phase": "search",
                "payload": {"flushtime_hours": 24},
            }
        ),
        encoding="utf-8",
    )

    plan_a = resolve_plan(
        {
            "steps": [
                {
                    "$ref": "templates/rubin/night0.json",
                    "key": "step-a",
                    "payload": {"filter_sequence": ["g", "r"]},
                }
            ]
        },
        base_dir=tmp_path,
        templates_root=tmp_path / "templates",
    )
    plan_b = resolve_plan(
        {
            "steps": [
                {
                    "$ref": "templates/rubin/night0.json",
                    "key": "step-b",
                    "payload": {"maximum_airmass": 2.2},
                }
            ]
        },
        base_dir=tmp_path,
        templates_root=tmp_path / "templates",
    )

    # Both inherit the single base edit (exposure_time=45), while plan_b keeps its local override
    assert plan_a["steps"][0]["payload"]["exposure_time"] == 45
    assert plan_a["steps"][0]["payload"]["maximum_airmass"] == 1.8
    assert plan_b["steps"][0]["payload"]["exposure_time"] == 45
    assert plan_b["steps"][0]["payload"]["maximum_airmass"] == 2.2


def test_pointer_fragment_and_unset_override(tmp_path: Path) -> None:
    (tmp_path / "bundle.json").write_text(
        json.dumps(
            {
                "strategies": {
                    "gold": {
                        "phase": "search",
                        "payload": {"exposure_time": 30, "trim_area_deg2": 500},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    resolved = resolve_plan(
        {
            "steps": [
                {
                    "$ref": "bundle.json#/strategies/gold",
                    "key": "gold-n0",
                    "payload": {"$unset": ["trim_area_deg2"], "filters": "u,g,r,i"},
                }
            ]
        },
        base_dir=tmp_path,
    )
    payload = resolved["steps"][0]["payload"]
    assert payload == {"exposure_time": 30, "filters": "u,g,r,i"}


def test_cycle_and_missing_ref_raise_clean_errors(tmp_path: Path) -> None:
    (tmp_path / "a.json").write_text(json.dumps({"$ref": "b.json"}), encoding="utf-8")
    (tmp_path / "b.json").write_text(json.dumps({"$ref": "a.json"}), encoding="utf-8")

    with pytest.raises(TemplateResolutionError, match="Cyclic"):
        resolve_plan({"steps": [{"$ref": "a.json"}]}, base_dir=tmp_path)

    report = validate_plan({"steps": [{"$ref": "does-not-exist.json"}]}, base_dir=tmp_path)
    assert not report.ok
    assert any("not found" in err for err in report.errors)


def test_resolve_cli_outputs_flat_json_files(tmp_path: Path) -> None:
    out_dir = tmp_path / "resolved"
    rc = resolve_main([str(PLANS_ROOT), "--output-dir", str(out_dir)])
    assert rc == 0
    resolved_file = out_dir / "grb" / "rubin-grb-short.json"
    assert resolved_file.is_file()
    flat = json.loads(resolved_file.read_text(encoding="utf-8"))
    assert all("$ref" not in step for step in flat["steps"])
    assert validate_plan(flat).ok
