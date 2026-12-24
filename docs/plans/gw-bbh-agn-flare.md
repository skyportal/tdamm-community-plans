# Binary Black Hole AGN-Disk Flare Monitoring Campaign

- **Plan ID:** `gw-bbh-agn-flare` · **Version:** `0.0.1` · **Status:** `draft` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `gw` · **Science Case:** `bbh_agn_flare`
- **Data Release:** `quicklook_immediate_reduced_24h` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/gw/gw-bbh-agn.json`](../../plans/gw/gw-bbh-agn.json)

Longer-baseline optical and spectroscopic follow-up plan for well-localized binary black hole mergers targeting candidate AGN-disk flares. Demonstrates relaxed multi-day responsiveness constraints compared to rapid BNS kilonova campaigns.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GW Alert<br/>Streams: GCN / SkyPortal<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>HasNS ≤ 10%<br/>Ω(90%) ≤ 150 deg²<br/>D ≤ 1500 Mpc<br/>Broker counterpart match required"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (3 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_search["Search (X≥1 fac | obs≤24h | res≤48h)"]
        step_lco_agn_baseline["lco-agn-baseline<br/>SINISTRO (followup)<br/>T0+2h..T0+24h<br/>bands=gp,rp,ip · 180s<br/>cp:candidate · vis-check · SLA≤18h"]
        style step_lco_agn_baseline fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
    subgraph phase_characterization["Characterization (X≥2 fac | obs≤168h | res≤240h)"]
        step_winter_agn_nir["winter-agn-nir<br/>WINTER (followup)<br/>T0+24h..T0+7d<br/>filter=J<br/>cp:confirmed · vis-check · SLA≤36h"]
        style step_winter_agn_nir fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_soar_agn_spec["soar-agn-spec<br/>SOAR GHTS (followup)<br/>T0+2d..T0+7d<br/>GHTS_R_400m1_2x2 · 900s<br/>cp:confirmed · vis-check · approval≤240m · SLA≤48h"]
        style step_soar_agn_spec fill:#ede9fe,stroke:#7c3aed,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `search` | `all` | 1 | 24 h | 48 h | — | no | no |
| `characterization` | `all` | 2 | 168 h | 240 h | — | no | yes |
