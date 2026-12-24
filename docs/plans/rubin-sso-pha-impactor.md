# Rubin Observatory Small Potentially Hazardous Asteroid (PHA) Impactor ToO Strategy

- **Plan ID:** `rubin-sso-pha-impactor` · **Version:** `0.0.1` · **Status:** `review` · **Mode:** `production` (dry-run: `False`)
- **Trigger:** `solar_system` / `pha_impactor` · **Science Case:** `solar_system_pha`
- **Data Release:** `immediate_public` (proprietary period: `0 h`, auto-publish: `True`)
- **Source JSON:** [`plans/solar-system/rubin-sso-pha-impactor.json`](../../plans/solar-system/rubin-sso-pha-impactor.json)

Machine-readable encoding of the Rubin ToO 2026 Red Team Report Section 6 Solar System Objects strategy for potentially Earth-impacting near-Earth objects alerted via the JPL Scout API-to-Kafka bridge. Executes 3 dithered astrometric epochs (~33 min spacing, 2x30 s r-band) on Day 0 in dark time (SSO_night), or 15 s exposures in the mounted r/i/z filter during near-Sun twilight (SSO_twilight), with immediate SSP notification and rapid MPC reporting.

## Trigger & Tier Decision Tree

```mermaid
flowchart TD
    alert(["SOLAR_SYSTEM (pha_impactor) Alert<br/>Streams: jpl_scout, gcn_kafka<br/>[PRODUCTION]"])
    gate{"Pass Trigger Criteria?<br/>Notice: initial/retraction_excluded<br/>Season: twilight_allowed<br/>Airmass < 2<br/>Obs ≥ 30m<br/>JPL Scout: neo≥98, rating≥3"}
    alert --> gate
    no_too["No Campaign / No ToO"]
    gate -->|No| no_too
    tier_eval{"Select Localization / Strategy Tier"}
    gate -->|Yes| tier_eval
    tier_dark["Regular Nighttime PHA Recovery (SSO_night)<br/>• rubin-pha-dark-ephem: LSSTCam (filters=r · 2×30s · Δt≥33m)"]
    tier_eval -->|"dark"| tier_dark
    style tier_dark fill:#dcfce7,stroke:#16a34a,color:#1f2937
    tier_twilight["Sunward Near-Sun Twilight PHA Recovery (SSO_twilight)<br/>• rubin-pha-twilight-ephem: LSSTCam (filters=z · 2×15s · Δt≥10m)"]
    tier_eval -->|"twilight"| tier_twilight
    style tier_twilight fill:#dcfce7,stroke:#16a34a,color:#1f2937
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
    subgraph phase_prompt["Prompt (X≥1 fac | obs≤3h | res≤6h | astrometry)"]
        step_rubin_pha_dark_ephem["rubin-pha-dark-ephem [dark]<br/>LSSTCam (observation_plan)<br/>T0..T0+3h<br/>filters=r · 2×30s · Δt≥33m<br/>SLA≤2h"]
        style step_rubin_pha_dark_ephem fill:#ecfdf5,stroke:#059669,color:#1f2937
        step_rubin_pha_twilight_ephem["rubin-pha-twilight-ephem [twilight]<br/>LSSTCam (observation_plan)<br/>T0..T0+2h<br/>filters=z · 2×15s · Δt≥10m<br/>SLA≤1h"]
        style step_rubin_pha_twilight_ephem fill:#ecfdf5,stroke:#059669,color:#1f2937
    end
```

## Phase Responsiveness Objectives

| Phase | Tier | Min Facilities (X) | Observe Within | Results Within (Y) | Wavelengths | Strict Simultaneity | Cancel Excess |
|---|---|---:|---:|---:|---|---|---|
| `prompt` | `dark` | 1 | 3 h | 6 h | astrometry | no | no |
| `prompt` | `twilight` | 1 | 2 h | 4 h | astrometry | no | no |

## Resource Budget & Downscoping

- **Expected triggers/year:** `1.5` · **Hours/trigger:** `0.1` · **Annual budget:** `0.2 h`

## References

- Margutti et al. (2026), Envisioning the Vera C. Rubin Observatory LSST Target of Opportunity Program: Revised Strategy 2026, Section 6
- JPL CNEOS Scout API (https://ssd-api.jpl.nasa.gov/doc/scout.html)
- rubin_scheduler.scheduler.example.too_surveys (SSO_night / SSO_twilight)
