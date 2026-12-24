# Rubin Observatory IR1 Binary Neutron Star Merger ToO Strategy (Gold/Silver/Bronze)

- **Plan ID:** `rubin-gw-bns-ir1` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `bns` · **Science Case:** `bns_kilonova`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/rubin-gw-bns-ir1.json`](../../plans/gw/rubin-gw-bns-ir1.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 2.1 Binary Neutron Star merger strategy for IGWN IR1. Implements Initial-only human-vetted alert filtering, chirp-mass and Omega_obs cuts, Gold/Silver/Bronze tier selection, 3x30 s multi-exposure depth (avoiding long single-exposure CCD artifacts and shallow IR1 templates), 30-minute intra-night asteroid rejection, and Rubin ToO Advisory Board escalation rules.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (bns) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial<br/>Season: during_gw_run<br/>FAR ≤ 1/2.0 yr (1.6e-08 Hz)<br/>P(BNS+NSBH) ≥ 90%<br/>HasNS ≥ 50%<br/>HasRemnant ≥ 10%<br/>M_chirp < 2.3 Msun<br/>Ω_obs(90%) ≤ 1500 deg²<br/>Trim > 1500 deg²<br/>P_obs ≥ 10%<br/>|b_gal| > 10°"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    tier_eval{"Select Localization / Strategy Tier"}
    gate -->|Yes| tier_eval
    tier_gold["Gold BNS Localization (Omega_obs <= 100 deg^2)<br/>• rubin-gold-n0: LSSTCam (filters=u,g,r,i · bright=g,r,i,z · 30s · 3 scans · Δt≥30m)<br/>• rubin-gold-n123: LSSTCam (filters=g,i,z · 3×30s · Δt≥30m)"]
    tier_eval -->|"≤100 deg²"| tier_gold
    style tier_gold fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_silver["Silver BNS Localization (100 < Omega_obs <= 500 deg^2)<br/>• rubin-silver-n0: LSSTCam (filters=g,i · 30s · 2 scans · Δt≥30m)<br/>• rubin-silver-n123: LSSTCam (filters=g,i · 3×30s · Δt≥30m)"]
    tier_eval -->|">100 deg² & ≤500 deg²"| tier_silver
    style tier_silver fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_bronze["Bronze BNS Localization (500 < Omega_obs <= 1500 deg^2)<br/>• rubin-bronze-n0: LSSTCam (filters=g,i · 30s · Δt≥30m)<br/>• rubin-bronze-n123: LSSTCam (filters=g,i · 30s · Δt≥30m)"]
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
        esc_2["classification changed → auto start and escalate"]
        style esc_2 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_3["localization tier changed → switch tier next epoch"]
        style esc_3 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_4["exceptional proximity or area → auto start and escalate"]
        style esc_4 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_5["galactic plane overlap → escalate to advisory board"]
        style esc_5 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_6["very large skymap → switch to wfd reordering"]
        style esc_6 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_7["counterpart confirmed → continue modify or halt by board"]
        style esc_7 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_gold_n0["rubin-gold-n0 [gold]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+12h<br/>filters=u,g,r,i · bright=g,r,i,z · 30s · 3 scans · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_gold_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_silver_n0["rubin-silver-n0 [silver]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+12h<br/>filters=g,i · 30s · 2 scans · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_silver_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_bronze_n0["rubin-bronze-n0 [bronze]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+12h<br/>filters=g,i · 30s · Δt≥30m<br/>SLA≤8h"]
        style step_rubin_bronze_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤72h | res≤96h | optical)"]
        step_rubin_gold_n123["rubin-gold-n123 [gold]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,i,z · 3×30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_gold_n123 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_silver_n123["rubin-silver-n123 [silver]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,i · 3×30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_silver_n123 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_bronze_n123["rubin-bronze-n123 [bronze]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,i · 30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_bronze_n123 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `gold` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `gold` | 1 | 72 h | 96 h | optical | no | no |
| `search` | `silver` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `silver` | 1 | 72 h | 96 h | optical | no | no |
| `search` | `bronze` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `bronze` | 1 | 72 h | 96 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `2` · **Hours/trigger:** `25.6` · **Annual budget:** `51.2 h`

1. Use single-visit 30 s exposures on Nights 1-3 (4-filter griz for Gold, 3-filter giz for Silver) if multi-exposure 3x30 s is not possible in IR1. *(Impact: Still recovers bright kilonovae out to ~400 Mpc with reduced faint-end depth.)*
2. Reduce Gold filters from 4 (ugri/griz) to 3 (ugi in dark time, giz in bright time/later epochs). *(Impact: Preserves kilonova identification with slightly narrower SED leverage.)*
3. Raise minimum cumulative probability threshold from 10% up to at most 20%. *(Impact: Saves time on poorly visible events without skipping high-significance triggers.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 2.1
- 4th TDAMM Workshop White Paper (2026), Compact Binary Mergers Community Observing Plan
