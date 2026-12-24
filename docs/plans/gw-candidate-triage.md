# Survey-Agnostic GW Multi-Candidate Photometric & Spectroscopic Triage Plan

- **Plan ID:** `gw-candidate-triage` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `bns` · **Science Case:** `bns_kilonova`
- **Data Release:** `quicklook_immediate_reduced_24h` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/gw-candidate-triage.json`](../../plans/gw/gw-candidate-triage.json)

Decoupled candidate-triage plan that activates whenever broker/survey candidates (from ZTF, Rubin, DECam, WINTER, or TNS) fall inside a GW BNS/NSBH localization. Fans out LCO, WINTER, SEDM, and SOAR follow-up across up to 10 ranked candidates and automatically cancels remaining unconfirmed triage requests once a counterpart is confirmed.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (bns) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>HasNS ≥ 1%<br/>Ω(90%) ≤ 2000 deg²<br/>Broker counterpart match required"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Hybrid Activate: Auto First Epoch + Operator / Trigger Advocate Oversight"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥2 fac | obs≤24h | res≤36h | optical+nir+spectroscopy)"]
        step_lco_triage_phot["lco-triage-phot<br/>SINISTRO (followup)<br/>T0+60m..T0+24h<br/>bands=gp,rp,ip · 180s<br/>cp:candidate · vis-check · SLA≤6h"]
        style step_lco_triage_phot fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_winter_triage_nir["winter-triage-nir<br/>WINTER (followup)<br/>T0+60m..T0+24h<br/>filter=J<br/>cp:candidate · vis-check · SLA≤10h"]
        style step_winter_triage_nir fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_sedm_triage_spec["sedm-triage-spec<br/>SEDM (followup)<br/>T0+60m..T0+24h<br/>IFU<br/>cp:candidate · vis-check · SLA≤12h"]
        style step_sedm_triage_spec fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_soar_triage_spec["soar-triage-spec<br/>SOAR GHTS (followup)<br/>T0+60m..T0+24h<br/>GHTS_R_400m1_2x2 · 600s<br/>cp:saved · vis-check · approval≤60m · SLA≤12h"]
        style step_soar_triage_spec fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 2 | 24 h | 36 h | optical, nir, spectroscopy | no | no |
