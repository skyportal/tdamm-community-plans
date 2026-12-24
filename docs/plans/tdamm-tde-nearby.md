# TDAMM Nearby Tidal Disruption Event (<65 Mpc) Pre-Peak & Multi-Year Plan

- **Plan ID:** `tdamm-tde-nearby` · **Version:** `0.0.1` · **Status:** `draft` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `tde` / `nearby_tde` · **Science Case:** `tde_nearby`
- **Data Release:** `immediate_public` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/tde/tdamm-tde-nearby.json`](../../plans/tde/tdamm-tde-nearby.json)

Implements the 4th TDAMM Workshop White Paper Section 6.2 Community Observing Plan for nearby (<65 Mpc, z < 0.015) tidal disruption events. Captures pre-peak optical/spectroscopic/X-ray/radio rise within 24 hours, daily/logarithmic monitoring across weeks to months, and multi-year late-time QPE/outflow follow-up with immediate public data release.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["TDE (nearby_tde) Alert<br/>Streams: tns, atel, gcn_circular<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/update<br/>D ≤ 65 Mpc<br/>z < 0.015<br/>Broker counterpart match required"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    gov_gate{"TDAMM Trigger Advocate Committee Approval (SLA ≤ 12h)?"}
    gate -->|Notify| gov_gate
    gov_reject["Declined by Advisory Committee"]
    gov_gate -->|Reject| gov_reject
    exec_plan["Activate Campaign (8 steps)"]
    gov_gate -->|Approve| exec_plan
    style gov_gate fill:#fef3c7,stroke:#d97706,color:#1f2937
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_early_followup["Early Followup (X≥3 fac | obs≤24h | res≤48h | optical+spectroscopy+xray+radio)"]
        step_lco_tde_early["lco-tde-early<br/>SINISTRO (followup)<br/>T0+60m..T0+24h<br/>bands=gp,rp,ip · 120s<br/>cp:candidate · vis-check · SLA≤6h"]
        style step_lco_tde_early fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_soar_tde_class["soar-tde-class<br/>SOAR GHTS (followup)<br/>T0+2h..T0+24h<br/>GHTS_B_400m1_2x2 · 600s<br/>cp:candidate · vis-check · approval≤180m · SLA≤12h"]
        style step_soar_tde_class fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_nicer_tde_early["nicer-tde-early<br/>NICER (followup)<br/>T0+3h..T0+24h<br/>6 ks<br/>cp:confirmed · approval≤180m · SLA≤18h · manual-send"]
        style step_nicer_tde_early fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_vla_tde_firstlook["vla-tde-firstlook<br/>VLA (followup)<br/>T0+4h..T0+24h<br/>bands=C,X,Ku · 45 min<br/>cp:confirmed · approval≤240m · SLA≤24h · manual-send"]
        style step_vla_tde_firstlook fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    subgraph phase_monitoring["Monitoring (X≥2 fac | obs≤168h | res≤240h | optical+radio)"]
        step_lco_tde_daily["lco-tde-daily<br/>SINISTRO (followup)<br/>T0+24h..T0+90d<br/>bands=gp,rp,ip · 120s · Δlog t=0.2<br/>cp:confirmed · SLA≤24h"]
        style step_lco_tde_daily fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_vla_tde_monitoring["vla-tde-monitoring<br/>VLA (followup)<br/>T0+3d..T0+0.5yr<br/>bands=S,C,X,Ku · 60 min · Δlog t=0.3<br/>cp:confirmed · SLA≤72h · manual-send"]
        style step_vla_tde_monitoring fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_late_time["Late Time (X≥2 fac | obs≤8760h | res≤9000h | xray+radio)"]
        step_nicer_tde_qpe["nicer-tde-qpe<br/>NICER (followup)<br/>T0+0.5yr..T0+2.0yr<br/>20 ks<br/>cp:confirmed · SLA≤72h · manual-send"]
        style step_nicer_tde_qpe fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_vla_tde_late["vla-tde-late<br/>VLA (followup)<br/>T0+0.5yr..T0+2.0yr<br/>bands=S,C,X · 60 min · Δlog t=0.3<br/>cp:confirmed · SLA≤120h · manual-send"]
        style step_vla_tde_late fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `early_followup` | `all` | 3 | 24 h | 48 h | optical, spectroscopy, xray, radio | no | no |
| `monitoring` | `all` | 2 | 168 h | 240 h | optical, radio | no | no |
| `late_time` | `all` | 2 | 8760 h | 9000 h | xray, radio | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `0.1` · **Hours/trigger:** `20.0` · **Annual budget:** `2.0 h`

## References

- 4th TDAMM Workshop White Paper (2026), Tidal Disruption Events Community Observing Plan (Table 8-10)
