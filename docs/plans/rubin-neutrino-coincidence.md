# Rubin Observatory Coincident Neutrino + GW/GRB Deep ToO Campaign

- **Plan ID:** `rubin-neutrino-coincidence` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `neutrino` / `neutrino_mm_coincidence` · **Science Case:** `neutrino_coincidence`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/neutrino/rubin-neutrino-coincidence.json`](../../plans/neutrino/rubin-neutrino-coincidence.json)

Implements Rubin ToO 2026 Section 3.3 (Figure 3 / Table 5) for high-energy IceCube/KM3NeT neutrino alerts with P_astro > 30% that are spatially (intersecting 90% contours) and temporally (|delta T| < 10 min) coincident with a high-confidence LVK BNS/NSBH skymap or poorly localized GRB. Augments rather than replaces wide-area GW/GRB tiling.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["NEUTRINO (neutrino_mm_coincidence) Alert<br/>Streams: gcn_kafka<br/>[PRODUCTION]"])
    prio{"Priority #2: Not claimed by<br/>rubin-neutrino-ehe, rubin-neutrino-standard?"}
    alert --> prio
    prio_no["Skip (Handled by higher-priority plan)"]
    prio -->|No| prio_no
    gate{"Pass Trigger Criteria?<br/>Streams: ICECUBE_Astrotrack_GOLD/ICECUBE_Astrotrack_BRONZE/KM3NET_HE_TRACK<br/>Notice: initial/retraction_excluded<br/>No DQ issues<br/>p_astro ≥ 30%<br/>90% in 1 pointing<br/>P_obs ≥ 90%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Obs ≥ 60m<br/>MM Coincidence: gw/grb (|ΔT|<600s)"}
    prio -->|Yes| gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (2 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["arcmin localization received → abort immediately"]
        style esc_1 fill:#fee2e2,stroke:#dc2626,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤24h | optical)"]
        step_rubin_nu_coinc_n0["rubin-nu-coinc-n0<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>seq=r,g,r,z · 4×30s · Δt≥15m<br/>SLA≤4h"]
        style step_rubin_nu_coinc_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_early_followup["Early Followup (X≥1 fac | obs≤48h | res≤72h | optical)"]
        step_rubin_nu_coinc_n1["rubin-nu-coinc-n1<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+2d<br/>seq=r,g,z · 4×30s<br/>SLA≤12h"]
        style step_rubin_nu_coinc_n1 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_nu_coinc_n0 -->|start_after| step_rubin_nu_coinc_n1
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 24 h | optical | no | no |
| `early_followup` | `all` | 1 | 48 h | 72 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `0.2` · **Hours/trigger:** `0.2` · **Annual budget:** `0.03 h`

1. Skip dedicated coincidence pointing and rely solely on wide-area GW/GRB tiling ToOs. *(Impact: Reduces sensitivity to rapidly fading counterparts at the well-localized neutrino position.)*

## References

- Margutti et al. (2026), Rubin ToO Revised Strategy 2026, Section 3.3, Figure 3, Table 5
- Stein et al. (2025), GCN 39639 (IC250309A + GRB coincidence follow-up)
