# IGWN IR1 Multi-Facility Binary Neutron Star Kilonova Campaign

- **Plan ID:** `gw-bns-ir1-production` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` · **Science Case:** `bns_kilonova`
- **Data Release:** `quicklook_immediate_reduced_24h` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/gw-bns-ir1-production.json`](../../plans/gw/gw-bns-ir1-production.json)

Coordinated optical, near-infrared, spectroscopic, and X-ray observing plan for well-localized IGWN Interim Run 1 binary neutron star mergers. Enforces explicit per-phase facility quorum and result-turnaround constraints so rapid optical/NIR discoveries feed spectroscopic and X-ray characterization without redundant telescope triggers.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW Alert<br/>Streams: GCN / SkyPortal<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>HasNS ≥ 50%<br/>Ω(90%) ≤ 300 deg²<br/>D ≤ 300 Mpc"}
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
    subgraph phase_search["Search (X≥2 fac | obs≤12h | res≤24h)"]
        step_ztf_search["ztf-search<br/>ZTF (observation_plan)<br/>T0+60m..T0+8h<br/>filters=g,r · 300s<br/>QA:pass/warn · SLA≤6h"]
        style step_ztf_search fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_winter_search_nir["winter-search-nir<br/>WINTER (followup)<br/>T0+90m..T0+12h<br/>filter=J<br/>cp:candidate · vis-check · SLA≤10h"]
        style step_winter_search_nir fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_lco_rapid_phot["lco-rapid-phot<br/>SINISTRO (followup)<br/>T0+90m..T0+12h<br/>bands=gp,rp,ip · 180s<br/>cp:candidate · vis-check · SLA≤6h"]
        style step_lco_rapid_phot fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥2 fac | obs≤72h | res≤96h)"]
        step_sedm_spec_fast["sedm-spec-fast<br/>SEDM (followup)<br/>T0+24h..T0+2d<br/>IFU<br/>cp:confirmed · vis-check · SLA≤12h"]
        style step_sedm_spec_fast fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_soar_spec_deep["soar-spec-deep<br/>SOAR GHTS (followup)<br/>T0+24h..T0+3d<br/>GHTS_R_400m1_2x2 · 900s<br/>cp:confirmed · vis-check · approval≤90m · SLA≤24h"]
        style step_soar_spec_deep fill:#fef3c7,stroke:#d97706,color:#1f2937
        step_nicer_xray_too["nicer-xray-too<br/>NICER (followup)<br/>T0+24h..T0+3d<br/>10 ks<br/>cp:confirmed · vis-check · approval≤120m · SLA≤24h · manual-send"]
        style step_nicer_xray_too fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
    step_sedm_spec_fast -.->|fallback_for| step_soar_spec_deep
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 2 | 12 h | 24 h | — | no | no |
| `characterization` | `all` | 2 | 72 h | 96 h | — | no | yes |
