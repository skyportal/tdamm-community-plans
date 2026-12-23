# Contributing to Campaign Plan Schema

Community observing plans and facility payload schemas are developed openly through pull requests so science teams, observatory representatives, and broker operators can review trigger cuts, responsiveness constraints, and safety rules before a campaign goes live.

## Adding or Updating an Observing Plan

1. Copy an existing plan in `plans/` (for example `plans/gw-bns-ir1-production.json`) as a starting point.
2. Choose a descriptive lowercase `plan_id` and start with `"status": "draft"` (or `"review"` when ready for cross-facility sign-off).
3. Define explicit `objectives.phase_objectives` for your science case (`min_facilities`, `observe_within_hours`, `results_within_hours`) and include `expected_turnaround_hours` on each step so CI can verify that participating facilities satisfy the plan's responsiveness requirements.
4. Use portable `facility.facility_id` slugs and logical `trigger.broker_filters` names rather than instance-specific integer IDs.
5. Run the validator and test suite locally before opening a PR:

```bash
campaign-plan-validate plans/*.json
pytest -q
```

## Adding a New Facility Payload Schema

1. Add `schema/v1/facilities/<facility_id>.schema.json` using JSON Schema Draft 2020-12 (`"$schema": "https://json-schema.org/draft/2020-12/schema"`) and a matching `$id`.
2. Match the corresponding SkyPortal facility adapter's `form_json_schema`, omitting fields managed dynamically by SkyPortal at dispatch (`start_date`, `end_date`, `queue_name`, and the reserved `default` marker).
3. For wide-field tiling facilities using SkyPortal's `MMAAPI`/`gwemopt` planner, compose `gwemopt-tiling.schema.json` via `allOf` (see `schema/v1/facilities/ztf.schema.json`).
4. Add or update a unit test in `tests/test_schemas.py` covering valid and invalid payloads for the new facility.

## Versioning Policy

- **Core schemas (`schema/v1/`):** Additive, backward-compatible field additions keep `schema/v1/`. Breaking changes introduce `schema/v2/`.
- **Individual observing plans (`plans/*.json`):** Use semantic versioning in each plan's `"version"` field (`MAJOR.MINOR.PATCH`).
