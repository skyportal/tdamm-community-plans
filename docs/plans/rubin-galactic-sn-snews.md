# Rubin Observatory Galactic Supernova (SNEWS) ToO Strategy

- **Plan ID:** `rubin-galactic-sn-snews` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `galactic_sn` / `galactic_supernova` · **Science Case:** `galactic_supernova`
- **Data Release:** `immediate_public` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/galactic-sn/rubin-galactic-sn-snews.json`](../../plans/galactic-sn/rubin-galactic-sn-snews.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 7 (unchanged from RubinToO2024) Galactic Supernova strategy triggered by a SNEWS neutrino burst alert. Continuously tiles the neutrino localization in i-band alternating 1 s exposures (to avoid saturation if bright) and 15 s exposures (to penetrate heavy Galactic plane extinction) for up to 12 hours until the optical/IR counterpart is unambiguously identified.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["GALACTIC_SN (galactic_supernova) Alert<br/>Streams: snews, gcn_kafka<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>|b_gal| ≤ 20°<br/>Airmass < 2.5"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    exec_plan["Auto-Activate (2 steps)"]
    gate -->|Yes| exec_plan
    style exec_plan fill:#dcfce7,stroke:#16a34a,color:#1f2937
    subgraph esc["Runtime Escalation & Abort Rules"]
        esc_0["event retracted → abort immediately"]
        style esc_0 fill:#fee2e2,stroke:#dc2626,color:#1f2937
        esc_1["counterpart confirmed → continue modify or halt by board"]
        style esc_1 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
        esc_2["saturation or bright limit → adjust exposure or subarray"]
        style esc_2 fill:#e0f2fe,stroke:#0284c7,color:#1f2937
    end
    style alert fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style no_too fill:#f3f4f6,stroke:#6b7280,color:#374151
```

## Multi-Facility Execution Flow

```mermaid
flowchart LR
    subgraph phase_prompt["Prompt (X≥1 fac | obs≤1h | res≤2h | optical)"]
        step_rubin_gal_sn_i_1s["rubin-gal-sn-i-1s<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>filters=i · 1s<br/>SLA≤1h"]
        style step_rubin_gal_sn_i_1s fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_gal_sn_i_15s["rubin-gal-sn-i-15s<br/>LSSTCam (observation_plan)<br/>T0..T0+12h<br/>filters=i · 15s<br/>SLA≤1h"]
        style step_rubin_gal_sn_i_15s fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `prompt` | `all` | 1 | 1 h | 2 h | optical | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `0.02` · **Hours/trigger:** `12.0` · **Annual budget:** `0.3 h`

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 7
- Andreoni et al. (2024), Rubin ToO 2024 Strategy Report, Section 7
- rubin_scheduler.scheduler.example.too_surveys (SN_Galactic)
