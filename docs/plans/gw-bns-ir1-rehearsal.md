# IGWN IR1 Binary Neutron Star Rehearsal Drill

- **Plan ID:** `gw-bns-ir1-rehearsal` · **Version:** `0.0.1` · **Status:** `approved` · **Mode:** `rehearsal` (dry-run: `True`)
- **Trigger:** `gw` · **Science Case:** `rehearsal_drill`
- **Data Release:** `rehearsal_internal` (proprietary period: `0 h`, auto-publish: `False`)
- **Source JSON:** [`plans/gw/gw-bns-ir1-rehearsal.json`](../../plans/gw/gw-bns-ir1-rehearsal.json)

End-to-end dry-run rehearsal plan for IGWN Interim Run 1 mock/MDC alerts. Exercises wide-field tiling, quality gating, broker counterpart ingestion, observability checks, trigger-advocate approval, and fallback release without contacting remote facility queues.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW Alert<br/>Streams: GCN / SkyPortal<br/>[REHEARSAL / DRY-RUN]"])
    gate{"Pass Trigger Criteria?<br/>HasNS ≥ 50%<br/>Ω(90%) ≤ 500 deg²<br/>D ≤ 350 Mpc"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (4 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥2 fac | obs≤12h | res≤24h)"]
        step_ztf_search["ztf-search<br/>ZTF (observation_plan)<br/>T0+60m..T0+6h<br/>filters=g,r · 180s<br/>QA:pass/warn · SLA≤4h"]
        style step_ztf_search fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_winter_nir_backup["winter-nir-backup<br/>WINTER (observation_plan)<br/>T0+60m..T0+12h<br/>filters=J · 120s<br/>SLA≤8h"]
        style step_winter_nir_backup fill:#fef3c7,stroke:#d97706,color:#1f2937
        step_lco_candidate_img["lco-candidate-img<br/>SINISTRO (followup)<br/>T0+90m..T0+12h<br/>bands=gp,rp,ip · 180s<br/>cp:candidate · vis-check · SLA≤6h"]
        style step_lco_candidate_img fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥1 fac | obs≤72h | res≤96h)"]
        step_sedm_ifu_class["sedm-ifu-class<br/>SEDM (followup)<br/>T0+24h..T0+3d<br/>IFU<br/>cp:confirmed · vis-check · approval≤60m · SLA≤12h"]
        style step_sedm_ifu_class fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    step_ztf_search -.->|fallback_for| step_winter_nir_backup
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 2 | 12 h | 24 h | — | no | no |
| `characterization` | `all` | 1 | 72 h | 96 h | — | no | yes |
