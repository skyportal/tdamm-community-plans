# Rubin Observatory Unidentified Gravitational-Wave Burst ToO Strategy (Advisory Board)

- **Plan ID:** `rubin-gw-unidentified-burst` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `unidentified_burst` · **Science Case:** `gw_unidentified_burst`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/rubin-gw-unidentified-burst.json`](../../plans/gw/rubin-gw-unidentified-burst.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 8 high-risk/high-reward unidentified GW burst strategy. Removed from automated triggering in 2026; requires explicit vetting by the Rubin ToO Advisory Board for very high-significance multi-detector burst signals (Local Group SNe, NS bursts, high-mass merger+ringdown, or unknown sources), executing Gold or Silver tiling upon approval.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (unidentified_burst) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: during_gw_run<br/>FAR ≤ 1/9.9 yr (3.2e-09 Hz)<br/>Ω_obs(90%) ≤ 500 deg²<br/>P_obs ≥ 10%"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    tier_eval{"Select Localization / Strategy Tier"}
    gate -->|Yes| tier_eval
    tier_gold["Gold Burst Localization (Omega_obs <= 100 deg^2)<br/>Escalate to Rubin ToO Advisory Board (SLA ≤ 24h)<br/>Advisory Board vetted: Gold ugri/griz Night 0 + giz Nights 1-3."]
    tier_eval -->|"≤100 deg²"| tier_gold
    style tier_gold fill:#fef3c7,stroke:#d97706,color:#1f2937
    tier_silver["Silver Burst Localization (100 < Omega_obs <= 500 deg^2)<br/>Escalate to Rubin ToO Advisory Board (SLA ≤ 24h)<br/>Advisory Board vetted: Silver gi Nights 0-3."]
    tier_eval -->|">100 deg² & ≤500 deg²"| tier_silver
    style tier_silver fill:#fef3c7,stroke:#d97706,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤24h | res≤36h | optical)"]
        step_rubin_burst_gold_n0["rubin-burst-gold-n0 [gold]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=u,g,r,i · bright=g,r,i,z · 30s · 3 scans · Δt≥30m<br/>approval≤360m · SLA≤6h · manual-send"]
        style step_rubin_burst_gold_n0 fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_rubin_burst_silver_n0["rubin-burst-silver-n0 [silver]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=g,i · 30s · 2 scans · Δt≥30m<br/>approval≤360m · SLA≤6h · manual-send"]
        style step_rubin_burst_silver_n0 fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤96h | res≤120h | optical)"]
        step_rubin_burst_gold_n123["rubin-burst-gold-n123 [gold]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,i,z · 3×30s · Δt≥30m<br/>approval · SLA≤12h · manual-send"]
        style step_rubin_burst_gold_n123 fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_rubin_burst_silver_n123["rubin-burst-silver-n123 [silver]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,i · 3×30s · Δt≥30m<br/>approval · SLA≤12h · manual-send"]
        style step_rubin_burst_silver_n123 fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    step_rubin_burst_gold_n0 -->|start_after| step_rubin_burst_gold_n123
    step_rubin_burst_silver_n0 -->|start_after| step_rubin_burst_silver_n123
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `gold` | 1 | 24 h | 36 h | optical | no | no |
| `characterization` | `gold` | 1 | 96 h | 120 h | optical | no | no |
| `search` | `silver` | 1 | 24 h | 36 h | optical | no | no |
| `characterization` | `silver` | 1 | 96 h | 120 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `0.1` · **Hours/trigger:** `6.8` · **Annual budget:** `0.7 h`

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 8
- rubin_scheduler.scheduler.example.too_surveys (GW_case_A)
