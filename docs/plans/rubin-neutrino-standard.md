# Rubin Observatory Standard High-Energy Neutrino ToO Campaign

- **Plan ID:** `rubin-neutrino-standard` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `neutrino` / `standard_neutrino` · **Science Case:** `neutrino_counterpart`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/neutrino/rubin-neutrino-standard.json`](../../plans/neutrino/rubin-neutrino-standard.json)

Implements Rubin ToO 2026 Section 3.1 (Figure 3 / Table 3) for individual IceCube and KM3NeT high-energy neutrino alerts with astrophysical probability P_astro > 40% (strictly evaluated on p_astro, not signalness), >=90% localization in one Rubin pointing, |b| > 10 deg, and airmass < 2.0.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["NEUTRINO (standard_neutrino) Alert<br/>Streams: gcn_kafka<br/>[PRODUCTION]"])
    prio{"Priority #3: Not claimed by<br/>rubin-neutrino-ehe, rubin-neutrino-coincidence?"}
    alert --> prio
    prio_no["Skip (Handled by higher-priority plan)"]
    prio -->|No| prio_no
    gate{"Pass Trigger Criteria?<br/>Streams: ICECUBE_Astrotrack_GOLD/KM3NET_HE_TRACK<br/>Notice: initial/retraction_excluded<br/>No DQ issues<br/>p_astro ≥ 40%<br/>90% in 1 pointing<br/>P_obs ≥ 90%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Obs ≥ 20m"}
    prio -->|Yes| gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (4 steps)"]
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
        step_rubin_nu_std_n0_g["rubin-nu-std-n0-g<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>filters=g · 4×30s<br/>SLA≤4h"]
        style step_rubin_nu_std_n0_g fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_nu_std_n0_rz["rubin-nu-std-n0-rz<br/>LSSTCam (observation_plan)<br/>T0+15m..T0+12h<br/>seq=r,z · 30s · Δt≥15m<br/>SLA≤6h"]
        style step_rubin_nu_std_n0_rz fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_monitoring["Monitoring (X≥1 fac | obs≤240h | res≤288h | optical)"]
        step_rubin_nu_std_deep_g["rubin-nu-std-deep-g<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+8d<br/>filters=g · 4×30s<br/>SLA≤24h"]
        style step_rubin_nu_std_deep_g fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_nu_std_daily_grz["rubin-nu-std-daily-grz<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+10d<br/>filters=g,r,z · 30s<br/>SLA≤24h"]
        style step_rubin_nu_std_daily_grz fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    step_rubin_nu_std_n0_g -->|start_after| step_rubin_nu_std_n0_rz
    step_rubin_nu_std_n0_g -->|start_after| step_rubin_nu_std_deep_g
    step_rubin_nu_std_n0_rz -->|start_after| step_rubin_nu_std_daily_grz
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 24 h | optical | no | no |
| `monitoring` | `all` | 1 | 240 h | 288 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `5.0` · **Hours/trigger:** `0.2` · **Annual budget:** `0.9 h`

1. Reduce the 120 s g-band exposures on Nights 0, 1, and 7 to standard 30 s visits. *(Impact: Reduces sensitivity to young supernovae where the deep Night 0 limit constrains explosion time.)*
2. Increase min_p_astro threshold above 0.40 to lower annual trigger rate. *(Impact: Shrinks statistical sample needed for neutrino-counterpart population constraints.)*

## References

- Margutti et al. (2026), Rubin ToO Revised Strategy 2026, Section 3.1, Figure 3, Table 3
- Stein et al. (2026), GCN 45134 (IceCube-260708A Rubin Observatory follow-up)
- 4th TDAMM Workshop White Paper (2026), Neutrinos Community Observing Plan
