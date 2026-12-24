# Rubin Observatory Very High Energy (VHE, >100 GeV) GRB ToO Strategy (GBM & LAT)

- **Plan ID:** `rubin-grb-vhe` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `grb` / `vhe_grb` · **Science Case:** `grb_vhe`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/grb/rubin-grb-vhe.json`](../../plans/grb/rubin-grb-vhe.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 4.3 (Table 8) VHE GRB strategy. Covers both Fermi-GBM bursts with Amati-inferred E_{p,z} > 1 MeV (98th percentile, <=40 fields) and Fermi-LAT detections (<=2 fields) at pseudo-redshift z < 1 under dark/grey moon (<50% illumination) to secure sub-arcsecond optical counterparts and redshifts for IACT/CTAO TeV follow-up and EBL correction.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GRB (vhe_grb) Alert<br/>Streams: gcn_kafka, gcn_circular<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: dark_time_preferred<br/>E_p,z > 1 MeV<br/>1 < Ω(50%) ≤ 360 deg²<br/>P_obs ≥ 50%<br/>z < 1<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Moon < 50%<br/>Visible ≤ 12h"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    tier_eval{"Select Localization / Strategy Tier"}
    gate -->|Yes| tier_eval
    tier_lat["Fermi-LAT VHE GRB Detection (1-2 Rubin pointings)<br/>• rubin-vhe-lat-n0: LSSTCam (seq=r,g,z,r · 30s · Δt≥30m)<br/>• rubin-vhe-lat-n1: LSSTCam (seq=g,r,i,z · 30s · Δt≥30m)"]
    tier_eval -->|"≤15 deg²"| tier_lat
    style tier_lat fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_gbm["Fermi-GBM High-Ep,z VHE GRB (<=360 deg^2, <=40 fields)<br/>• rubin-vhe-gbm-n0: LSSTCam (seq=r,g,z,r · 30s · Δt≥30m)<br/>• rubin-vhe-gbm-n1: LSSTCam (seq=g,r,i,z · 30s · Δt≥30m)"]
    tier_eval -->|">15 deg² & ≤360 deg²"| tier_gbm
    style tier_gbm fill:#dcfce7,stroke:#16a34a,color:#1f2937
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
        step_rubin_vhe_lat_n0["rubin-vhe-lat-n0 [lat]<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>seq=r,g,z,r · 30s · Δt≥30m<br/>SLA≤2h"]
        style step_rubin_vhe_lat_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_vhe_gbm_n0["rubin-vhe-gbm-n0 [gbm]<br/>LSSTCam (observation_plan)<br/>T0..T0+24h<br/>seq=r,g,z,r · 30s · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_vhe_gbm_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤48h | res≤60h | optical)"]
        step_rubin_vhe_lat_n1["rubin-vhe-lat-n1 [lat]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+2d<br/>seq=g,r,i,z · 30s · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_vhe_lat_n1 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_vhe_gbm_n1["rubin-vhe-gbm-n1 [gbm]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+2d<br/>seq=g,r,i,z · 30s · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_vhe_gbm_n1 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_vhe_lat_n0 -->|start_after| step_rubin_vhe_lat_n1
    step_rubin_vhe_gbm_n0 -->|start_after| step_rubin_vhe_gbm_n1
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `lat` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `lat` | 1 | 48 h | 60 h | optical | no | no |
| `search` | `gbm` | 1 | 24 h | 36 h | optical | no | no |
| `characterization` | `gbm` | 1 | 48 h | 60 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `3.0` · **Hours/trigger:** `1.0` · **Annual budget:** `3.0 h`

1. Drop Night 1 for LAT triggers if the field is already scheduled in WFD that night. *(Impact: Minimal impact when WFD provides the 48 h epoch.)*
2. Reduce Night 1 to r and z bands (dropping g and i) or tighten the observable area threshold. *(Impact: Reduces broadband SED break-frequency leverage.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 4.3, Table 8 & Table 12
