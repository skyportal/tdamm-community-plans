# Rubin Observatory Short Gamma-Ray Burst (Fermi-GBM) ToO Strategy

- **Plan ID:** `rubin-grb-short` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `grb` / `short_grb` · **Science Case:** `grb_afterglow`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/grb/rubin-grb-short.json`](../../plans/grb/rubin-grb-short.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 4.1 (Table 6) Short GRB strategy. Targets poorly localized Fermi-GBM Likely SHORT GRBs (T90 < 2 s, 90% area > 1 deg^2, 50% area < 360 deg^2, >50% accessible within 12 h) outside active IGWN observing runs with Night 0 (r,z,r) and Night 1 (g,r,z) 30 s tiling to discover faint optical afterglows and kilonovae.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GRB (short_grb) Alert<br/>Streams: gcn_kafka<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: exclude_gw_runs<br/>T90 < 2s<br/>1 < Ω(50%) ≤ 360 deg²<br/>P_obs ≥ 50%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Visible ≤ 12h"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (2 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["skymap updated → retile next epoch"]
        style esc_1 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_2["counterpart confirmed → abort immediately"]
        style esc_2 fill:#fee2e2,stroke:#dc2626,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_sgrb_n0["rubin-sgrb-n0<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>seq=r,z,r · 30s · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_sgrb_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤36h | res≤48h | optical)"]
        step_rubin_sgrb_n1["rubin-sgrb-n1<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+2d<br/>seq=g,r,z · 30s · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_sgrb_n1 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_sgrb_n0 -->|start_after| step_rubin_sgrb_n1
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `all` | 1 | 36 h | 48 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `6.0` · **Hours/trigger:** `2.0` · **Annual budget:** `12.0 h`

1. Raise the minimum observable area fraction above 50% to accept fewer, better-placed short GRBs. *(Impact: Reduces annual sample size while keeping per-event recovery probability high.)*
2. Drop g-band on Night 1 (retain r and z). *(Impact: Loses blue SED resolution while preserving red afterglow color.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 4.1, Table 6 & Table 12
