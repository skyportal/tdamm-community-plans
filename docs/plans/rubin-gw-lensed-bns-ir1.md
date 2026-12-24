# Rubin Observatory IR1 Gravitationally Lensed BNS Merger ToO Strategy

- **Plan ID:** `rubin-gw-lensed-bns-ir1` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `lensed_bns` · **Science Case:** `lensed_bns`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/rubin-gw-lensed-bns-ir1.json`](../../plans/gw/rubin-gw-lensed-bns-ir1.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 5.1 Gravitationally Lensed BNS merger strategy for IGWN IR1. Selects human-vetted Initial LVK alerts in the mass gap (p(HasMassGap) >= 0.9 or 2.3 <= M_chirp <= 5.5 M_sun with p(NSBH) < 0.1) and Omega_90 <= 1800 deg^2, executing an 'as deep as possible in 5 hr per epoch for 3 epochs' g/r strategy using multiples of 30 s exposures to detect rapidly fading z~1-2 lensed kilonovae for JWST confirmation.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (lensed_bns) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: during_gw_run<br/>FAR ≤ 1/2.0 yr (1.6e-08 Hz)<br/>HasMassGap ≥ 90%<br/>P(NSBH) ≤ 10%<br/>2.3 ≤ M_chirp ≤ 5.5 Msun<br/>Ω(90%) ≤ 1800 deg²"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    tier_eval{"Select Localization / Strategy Tier"}
    gate -->|Yes| tier_eval
    tier_compact["Compact Lensed BNS Localization (Omega_90 <= 15 deg^2)<br/>• rubin-lbns-cmp-e1-g: LSSTCam (filters=g · 30s)<br/>• rubin-lbns-cmp-e1-r: LSSTCam (filters=r · 30s)<br/>• rubin-lbns-cmp-e23-g: LSSTCam (filters=g · 30s)<br/>• rubin-lbns-cmp-e23-r: LSSTCam (filters=r · 30s)"]
    tier_eval -->|"≤15 deg²"| tier_compact
    style tier_compact fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_wide["Wide Lensed BNS Localization (15 < Omega_90 <= 1800 deg^2)<br/>• rubin-lbns-wide-e1: LSSTCam (filters=g,r · 30s)<br/>• rubin-lbns-wide-e23: LSSTCam (filters=g,r · 30s)"]
    tier_eval -->|">15 deg² & ≤1800 deg²"| tier_wide
    style tier_wide fill:#dcfce7,stroke:#16a34a,color:#1f2937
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
    subgraph phase_search["Search (X≥1 fac | obs≤24h | res≤48h | optical)"]
        step_rubin_lbns_cmp_e1_g["rubin-lbns-cmp-e1-g [compact]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=g · 30s<br/>SLA≤12h"]
        style step_rubin_lbns_cmp_e1_g fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_lbns_cmp_e1_r["rubin-lbns-cmp-e1-r [compact]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=r · 30s<br/>SLA≤12h"]
        style step_rubin_lbns_cmp_e1_r fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_lbns_wide_e1["rubin-lbns-wide-e1 [wide]<br/>LSSTCam (observation_plan)<br/>T0+60m..T0+24h<br/>filters=g,r · 30s<br/>SLA≤12h"]
        style step_rubin_lbns_wide_e1 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤144h | res≤192h | optical)"]
        step_rubin_lbns_cmp_e23_g["rubin-lbns-cmp-e23-g [compact]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+7d<br/>filters=g · 30s<br/>SLA≤24h"]
        style step_rubin_lbns_cmp_e23_g fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_lbns_cmp_e23_r["rubin-lbns-cmp-e23-r [compact]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+7d<br/>filters=r · 30s<br/>SLA≤24h"]
        style step_rubin_lbns_cmp_e23_r fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_lbns_wide_e23["rubin-lbns-wide-e23 [wide]<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+7d<br/>filters=g,r · 30s<br/>SLA≤24h"]
        style step_rubin_lbns_wide_e23 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_lbns_cmp_e1_g -->|start_after| step_rubin_lbns_cmp_e23_g
    step_rubin_lbns_cmp_e1_r -->|start_after| step_rubin_lbns_cmp_e23_r
    step_rubin_lbns_wide_e1 -->|start_after| step_rubin_lbns_wide_e23
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `compact` | 1 | 24 h | 48 h | optical | no | no |
| `characterization` | `compact` | 1 | 144 h | 192 h | optical | no | no |
| `search` | `wide` | 1 | 24 h | 48 h | optical | no | no |
| `characterization` | `wide` | 1 | 144 h | 192 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `0.02` · **Hours/trigger:** `15.0` · **Annual budget:** `0.3 h`

1. Tighten the maximum Omega_90 sky-localization threshold below 1800 deg^2. *(Impact: Reduces trigger probability in IR1 while maintaining full depth and 3-epoch fading discrimination on accepted events.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 5.1
- Smith et al. (2023), MNRAS 520, 702; Smith et al. (2025), Phil. Trans. R. Soc. A 383
- rubin_scheduler.scheduler.example.too_surveys (lensed_BNS_case_A / lensed_BNS_case_B)
