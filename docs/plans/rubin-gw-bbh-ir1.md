# Rubin Observatory IR1 Binary Black Hole Merger ToO Strategy

- **Plan ID:** `rubin-gw-bbh-ir1` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `bbh` · **Science Case:** `bbh_agn_flare`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/rubin-gw-bbh-ir1.json`](../../plans/gw/rubin-gw-bbh-ir1.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 2.2 Binary Black Hole (BBH) merger strategy for IGWN IR1. Selects high-mass (M_chirp >= 22 M_sun), well-localized (full 90% area < 100 deg^2, >70% accessible) BBH mergers and executes 5 log-spaced epochs (Days 0, 3, 8, 10, 40) in gri (dark) or riz (bright) with 30 s exposures to discover AGN-disk flares and other EM counterparts.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (bbh) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: during_gw_run<br/>FAR ≤ 1/2.0 yr (1.6e-08 Hz)<br/>HasNS ≤ 10%<br/>M_chirp ≥ 22 Msun<br/>Ω(90%) ≤ 100 deg²<br/>P_obs ≥ 70%"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (2 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["classification changed → auto start and escalate"]
        style esc_1 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_2["skymap updated → retile next epoch"]
        style esc_2 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤24h | res≤48h | optical)"]
        step_rubin_bbh_day0["rubin-bbh-day0<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=r,z,i · bright=r,i,z · 30s<br/>SLA≤12h"]
        style step_rubin_bbh_day0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_monitoring["Monitoring (X≥1 fac | obs≤984h | res≤1008h | optical)"]
        step_rubin_bbh_log_epochs["rubin-bbh-log-epochs<br/>LSSTCam (observation_plan)<br/>T0+3d..T0+42d<br/>filters=r,z,i · bright=r,i,z · 30s<br/>SLA≤24h"]
        style step_rubin_bbh_log_epochs fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_bbh_day0 -->|start_after| step_rubin_bbh_log_epochs
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 24 h | 48 h | optical | no | no |
| `monitoring` | `all` | 1 | 984 h | 1008 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `2.0` · **Hours/trigger:** `2.15` · **Annual budget:** `4.3 h`

1. Use two filters per epoch (gr in dark time, ri in bright time) instead of three (gri/riz). *(Impact: Reduces color leverage for separating AGN flares from nuclear SNe and TDEs.)*
2. Raise the chirp mass threshold from M_chirp >= 22 M_sun to M_chirp >= 44 M_sun. *(Impact: Focuses on the highest-mass hierarchical BBH mergers most likely to reside in AGN disks.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 2.2
- rubin_scheduler.scheduler.example.too_surveys (BBH_case_A/B/C)
