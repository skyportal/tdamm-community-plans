"""Tests for Mermaid decision-tree generation, HTML dashboard output, and docs/plans sync."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tdamm_community_plans.visualize import (
    DOCS_PLANS_DIR,
    PLANS_DIR,
    generate_visualizations,
    render_execution_dag,
    render_html_dashboard,
    render_index_markdown,
    render_master_overview_tree,
    render_plan_markdown,
    render_trigger_decision_tree,
)

ALL_PLAN_PATHS = sorted(PLANS_DIR.rglob("*.json"))


@pytest.mark.parametrize("plan_path", ALL_PLAN_PATHS)
def test_plan_diagrams_render_clean_mermaid(plan_path: Path) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    tree = render_trigger_decision_tree(plan)
    assert tree.startswith("flowchart TD\n")
    assert "No Campaign / No ToO" in tree
    for tier in plan["trigger"].get("tiers") or []:
        assert tier["title"].replace('"', "'") in tree

    dag = render_execution_dag(plan)
    assert dag.startswith("flowchart LR\n")
    for step in plan["steps"]:
        assert step["key"] in dag
        if step.get("start_after"):
            assert "-->|start_after|" in dag
        if step.get("fallback_for"):
            assert "-.->|fallback_for|" in dag
        if step.get("simultaneous_with"):
            assert '<-->|"simultaneous' in dag


def test_rubin_bns_tree_contains_all_tiers_and_escalations() -> None:
    plan = json.loads((PLANS_DIR / "gw" / "rubin-gw-bns-ir1.json").read_text(encoding="utf-8"))
    tree = render_trigger_decision_tree(plan)
    for expected in (
        "Gold BNS Localization",
        "Silver BNS Localization",
        "Bronze BNS Localization",
        "Very Large Skymap",
        "Rubin ToO Advisory Board",
        "event retracted",
        "abort immediately",
    ):
        assert expected in tree


def test_master_tree_and_html_dashboard_include_all_plans(tmp_path: Path) -> None:
    plans = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in ALL_PLAN_PATHS]
    master = render_master_overview_tree([p for _, p in plans])
    assert master.startswith("flowchart TD\n")
    for _, plan in plans:
        assert plan["plan_id"] in master

    html_doc = render_html_dashboard(plans)
    assert "<!DOCTYPE html>" in html_doc
    assert "mermaid" in html_doc
    for _, plan in plans:
        assert plan["plan_id"] in html_doc

    out_dir = tmp_path / "plans"
    html_out = tmp_path / "index.html"
    summary_out = tmp_path / "summary.md"
    written = generate_visualizations(
        ALL_PLAN_PATHS,
        out_dir=out_dir,
        html_out=html_out,
        summary_out=summary_out,
    )
    assert (out_dir / "README.md") in written
    assert html_out.exists()
    assert summary_out.exists()
    assert "<details><summary>" in summary_out.read_text(encoding="utf-8")


def test_committed_docs_plans_are_in_sync() -> None:
    """Guard against plans/<topic>/*.json changing without regenerating docs/plans/*.md."""
    plans = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in ALL_PLAN_PATHS]

    expected_index = render_index_markdown(plans)
    actual_index = (DOCS_PLANS_DIR / "README.md").read_text(encoding="utf-8")
    assert actual_index == expected_index, (
        "docs/plans/README.md is out of date; run: "
        "tdamm-plans-visualize plans --out-dir docs/plans"
    )

    for path, plan in plans:
        rel = path.resolve().relative_to(PLANS_DIR.resolve().parent).as_posix()
        expected = render_plan_markdown(plan, source_relpath=rel)
        actual = (DOCS_PLANS_DIR / f"{plan['plan_id']}.md").read_text(encoding="utf-8")
        assert actual == expected, (
            f"docs/plans/{plan['plan_id']}.md is out of date; run: "
            "tdamm-plans-visualize plans --out-dir docs/plans"
        )
