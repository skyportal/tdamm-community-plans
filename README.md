# Campaign Plan Schema

Open, versioned JSON Schemas (Draft 2020-12), semantic validation rules, and a SkyPortal ingestion compiler for **coordinated multi-facility time-domain observing plans**.

This repository lets science working groups, observatory teams, and alert brokers propose, review, version, and validate machine-readable observing plans via pull requests before ingesting them into [SkyPortal](https://github.com/skyportal/skyportal) (`POST /api/campaign_plans/{group_id}`).

## Repository Layout

```text
schema/v1/
  core/
    plan.schema.json          # Top-level observing plan specification
    trigger.schema.json       # Alert trigger criteria & portable broker filters
    objectives.schema.json    # Per-plan facility quorum (X) & result SLA (Y) constraints
    step.schema.json          # Portable facility step, dependencies, approval & quality gates
    attribution.schema.json   # Public campaign page, archive, DOI & credit policy
  facilities/
    gwemopt-tiling.schema.json  # Shared wide-field tiling payload base (MMAAPI)
    ztf.schema.json             # ZTF wide-field observation plans (ZTFMMAAPI)
    winter.schema.json          # WINTER NIR tiling & point-target follow-up (WINTERAPI)
    lco-sinistro.schema.json    # LCO 1m Sinistro imaging (SINISTROAPI)
    sedm.schema.json            # Palomar 60-inch SEDM IFU/photometry (SEDMAPI)
    nicer.schema.json           # NASA NICER X-ray ToO (NICERAPI)
    soar-ghts.schema.json       # SOAR Goodman spectrograph/imager (SOARGHTSAPI)
plans/
  gw-bns-ir1-rehearsal.json   # IGWN IR1 dry-run rehearsal drill
  gw-bns-ir1-production.json  # IGWN IR1 multi-facility BNS kilonova campaign
  gw-bbh-agn.json             # Longer-baseline BBH / AGN-disk flare campaign
campaign_plan_schema/
  validate.py                 # Offline JSON Schema + semantic validator CLI
  skyportal.py                # Compiler from portable plan -> SkyPortal CampaignPlanInput
tests/
  test_schemas.py             # Schema, plan, semantic-rule, and compiler tests
```

## Key Design Principles

- **Portable across instances:** Community plans identify participating telescopes by canonical `facility.facility_id`, `instrument`, and optional NASA ACROSS ID rather than instance-local integer database IDs. At ingestion time, `compile_to_skyportal()` binds each facility to a local SkyPortal `allocation_id` and each logical broker filter to a local `broker_filter_id`.
- **Per-science-case responsiveness constraints:** Each plan declares `objectives.phase_objectives` specifying:
  - `min_facilities` (*X*): minimum distinct participating facilities required in that phase,
  - `observe_within_hours` (*T*<sub>obs</sub>): window from trigger by which observations must be acquired,
  - `results_within_hours` (*Y*): deadline by which reduced/quick-look results are needed,
  - `cancel_excess_on_quorum`: whether excess queued steps can be canceled once quorum is met.
  The semantic validator verifies that every phase has enough participating facilities starting before `observe_within_hours` and that each facility's `expected_turnaround_hours` fits within `results_within_hours`.
- **Safe rehearsal vs. production separation:** Production plans forbid `dry_run: true`; rehearsal plans forbid `attribution.auto_publish: true`.

## Quickstart

```bash
pip install -e ".[dev]"

# Validate all community observing plans (JSON Schema + facility payloads + semantic checks)
campaign-plan-validate plans/*.json

# Run the full test suite
pytest -q
```

## Ingesting a Community Plan into SkyPortal

```python
import json
from pathlib import Path
from campaign_plan_schema import compile_to_skyportal

plan = json.loads(Path("plans/gw-bns-ir1-production.json").read_text())

skyportal_body = compile_to_skyportal(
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
    broker_filter_map={
        "boom:gw-kilonova-fast": 7,
    },
)

# POST skyportal_body to /api/campaign_plans/42
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to propose new community observing plans, update trigger/responsiveness criteria, or contribute a new facility payload schema.
