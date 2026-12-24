# Rubin Observatory Merger-Driven Long GRB ToO Strategy

- **Plan ID:** `rubin-grb-merger-long` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `grb` / `merger_long_grb` · **Science Case:** `grb_merger_long`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/grb/rubin-grb-merger-long.json`](../../plans/grb/rubin-grb-merger-long.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 4.2 (Table 7) Merger-Driven Long GRB strategy. Triggered by the real-time Rubin TVS ML ensemble (Dimple+24, Negro+25, Zhu+25; joint probability product P_i > 0.5) on Fermi-GBM Likely LONG GRBs (T90 > 2 s, 90% area > 1 deg^2, 50% area < 360 deg^2, >50% accessible within 12 h) outside active IGWN runs, executing Nights 0, 1, 7, and 14 to discover kilonovae and test for accompanying supernovae.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GRB (merger_long_grb) Alert<br/>Streams: gcn_kafka, gcn_circular<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: exclude_gw_runs<br/>T90 > 2s<br/>ML merger Π P_i > 0.5<br/>1 < Ω(50%) ≤ 360 deg²<br/>P_obs ≥ 50%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Visible ≤ 12h"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (3 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["skymap updated → retile next epoch"]
        style esc_1 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_merger_lgrb_n0["rubin-merger-lgrb-n0<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>seq=r,g,r · 30s · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_merger_lgrb_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤36h | res≤48h | optical)"]
        step_rubin_merger_lgrb_n1["rubin-merger-lgrb-n1<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+2d<br/>seq=g,r,z · 30s · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_merger_lgrb_n1 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_late_time["Late Time (X≥1 fac | obs≤360h | res≤384h | optical)"]
        step_rubin_merger_lgrb_n7_14["rubin-merger-lgrb-n7-14<br/>LSSTCam (observation_plan)<br/>T0+7d..T0+15d<br/>filters=r · 30s<br/>SLA≤12h"]
        style step_rubin_merger_lgrb_n7_14 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_merger_lgrb_n0 -->|start_after| step_rubin_merger_lgrb_n1
    step_rubin_merger_lgrb_n1 -->|start_after| step_rubin_merger_lgrb_n7_14
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `all` | 1 | 36 h | 48 h | optical | no | no |
| `late_time` | `all` | 1 | 360 h | 384 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `2.0` · **Hours/trigger:** `2.6` · **Annual budget:** `5.4 h`

1. Drop Nights 7 and 14 if the localization already falls in the routine LSST WFD footprint. *(Impact: Relies on WFD visits for late-time GRB-SN limits.)*
2. Drop g-band on Night 1 (retain r and z) or raise the minimum observable area threshold. *(Impact: Reduces blue SED coverage on Night 1 or annual trigger count.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 4.2, Table 7 & Table 12
