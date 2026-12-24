# Rubin Observatory IR1 Neutron Star-Black Hole Merger ToO Strategy (Gold/Silver/Bronze)

- **Plan ID:** `rubin-gw-nsbh-ir1` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `nsbh` · **Science Case:** `nsbh_kilonova`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/rubin-gw-nsbh-ir1.json`](../../plans/gw/rubin-gw-nsbh-ir1.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 2.1 Neutron Star-Black Hole (NSBH) merger strategy for IGWN IR1. Uses redder filters (griz/giz for Gold, gz for Silver/Bronze) and an additional Night 7 epoch to probe red equatorial tidal dynamical ejecta and separate NSBH kilonovae from slowly evolving impostors out to ~350 Mpc.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (nsbh) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: during_gw_run<br/>FAR ≤ 1/2.0 yr (1.6e-08 Hz)<br/>P(BNS+NSBH) ≥ 90%<br/>HasNS ≥ 50%<br/>HasRemnant ≥ 10%<br/>2.3 ≤ M_chirp ≤ 5.5 Msun<br/>Ω_obs(90%) ≤ 1500 deg²<br/>Trim > 1500 deg²<br/>P_obs ≥ 10%<br/>|b_gal| > 10°"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    tier_eval{"Select Localization / Strategy Tier"}
    gate -->|Yes| tier_eval
    tier_gold["Gold NSBH Localization (Omega_obs <= 100 deg^2)<br/>• rubin-nsbh-gold-n0: LSSTCam (filters=g,r,i,z · 30s · 3 scans · Δt≥30m)<br/>• rubin-nsbh-gold-n1237: LSSTCam (filters=g,i,z · 3×30s · Δt≥30m)"]
    tier_eval -->|"≤100 deg²"| tier_gold
    style tier_gold fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_silver["Silver NSBH Localization (100 < Omega_obs <= 500 deg^2)<br/>• rubin-nsbh-silver-n0: LSSTCam (filters=g,z · 30s · 2 scans · Δt≥30m)<br/>• rubin-nsbh-silver-n1237: LSSTCam (filters=g,z · 3×30s · Δt≥30m)"]
    tier_eval -->|">100 deg² & ≤500 deg²"| tier_silver
    style tier_silver fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_bronze["Bronze NSBH Localization (500 < Omega_obs <= 1500 deg^2)<br/>• rubin-nsbh-bronze-n0: LSSTCam (filters=g,z · 30s · Δt≥30m)<br/>• rubin-nsbh-bronze-n123: LSSTCam (filters=g,z · 30s · Δt≥30m)"]
    tier_eval -->|">500 deg² & ≤1500 deg²"| tier_bronze
    style tier_bronze fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_very_large["Very Large Skymap (Omega_obs > 1500 deg^2)<br/>Escalate to Rubin ToO Advisory Board (SLA ≤ 24h)<br/>Escalate to Rubin ToO Advisory Board for WFD survey prioritization over 3 nights."]
    tier_eval -->|">1500 deg²"| tier_very_large
    style tier_very_large fill:#fef3c7,stroke:#d97706,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["skymap updated → retile next epoch"]
        style esc_1 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_2["localization tier changed → switch tier next epoch"]
        style esc_2 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_3["counterpart confirmed → continue modify or halt by board"]
        style esc_3 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_4["very large skymap → switch to wfd reordering"]
        style esc_4 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_nsbh_gold_n0["rubin-nsbh-gold-n0 [gold]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=g,r,i,z · 30s · 3 scans · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_nsbh_gold_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_nsbh_silver_n0["rubin-nsbh-silver-n0 [silver]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=g,z · 30s · 2 scans · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_nsbh_silver_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_nsbh_bronze_n0["rubin-nsbh-bronze-n0 [bronze]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=g,z · 30s · Δt≥30m<br/>SLA≤8h"]
        style step_rubin_nsbh_bronze_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤192h | res≤216h | optical)"]
        step_rubin_nsbh_gold_n1237["rubin-nsbh-gold-n1237 [gold]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+8d<br/>filters=g,i,z · 3×30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_nsbh_gold_n1237 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_nsbh_silver_n1237["rubin-nsbh-silver-n1237 [silver]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+8d<br/>filters=g,z · 3×30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_nsbh_silver_n1237 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_nsbh_bronze_n123["rubin-nsbh-bronze-n123 [bronze]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,z · 30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_nsbh_bronze_n123 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_nsbh_gold_n0 -->|start_after| step_rubin_nsbh_gold_n1237
    step_rubin_nsbh_silver_n0 -->|start_after| step_rubin_nsbh_silver_n1237
    step_rubin_nsbh_bronze_n0 -->|start_after| step_rubin_nsbh_bronze_n123
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `gold` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `gold` | 1 | 192 h | 216 h | optical | no | no |
| `search` | `silver` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `silver` | 1 | 192 h | 216 h | optical | no | no |
| `search` | `bronze` | 1 | 24 h | 36 h | optical | no | no |
| `characterization` | `bronze` | 1 | 96 h | 120 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `2.0` · **Hours/trigger:** `25.6` · **Annual budget:** `25.6 h`

1. Use single 30 s exposures instead of 3x30 s on Nights 1, 2, 3, and 7 (griz for Gold, giz for Silver). *(Impact: Reduces depth on faint red NSBH ejecta at ~350 Mpc while retaining multi-color discrimination.)*
2. Raise minimum cumulative probability outside |b| > 10 deg from 10% up to 20%. *(Impact: Skips marginal low-accessibility triggers without dropping well-placed IR1 events.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 2.1
- 4th TDAMM Workshop White Paper (2026), Compact Binary Mergers Community Observing Plan
