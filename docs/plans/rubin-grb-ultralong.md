# Rubin Observatory Ultra-Long and Multiply Triggered GRB ToO Strategy

- **Plan ID:** `rubin-grb-ultralong` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `grb` / `ultra_long_grb` · **Science Case:** `grb_ultra_long`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/grb/rubin-grb-ultralong.json`](../../plans/grb/rubin-grb-ultralong.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 4.5 (Table 10) strategy for ultra-long GRBs (T90 > 500 s, 99th percentile of Fermi-GBM) or multiply triggered bursts showing 3-sigma spatial overlap over a rolling 24 h window (e.g. GRB 250702B / EP250702a analogs). Executes Night 0 (g,z,g) and Night 1 (g,r,z) 30 s tiling over <=360 deg^2 to pinpoint optical counterparts and distinguish extreme collapsars, SBOs, jetted TDEs, and HeC-BH mergers.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GRB (ultra_long_grb) Alert<br/>Streams: gcn_kafka, gcn_circular<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>T90 > 500s<br/>OR repeated spatial flaring (24h)<br/>1 < Ω(50%) ≤ 360 deg²<br/>P_obs ≥ 50%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Visible ≤ 12h"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (2 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["counterpart confirmed → abort immediately"]
        style esc_1 fill:#fee2e2,stroke:#dc2626,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_ulgrb_n0["rubin-ulgrb-n0<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>seq=g,z,g · 30s · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_ulgrb_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤36h | res≤48h | optical)"]
        step_rubin_ulgrb_n1["rubin-ulgrb-n1<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+2d<br/>seq=g,r,z · 30s · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_ulgrb_n1 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_ulgrb_n0 -->|start_after| step_rubin_ulgrb_n1
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `all` | 1 | 36 h | 48 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `1.0` · **Hours/trigger:** `2.0` · **Annual budget:** `2.0 h`

1. Drop g-band on Night 1 (retain r and z) or raise the minimum observable area threshold. *(Impact: Reduces blue SED coverage on Night 1 while keeping red afterglow tracking.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 4.5, Table 10 & Table 12
