# ZTF Wide-Field GW BNS/NSBH Search Plan (Broad Triggers)

- **Plan ID:** `ztf-gw-bns-nsbh-search` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` / `bns` · **Science Case:** `bns_kilonova`
- **Data Release:** `quicklook_immediate_reduced_24h` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/ztf-gw-bns-nsbh-search.json`](../../plans/gw/ztf-gw-bns-nsbh-search.json)

Standalone wide-field ZTF Partnership (program_id=2) search plan with permissive BNS/NSBH trigger thresholds (HasNS >= 0.01, FAR <= 1/month, area <= 2000 deg^2) across Preliminary/Initial/Update alerts so ZTF tiles almost any observable neutron-star merger independently of Rubin's stricter cuts. Adapts automatically to updated skymaps while skipping already-observed fields, and halts remaining tiles once a counterpart is confirmed.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW (bns) Alert<br/>Streams: gcn_kafka, gracedb<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: preliminary/initial/update<br/>FAR ≤ 1/0.1 yr (3.9e-07 Hz)<br/>HasNS ≥ 1%<br/>Ω(90%) ≤ 2000 deg²"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (1 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤12h | res≤18h | optical)"]
        step_ztf_wide_search["ztf-wide-search<br/>ZTF (observation_plan)<br/>T0+60m..T0+24h<br/>filters=ztfg,ztfr · 300s<br/>QA:pass/warn · SLA≤6h"]
        style step_ztf_wide_search fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 12 h | 18 h | optical | no | no |
