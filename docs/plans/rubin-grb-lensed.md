# Rubin Observatory Gravitationally Lensed GRB (GLINT) ToO Strategy

- **Plan ID:** `rubin-grb-lensed` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `grb` / `lensed_grb` · **Science Case:** `grb_lensed`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/grb/rubin-grb-lensed.json`](../../plans/grb/rubin-grb-lensed.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 5.2 strategy for candidate strongly lensed (multiply imaged) Fermi-GBM GRBs identified in real time by GLINT (>3-sigma spatial overlap of two GRBs, >70% of convolved 90% probability visible within 24 h, A_V < 1 mag, Omega_90 <= 200 deg^2, and no sub-arcminute X-ray localization). Re-orders standard 30 s WFD r/i visits across 3 log-spaced epochs (+1 h, +2 h, +6 h; within 48 h) and aborts if SVOM or Einstein Probe delivers an arcmin localization.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GRB (lensed_grb) Alert<br/>Streams: gcn_kafka, gcn_circular<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>1 < Ω(90%) ≤ 200 deg²<br/>P_obs ≥ 70%<br/>A_V < 1 mag<br/>Airmass < 2<br/>Visible ≤ 24h<br/>MM Coincidence: grb"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (1 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["arcmin localization received → abort immediately"]
        style esc_1 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_2["counterpart confirmed → abort immediately"]
        style esc_2 fill:#fee2e2,stroke:#dc2626,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤24h | res≤36h | optical)"]
        step_rubin_lensed_grb_ri_3ep["rubin-lensed-grb-ri-3ep<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+2d<br/>filters=r,i · 30s · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_lensed_grb_ri_3ep fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 24 h | 36 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `2.0` · **Hours/trigger:** `2.0` · **Annual budget:** `4.0 h`

1. Restrict valid footprint from A_V < 1.0 to the low-dust extragalactic WFD mask E(B-V) < 0.2 (~8% fewer triggers). *(Impact: Confines observations strictly inside the nominal extragalactic WFD footprint.)*
2. Reduce maximum convolved 90% area from 200 deg^2 to 100 deg^2 (~34% fewer triggers). *(Impact: Halves upper-limit time per trigger while retaining 3-epoch r/i power-law confirmation.)*
3. Reduce imaging epochs from 3 to 2, or restrict to r-band only. *(Impact: Eliminates power-law decline fit or red-afterglow color separation.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 5.2
- Smith et al. (2025), Phil. Trans. R. Soc. A 383; Ryczanowski et al. (2026), MNRAS 548
