# TDAMM Bright LMXRB Outburst Strictly Simultaneous Multiwavelength Plan

- **Plan ID:** `tdamm-xrb-outburst-simultaneous` · **Version:** `0.0.1` · **Status:** `draft` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `xrb` / `bright_lmxrb_outburst` · **Science Case:** `xrb_outburst`
- **Data Release:** `immediate_public` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/xrb/tdamm-xrb-outburst-simultaneous.json`](../../plans/xrb/tdamm-xrb-outburst-simultaneous.json)

Implements the 4th TDAMM Workshop White Paper Section 6.3 Community Observing Plan for exceptionally bright or predictable Low-Mass Black Hole X-ray Binary outbursts. Enforces strict multiwavelength simultaneity between NICER fast X-ray timing, VLA sub-array radio, and LCO optical photometry across rising hard-state and state-transition phases.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["XRB (bright_lmxrb_outburst) Alert<br/>Streams: gcn_kafka, atel, xbnews, voevent<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/update<br/>|b_gal| ≤ 15°<br/>Confirm in: xray+optical"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    gov_gate{"TDAMM Trigger Advocate Committee Approval (SLA ≤ 12h)?"}
    gate -->|Notify| gov_gate
    gov_reject["Declined by Advisory Committee"]
    gov_gate -->|Reject| gov_reject
    exec_plan["Activate Campaign (5 steps)"]
    gov_gate -->|Approve| exec_plan
    style gov_gate fill:#fef3c7,stroke:#d97706,color:#1f2937
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["saturation or bright limit → adjust exposure or subarray"]
        style esc_0 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_1["state transition detected → escalate to advisory board"]
        style esc_1 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_early_followup["Early Followup (X≥3 fac | obs≤48h | res≤72h | xray+radio+optical | STRICT SIMULTANEOUS)"]
        step_nicer_xrb_rise["nicer-xrb-rise<br/>NICER (followup)<br/>T0+6h..T0+2d<br/>5 ks<br/>approval≤180m · SLA≤12h · manual-send"]
        style step_nicer_xrb_rise fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_vla_xrb_rise_sim["vla-xrb-rise-sim<br/>VLA (followup)<br/>T0+6h..T0+2d<br/>bands=C,X,Ku · 90 min · sub-array · pol<br/>approval≤180m · SLA≤24h · manual-send"]
        style step_vla_xrb_rise_sim fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_lco_xrb_rise_sim["lco-xrb-rise-sim<br/>SINISTRO (followup)<br/>T0+6h..T0+2d<br/>bands=gp,rp,ip · 30s<br/>SLA≤6h"]
        style step_lco_xrb_rise_sim fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_state_transition["State Transition (X≥2 fac | obs≤336h | res≤384h | xray+radio | STRICT SIMULTANEOUS)"]
        step_nicer_xrb_trans["nicer-xrb-trans<br/>NICER (followup)<br/>T0+7d..T0+30d<br/>6 ks<br/>approval≤240m · SLA≤24h · manual-send"]
        style step_nicer_xrb_trans fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_vla_xrb_trans_sim["vla-xrb-trans-sim<br/>VLA (followup)<br/>T0+7d..T0+30d<br/>bands=C,X,Ku · 90 min · sub-array · pol<br/>approval≤240m · SLA≤48h · manual-send"]
        style step_vla_xrb_trans_sim fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    step_nicer_xrb_rise <-->|"simultaneous ±15m"| step_vla_xrb_rise_sim
    step_nicer_xrb_rise <-->|"simultaneous ±15m"| step_lco_xrb_rise_sim
    step_nicer_xrb_trans <-->|"simultaneous ±15m"| step_vla_xrb_trans_sim
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `early_followup` | `all` | 3 | 48 h | 72 h | xray, radio, optical | yes | no |
| `state_transition` | `all` | 2 | 336 h | 384 h | xray, radio | yes | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `1` · **Hours/trigger:** `15.0` · **Annual budget:** `15.0 h`

## References

- 4th TDAMM Workshop White Paper (2026), X-ray Binaries Community Observing Plan (Tables 11-12)
