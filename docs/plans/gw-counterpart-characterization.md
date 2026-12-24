# Confirmed GW Counterpart Multi-Wavelength Characterization Plan

- **Plan ID:** `gw-counterpart-characterization` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `bns` · **Science Case:** `bns_kilonova`
- **Data Release:** `quicklook_immediate_reduced_24h` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/gw-counterpart-characterization.json`](../../plans/gw/gw-counterpart-characterization.json)

Standalone characterization campaign triggered automatically as soon as any candidate on a GW BNS/NSBH event is marked confirmed (independent of which survey or broker discovered it). Dispatches deep optical spectroscopy (SOAR), multi-band photometric monitoring (LCO), and X-ray afterglow observations (NICER).

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (bns) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>HasNS ≥ 1%<br/>Ω(90%) ≤ 10000 deg²"}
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
    subgraph phase_characterization["Characterization (X≥2 fac | obs≤72h | res≤96h | optical+spectroscopy+xray)"]
        step_soar_char_spec["soar-char-spec<br/>SOAR GHTS (followup)<br/>T0+24h..T0+5d<br/>GHTS_R_400m1_2x2 · 900s<br/>cp:confirmed · vis-check · approval≤90m · SLA≤24h"]
        style step_soar_char_spec fill:#ede9fe,stroke:#7c3aed,color:#1f2937
        step_lco_char_phot["lco-char-phot<br/>SINISTRO (followup)<br/>T0+24h..T0+7d<br/>bands=gp,rp,ip,zs · 300s<br/>cp:confirmed · vis-check · SLA≤12h"]
        style step_lco_char_phot fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_nicer_char_xray["nicer-char-xray<br/>NICER (followup)<br/>T0+24h..T0+10d<br/>10 ks<br/>cp:confirmed · vis-check · approval≤120m · SLA≤24h · manual-send"]
        style step_nicer_char_xray fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `characterization` | `all` | 2 | 72 h | 96 h | optical, spectroscopy, xray | no | no |
