# Rubin Observatory Prompt-Polarization GRB (COSI / POLAR-2) ToO Strategy

- **Plan ID:** `rubin-grb-polarized` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `grb` / `polarized_grb` · **Science Case:** `grb_polarized`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/grb/rubin-grb-polarized.json`](../../plans/grb/rubin-grb-polarized.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 4.4 (Table 9) strategy for GRBs with prompt gamma-ray polarization measurements from COSI and POLAR-2 (launching 2027). Targets bursts carrying a real-time high-polarization flag with 90% area > 1 deg^2, 50% area < 50 deg^2, and >90% accessibility within 12 h using 3-pointing cluster observations on Nights 0 (g,r,z,g) and 1 (r,g,z,r).

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GRB (polarized_grb) Alert<br/>Streams: gcn_kafka, gcn_circular<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>High polarization flag<br/>1 < Ω(50%) ≤ 50 deg²<br/>P_obs ≥ 90%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Visible ≤ 12h"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (2 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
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
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_pol_grb_n0["rubin-pol-grb-n0<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>seq=g,r,z,g · 30s · Δt≥30m<br/>SLA≤2h"]
        style step_rubin_pol_grb_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤36h | res≤48h | optical)"]
        step_rubin_pol_grb_n1["rubin-pol-grb-n1<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+2d<br/>seq=r,g,z,r · 30s · Δt≥30m<br/>SLA≤4h"]
        style step_rubin_pol_grb_n1 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_pol_grb_n0 -->|start_after| step_rubin_pol_grb_n1
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 24 h | optical | no | no |
| `characterization` | `all` | 1 | 36 h | 48 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `4.0` · **Hours/trigger:** `0.15` · **Annual budget:** `0.6 h`

1. Change Night 0 to r,z,r and drop g and the second r exposure on Night 1. *(Impact: Reduces SED resolution while preserving r-z color.)*

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 4.4, Table 9 & Table 12
