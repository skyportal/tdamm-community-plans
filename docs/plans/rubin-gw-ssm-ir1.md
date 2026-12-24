# Rubin Observatory IR1 Sub-Solar Mass Merger ToO Strategy (Gold/Silver)

- **Plan ID:** `rubin-gw-ssm-ir1` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `ssm` · **Science Case:** `ssm_merger`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/rubin-gw-ssm-ir1.json`](../../plans/gw/rubin-gw-ssm-ir1.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 2.3 Sub-Solar Mass (SSM) merger strategy for IGWN IR1. Triggers automatically on dedicated SSM search pipeline alerts with FAR < 1/3 yr, HasSSM >= 50%, Omega_obs <= 500 deg^2 (Gold < 100 deg^2, Silver < 500 deg^2), and >10% cumulative probability outside |b| > 10 deg; Bronze SSM events (>500 deg^2) are escalated to the Rubin ToO Advisory Board.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (ssm) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: during_gw_run<br/>FAR ≤ 1/2.9 yr (1.1e-08 Hz)<br/>HasSSM ≥ 50%<br/>Ω_obs(90%) ≤ 500 deg²<br/>Trim > 500 deg²<br/>P_obs ≥ 10%<br/>|b_gal| > 10°"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    tier_eval{"Select Localization / Strategy Tier"}
    gate -->|Yes| tier_eval
    tier_gold["Gold SSM Localization (Omega_obs <= 100 deg^2)<br/>• rubin-ssm-gold-n0: LSSTCam (filters=u,g,r,i · bright=g,r,i,z · 30s · 3 scans · Δt≥30m)<br/>• rubin-ssm-gold-n123: LSSTCam (filters=g,i,z · 3×30s · Δt≥30m)"]
    tier_eval -->|"≤100 deg²"| tier_gold
    style tier_gold fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_silver["Silver SSM Localization (100 < Omega_obs <= 500 deg^2)<br/>• rubin-ssm-silver-n0: LSSTCam (filters=g,i · 30s · 2 scans · Δt≥30m)<br/>• rubin-ssm-silver-n123: LSSTCam (filters=g,i · 3×30s · Δt≥30m)"]
    tier_eval -->|">100 deg² & ≤500 deg²"| tier_silver
    style tier_silver fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_bronze["Bronze SSM Localization (500 < Omega_obs <= 1500 deg^2)<br/>Escalate to Rubin ToO Advisory Board (SLA ≤ 24h)<br/>No automated triggering on Bronze SSM events; escalate to Rubin ToO Advisory Board."]
    tier_eval -->|">500 deg² & ≤1500 deg²"| tier_bronze
    style tier_bronze fill:#fef3c7,stroke:#d97706,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["custom → escalate to advisory board"]
        style esc_1 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_2["very large skymap → escalate to advisory board"]
        style esc_2 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_ssm_gold_n0["rubin-ssm-gold-n0 [gold]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=u,g,r,i · bright=g,r,i,z · 30s · 3 scans · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_ssm_gold_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_ssm_silver_n0["rubin-ssm-silver-n0 [silver]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=g,i · 30s · 2 scans · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_ssm_silver_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤96h | res≤120h | optical)"]
        step_rubin_ssm_gold_n123["rubin-ssm-gold-n123 [gold]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,i,z · 3×30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_ssm_gold_n123 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_ssm_silver_n123["rubin-ssm-silver-n123 [silver]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+4d<br/>filters=g,i · 3×30s · Δt≥30m<br/>SLA≤12h"]
        style step_rubin_ssm_silver_n123 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_ssm_gold_n0 -->|start_after| step_rubin_ssm_gold_n123
    step_rubin_ssm_silver_n0 -->|start_after| step_rubin_ssm_silver_n123
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `gold` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `gold` | 1 | 96 h | 120 h | optical | no | no |
| `search` | `silver` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `silver` | 1 | 96 h | 120 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `1.0` · **Hours/trigger:** `17.5` · **Annual budget:** `17.5 h`

1. Use single 30 s exposures and fewer filters on Nights 1-3. *(Impact: Reduces sensitivity to faint, fast PBH-NS kilonova models.)*
2. Apply a stricter FAR threshold below 1 per 3 years. *(Impact: Selects only the highest-significance SSM candidates.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 2.3
- Anand et al. (2025), GCN 43257 (S251112cm Rubin follow-up)
