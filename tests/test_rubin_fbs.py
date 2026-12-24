"""Tests for compiling TDAMM community Rubin plans into rubin_scheduler ToOScriptedSurvey specs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tdamm_community_plans import compile_to_rubin_fbs, validate_plan

PLANS_DIR = Path(__file__).resolve().parents[1] / "plans"


def _load(name: str) -> dict:
    direct = PLANS_DIR / name
    if direct.is_file():
        return json.loads(direct.read_text(encoding="utf-8"))
    matches = list(PLANS_DIR.rglob(name))
    assert len(matches) == 1, f"Expected 1 plan named {name}, found {matches}"
    return json.loads(matches[0].read_text(encoding="utf-8"))


def test_rubin_gw_bns_ir1_compiles_all_three_tiers_to_too_scripted_survey():
    plan = _load("rubin-gw-bns-ir1.json")
    assert validate_plan(plan).ok

    surveys = compile_to_rubin_fbs(plan)
    assert [s["tier_id"] for s in surveys] == ["gold", "silver", "bronze"]

    gold, silver, bronze = surveys
    assert gold["too_types_to_follow"] == ["GW_case_B"]
    assert gold["times"] == [1.0, 3.0, 5.0, 24.0, 48.0, 72.0]
    assert gold["bands_at_times"] == ["ugri", "ugri", "ugri", "giz", "giz", "giz"]
    assert gold["nvis"] == [1, 1, 1, 3, 3, 3]
    assert gold["exptimes"] == [30.0] * 6
    assert gold["flushtime"] == 48.0
    assert gold["n_snaps"] == 1
    assert gold["event_gen_detailers"] == [
        {
            "detailer": "BandPickToODetailer",
            "band_start": "z",
            "band_end": "u",
            "distance_limit": 30e10,
            "check_mounted": True,
            "require_dark": True,
        }
    ]

    assert silver["too_types_to_follow"] == ["GW_case_D"]
    assert silver["bands_at_times"] == ["gi"] * 5
    assert silver["nvis"] == [1, 1, 3, 3, 3]

    assert bronze["too_types_to_follow"] == ["GW_bronze"]
    assert bronze["nvis"] == [1, 1, 1, 1]


def test_rubin_neutrino_suite_compiles_with_4x30s_and_repeat_filters():
    std = _load("rubin-neutrino-standard.json")
    assert validate_plan(std).ok
    std_surveys = compile_to_rubin_fbs(std)
    assert len(std_surveys) == 1
    s = std_surveys[0]
    assert s["too_types_to_follow"] == ["neutrino"]
    assert s["flushtime"] == 480.0
    # Night 0 deep g (4x30s at 0.0 h) + r,z (1x30s at 0.25 h)
    assert s["times"][0] == 0.0
    assert s["bands_at_times"][0] == "g"
    assert s["nvis"][0] == 4
    assert s["exptimes"][0] == 30.0
    assert 0.25 in s["times"]
    assert all(e == 30.0 for e in s["exptimes"])

    ehe = _load("rubin-neutrino-ehe.json")
    assert validate_plan(ehe).ok
    ehe_s = compile_to_rubin_fbs(ehe)[0]
    assert ehe_s["too_types_to_follow"] == ["neutrino_ehe"]
    assert ehe_s["flushtime"] == 480.0
    assert all(n == 4 for n in ehe_s["nvis"])
    assert all(e == 30.0 for e in ehe_s["exptimes"])

    coinc = _load("rubin-neutrino-coincidence.json")
    assert validate_plan(coinc).ok
    coinc_s = compile_to_rubin_fbs(coinc)[0]
    assert coinc_s["too_types_to_follow"] == ["neutrino_coincidence"]
    assert coinc_s["flushtime"] == 48.0
    # Night 0 repeat filter sequence ["r", "g", "r", "z"] expanded at 15-min spacing
    assert coinc_s["bands_at_times"][:4] == ["r", "g", "r", "z"]
    assert coinc_s["times"][:4] == [0.0, 0.25, 0.5, 0.75]
    assert coinc_s["times"][4] == 24.0
    assert coinc_s["bands_at_times"][4] == "rgz"


def test_compile_to_rubin_fbs_rejects_non_rubin_plan():
    plan = _load("gw-bns-ir1-production.json")
    with pytest.raises(ValueError, match="no Rubin"):
        compile_to_rubin_fbs(plan)


def test_all_rubin_plans_compile_to_valid_fbs_surveys():
    rubin_plans = sorted(PLANS_DIR.rglob("rubin-*.json"))
    assert len(rubin_plans) >= 18
    for path in rubin_plans:
        plan = json.loads(path.read_text(encoding="utf-8"))
        assert validate_plan(plan).ok, f"{path} failed validation"
        surveys = compile_to_rubin_fbs(plan)
        assert surveys, f"{path} produced no ToOScriptedSurvey entries"
        for s in surveys:
            assert s["survey_class"] == "ToOScriptedSurvey"
            assert len(s["times"]) == len(s["bands_at_times"]) == len(s["nvis"]) == len(s["exptimes"])
            assert len(s["times"]) >= 1
