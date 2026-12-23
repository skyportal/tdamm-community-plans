# TDAMM Community Plans (`tdamm-community-plans`)

Open, versioned JSON Schemas (Draft 2020-12), semantic validation rules, and a SkyPortal ingestion compiler for **coordinated multi-facility time-domain and multi-messenger observing plans**.

Designed to represent community observing plans across the **4th TDAMM Workshop White Paper** (GRBs, TDEs, XRBs, Novae, Supernovae, Magnetars, Compact Binary Mergers, and Neutrinos) and the **Rubin Observatory ToO 2026 Revised Strategy** (GW BNS/NSBH/BBH/SSM/Lensed, High-Energy Neutrinos, GRBs, Solar System PHAs, and Galactic Supernovae), and compile GW plans directly into [SkyPortal](https://github.com/skyportal/skyportal) (`POST /api/campaign_plans/{group_id}`).

## Repository Layout

```text
schema/v1/
  core/
    plan.schema.json          # Top-level observing plan specification
    trigger.schema.json       # Multi-messenger trigger criteria, tiers, & broker filters
    objectives.schema.json    # Per-plan facility quorum (X), wavelengths, & result SLA (Y)
    governance.schema.json    # Trigger Advocate / Advisory Board rules, budgets, downscoping
    step.schema.json          # Portable facility steps, cadences, simultaneity & gates
    attribution.schema.json   # Open-science release, proprietary period, DOIs & credit roles
  facilities/
    rubin.schema.json           # Vera C. Rubin Observatory LSSTCam ToO (RUBINMMAAPI)
    ztf.schema.json             # ZTF wide-field observation plans (ZTFMMAAPI)
    winter.schema.json          # WINTER NIR tiling & point-target follow-up (WINTERAPI)
    lco-sinistro.schema.json    # LCO 1m Sinistro imaging (SINISTROAPI)
    sedm.schema.json            # Palomar 60-inch SEDM IFU/photometry (SEDMAPI)
    nicer.schema.json           # NASA NICER X-ray ToO (NICERAPI)
    soar-ghts.schema.json       # SOAR Goodman spectrograph/imager (SOARGHTSAPI)
    vla.schema.json             # VLA / broadband radio follow-up & sub-arraying
plans/
  gw-bns-ir1-rehearsal.json         # IGWN IR1 dry-run rehearsal drill
  gw-bns-ir1-production.json        # IGWN IR1 multi-facility BNS kilonova campaign
  gw-bbh-agn.json                   # Longer-baseline BBH / AGN-disk flare campaign
  rubin-gw-bns-ir1.json             # Rubin ToO 2026 IR1 BNS Gold/Silver/Bronze strategy
  rubin-neutrino-ehe.json           # Rubin ToO 2026 EHE (>1 PeV) neutrino deep campaign
  tdamm-grb-ulgrb-multifacility.json # TDAMM + Rubin ultra-long GRB multiwavelength plan
  tdamm-tde-nearby.json             # TDAMM nearby (<65 Mpc) TDE pre-peak to multi-year plan
  tdamm-xrb-outburst-simultaneous.json # TDAMM bright LMXRB strictly simultaneous campaign
tdamm_community_plans/
  validate.py                 # Offline JSON Schema + semantic validator CLI
  visualize.py                # Mermaid decision-tree & interactive HTML generator CLI
  skyportal.py                # Compiler from portable plan -> SkyPortal CampaignPlanInput
docs/
  plans/README.md             # Auto-generated GitHub-native Mermaid decision trees
tests/
  test_schemas.py             # Schema, plan, semantic-rule, and compiler tests
  test_visualize.py           # Decision-tree rendering and docs-sync tests
```

## Decision Tree Visualizations

Browse rendered Mermaid decision trees directly on GitHub in [docs/plans/README.md](docs/plans/README.md), or regenerate the Markdown docs and standalone interactive HTML viewer locally:

```bash
tdamm-plans-visualize plans/*.json --out-dir docs/plans --html docs/index.html
```

On every pull request, GitHub Actions validates changed plans, posts a live Mermaid decision-tree preview as a PR comment (and Job Summary), and publishes the interactive HTML viewer to GitHub Pages on pushes to `main`.

## Key Capabilities

- **Multi-messenger & time-domain triggers (`trigger.schema.json`):** Covers `gw`, `neutrino`, `grb`, `tde`, `xrb`, `nova`, `supernova`, `magnetar`, `solar_system` (JPL Scout PHA criteria), and `galactic_sn`, including notice maturity (`initial`-only), FAR, chirp-mass bins, $\Omega_{\text{obs}}$ trimming, localization tiers (`gold`/`silver`/`bronze`), mutually exclusive priority branches, and spatial/temporal coincidences (RAVEN, GLINT, Neutrino+GW/GRB).
- **Per-science-case responsiveness & multiwavelength objectives (`objectives.schema.json`):** Expresses `min_facilities` (*X*), `required_wavelengths`, `require_strict_simultaneity`, `observe_within_hours` (*T*<sub>obs</sub>), and `results_within_hours` (*Y*) per phase (and optional tier). The validator enforces that participating facilities meet *X*, cover all required wavelengths, overlap in time when strict simultaneity is required, and satisfy *Y* given each step's `expected_turnaround_hours`.
- **Governance, escalation, and downscoping (`governance.schema.json`):** Encodes Trigger Advocate Committee / ToO Advisory Board review SLAs (e.g., $\le 24$ h), dynamic decision trees (retractions, skymap updates, arcmin localization aborts, classification changes, bright-source saturation, WFD re-ordering), annual time budgets, and prioritized downscoping fallbacks.
- **Portable across SkyPortal instances (`skyportal.py`):** Compiles portable community plans (including per-tier selections like `tier_id="gold"`) into `POST /api/campaign_plans/{group_id}` payloads by mapping `facility_id` → `allocation_id` and logical `broker_filters` → `broker_filter_ids`.
- **Open-science credit (`attribution.schema.json`):** Encodes zero-proprietary-period defaults (`proprietary_period_hours: 0`, or `80` for Rubin pixels with immediate alerts), archive/DOI targets, and lifecycle credit roles.

## Quickstart

```bash
pip install tdamm-community-plans
# or from a local checkout:
pip install -e ".[dev]"

# Validate all community observing plans
tdamm-plans-validate plans/*.json

# Regenerate Mermaid decision trees
tdamm-plans-visualize plans/*.json --out-dir docs/plans

# Run the full test suite
pytest -q
```

## Ingesting a Community Plan into SkyPortal

```python
import json
from pathlib import Path
from tdamm_community_plans import compile_to_skyportal

plan = json.loads(Path("plans/rubin-gw-bns-ir1.json").read_text())

skyportal_body = compile_to_skyportal(
    plan,
    group_id=42,
    tier_id="gold",
    allocation_map={"rubin": 201},
    broker_filter_map={"boom:rubin-gw-kilonova": 9},
)

# POST skyportal_body to /api/campaign_plans/42
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to propose new community observing plans, update trigger/responsiveness criteria, or contribute a new facility payload schema.
