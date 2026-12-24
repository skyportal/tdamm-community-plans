# Rubin Observatory Extremely-High-Energy (>1 PeV) Neutrino Deep ToO Campaign

- **Plan ID:** `rubin-neutrino-ehe` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `neutrino` / `ehe_neutrino` · **Science Case:** `neutrino_ehe`
- **Data Release:** `rubin_alerts_immediate_pixels_80h` (proprietary period: `80 h`, auto-publish: `True`)
- **Source JSON:** [`plans/neutrino/rubin-neutrino-ehe.json`](../../plans/neutrino/rubin-neutrino-ehe.json)

Implements Rubin ToO 2026 Section 3.2 (Table 4 / Figure 3) for extremely-high-energy (>1 PeV) IceCube and KM3NeT neutrino alerts with P_astro > 50%. Highest-priority branch in the mutually exclusive neutrino decision tree.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["NEUTRINO (ehe_neutrino) Alert<br/>Streams: gcn_kafka<br/>[PRODUCTION]"])
    prio{"Priority #1: Not claimed by<br/>rubin-neutrino-coincidence, rubin-neutrino-standard?"}
    alert --> prio
    prio_no["Skip (Handled by higher-priority plan)"]
    prio -->|No| prio_no
    gate{"Pass Trigger Criteria?<br/>Streams: ICECUBE_Astrotrack_GOLD/KM3NET_HE_TRACK<br/>Notice: initial/retraction_excluded<br/>No DQ issues<br/>p_astro ≥ 50%<br/>E ≥ 1 PeV<br/>90% in 1 pointing<br/>P_obs ≥ 90%<br/>|b_gal| > 10°<br/>Airmass < 2<br/>Obs ≥ 20m"}
    prio -->|Yes| gate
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
        step_rubin_ehe_n0["rubin-ehe-n0<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>seq=g,r,z · 4×30s · Δt≥15m<br/>SLA≤4h"]
        style step_rubin_ehe_n0 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_monitoring["Monitoring (X≥1 fac | obs≤240h | res≤288h | optical)"]
        step_rubin_ehe_n1_9["rubin-ehe-n1-9<br/>LSSTCam (observation_plan)<br/>T0+24h..T0+10d<br/>filters=g,r,z · 4×30s<br/>SLA≤24h"]
        style step_rubin_ehe_n1_9 fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 24 h | optical | no | no |
| `monitoring` | `all` | 1 | 240 h | 288 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `0.3` · **Hours/trigger:** `1.0` · **Annual budget:** `0.33 h`

1. Fall back to the standard 0.2 h/event neutrino cadence (Table 3) with 30 s exposures. *(Impact: Reduces sensitivity to z > 1 counterparts.)*

## References

- Margutti et al. (2026), Rubin ToO Revised Strategy 2026, Section 3.2, Figure 3, Table 4
- 4th TDAMM Workshop White Paper (2026), Neutrinos Community Observing Plan
