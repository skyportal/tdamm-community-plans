# TDAMM & Rubin Ultra-Long / Multiply-Triggered GRB Multi-Facility Plan

- **Plan ID:** `tdamm-grb-ulgrb-multifacility` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `grb` / `ultra_long_grb` · **Science Case:** `grb_ultra_long`
- **Data Release:** `immediate_public` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/grb/tdamm-grb-ulgrb-multifacility.json`](../../plans/grb/tdamm-grb-ulgrb-multifacility.json)

Coordinated multi-wavelength observing plan for ultra-long (T90 > 500 s) and multiply-triggered GRBs combining Rubin ToO 2026 Section 4.5 (Table 10) optical localization with 4th TDAMM Workshop White Paper Section 6.1 rapid optical, spectroscopic, X-ray, and logarithmic radio follow-up.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GRB (ultra_long_grb) Alert<br/>Streams: gcn_kafka, gcn_circular<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/update<br/>T90 > 500s<br/>OR repeated spatial flaring (24h)<br/>1 < Ω(50%) ≤ 360 deg²<br/>P_obs ≥ 50%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Visible ≤ 12h"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Hybrid Activate: Auto First Epoch + TDAMM Trigger Advocate Committee & Rubin ToO Advisory Board Oversight (SLA ≤ 12h)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["arcmin localization received → abort immediately"]
        style esc_1 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_2["counterpart confirmed → continue modify or halt by board"]
        style esc_2 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥2 fac | obs≤24h | res≤36h | optical+xray)"]
        step_rubin_ulgrb_n01["rubin-ulgrb-n01<br/>LSSTCam (observation_plan)<br/>T0+30m..T0+24h<br/>seq=g,z,g · 30s · Δt≥30m<br/>SLA≤6h"]
        style step_rubin_ulgrb_n01 fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_lco_afterglow_phot["lco-afterglow-phot<br/>SINISTRO (followup)<br/>T0+60m..T0+24h<br/>bands=gp,rp,ip · 180s<br/>cp:candidate · vis-check · SLA≤4h"]
        style step_lco_afterglow_phot fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_nicer_xray_afterglow["nicer-xray-afterglow<br/>NICER (followup)<br/>T0+2h..T0+24h<br/>10 ks<br/>cp:confirmed · vis-check · approval≤120m · SLA≤12h · manual-send"]
        style step_nicer_xray_afterglow fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥2 fac | obs≤168h | res≤240h | spectroscopy+radio)"]
        step_soar_redshift_spec["soar-redshift-spec<br/>SOAR GHTS (followup)<br/>T0+24h..T0+3d<br/>GHTS_R_400m1_2x2 · 900s<br/>cp:confirmed · vis-check · approval≤120m · SLA≤18h"]
        style step_soar_redshift_spec fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_vla_early_radio["vla-early-radio<br/>VLA (followup)<br/>T0+24h..T0+7d<br/>bands=C,X,Ku · 60 min · pol<br/>cp:confirmed · approval≤240m · SLA≤48h · manual-send"]
        style step_vla_early_radio fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    subgraph phase_late_time["Late Time (X≥1 fac | obs≤720h | res≤960h | radio)"]
        step_vla_latetime_log["vla-latetime-log<br/>VLA (followup)<br/>T0+7d..T0+0.5yr<br/>bands=S,C,X · 60 min · Δlog t=0.3<br/>cp:confirmed · SLA≤120h · manual-send"]
        style step_vla_latetime_log fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_vla_early_radio -->|start_after| step_vla_latetime_log
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 2 | 24 h | 36 h | optical, xray | no | no |
| `characterization` | `all` | 2 | 168 h | 240 h | spectroscopy, radio | no | no |
| `late_time` | `all` | 1 | 720 h | 960 h | radio | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `1` · **Hours/trigger:** `2.0` · **Annual budget:** `2.0 h`

1. Drop g-band on Night 1 (retain r and z for afterglow color). *(Impact: Reduces SED resolution while preserving optical color constraint.)*

## References

- 4th TDAMM Workshop White Paper (2026), Gamma-Ray Bursts Community Observing Plan
- Margutti et al. (2026), Rubin ToO Revised Strategy 2026, Section 4.5, Table 10
