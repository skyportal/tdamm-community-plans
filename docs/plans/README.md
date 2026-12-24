# TDAMM Community Observing Plan Decision Trees

Auto-generated from [`plans/<topic>/*.json`](../../plans/) by `tdamm-plans-visualize`.

## Cross-Stream Alert Routing

```mermaid
flowchart TD
    root(["Incoming Astronomical Alert<br/>GCN Kafka · SCiMMA · TNS · ATel · SNEWS · JPL Scout"])
    stream_galactic_sn{"GALACTIC_SN Stream"}
    root --> stream_galactic_sn
    plan_rubin_galactic_sn_snews["rubin-galactic-sn-snews<br/>production · 2 steps"]
    stream_galactic_sn --> plan_rubin_galactic_sn_snews
    style plan_rubin_galactic_sn_snews fill:#dbeafe,stroke:#2563eb,color:#1f2937
    stream_grb{"GRB Stream"}
    root --> stream_grb
    plan_rubin_grb_cluster_local["rubin-grb-cluster-local<br/>production · 2 steps"]
    stream_grb --> plan_rubin_grb_cluster_local
    style plan_rubin_grb_cluster_local fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_grb_lensed["rubin-grb-lensed<br/>production · 1 steps"]
    stream_grb --> plan_rubin_grb_lensed
    style plan_rubin_grb_lensed fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_grb_merger_long["rubin-grb-merger-long<br/>production · 3 steps"]
    stream_grb --> plan_rubin_grb_merger_long
    style plan_rubin_grb_merger_long fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_grb_polarized["rubin-grb-polarized<br/>production · 2 steps"]
    stream_grb --> plan_rubin_grb_polarized
    style plan_rubin_grb_polarized fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_grb_short["rubin-grb-short<br/>production · 2 steps"]
    stream_grb --> plan_rubin_grb_short
    style plan_rubin_grb_short fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_grb_ultralong["rubin-grb-ultralong<br/>production · 2 steps"]
    stream_grb --> plan_rubin_grb_ultralong
    style plan_rubin_grb_ultralong fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_grb_vhe["rubin-grb-vhe<br/>production · 4 steps · 2 tiers"]
    stream_grb --> plan_rubin_grb_vhe
    style plan_rubin_grb_vhe fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_tdamm_grb_ulgrb_multifacility["tdamm-grb-ulgrb-multifacility<br/>production · 6 steps"]
    stream_grb --> plan_tdamm_grb_ulgrb_multifacility
    style plan_tdamm_grb_ulgrb_multifacility fill:#dbeafe,stroke:#2563eb,color:#1f2937
    stream_gw{"GW Stream"}
    root --> stream_gw
    plan_gw_bbh_agn_flare["gw-bbh-agn-flare<br/>production · 3 steps"]
    stream_gw --> plan_gw_bbh_agn_flare
    style plan_gw_bbh_agn_flare fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_gw_bns_ir1_production["gw-bns-ir1-production<br/>production · 6 steps"]
    stream_gw --> plan_gw_bns_ir1_production
    style plan_gw_bns_ir1_production fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_gw_bns_ir1_rehearsal["gw-bns-ir1-rehearsal<br/>rehearsal · 4 steps"]
    stream_gw --> plan_gw_bns_ir1_rehearsal
    style plan_gw_bns_ir1_rehearsal fill:#f3f4f6,stroke:#6b7280,color:#1f2937
    plan_gw_candidate_triage["gw-candidate-triage<br/>production · 4 steps"]
    stream_gw --> plan_gw_candidate_triage
    style plan_gw_candidate_triage fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_gw_counterpart_characterization["gw-counterpart-characterization<br/>production · 3 steps"]
    stream_gw --> plan_gw_counterpart_characterization
    style plan_gw_counterpart_characterization fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_gw_bbh_ir1["rubin-gw-bbh-ir1<br/>production · 2 steps"]
    stream_gw --> plan_rubin_gw_bbh_ir1
    style plan_rubin_gw_bbh_ir1 fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_gw_bns_ir1["rubin-gw-bns-ir1<br/>production · 6 steps · 4 tiers"]
    stream_gw --> plan_rubin_gw_bns_ir1
    style plan_rubin_gw_bns_ir1 fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_gw_lensed_bns_ir1["rubin-gw-lensed-bns-ir1<br/>production · 6 steps · 2 tiers"]
    stream_gw --> plan_rubin_gw_lensed_bns_ir1
    style plan_rubin_gw_lensed_bns_ir1 fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_gw_nsbh_ir1["rubin-gw-nsbh-ir1<br/>production · 6 steps · 4 tiers"]
    stream_gw --> plan_rubin_gw_nsbh_ir1
    style plan_rubin_gw_nsbh_ir1 fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_gw_ssm_ir1["rubin-gw-ssm-ir1<br/>production · 4 steps · 3 tiers"]
    stream_gw --> plan_rubin_gw_ssm_ir1
    style plan_rubin_gw_ssm_ir1 fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_gw_unidentified_burst["rubin-gw-unidentified-burst<br/>production · 4 steps · 2 tiers"]
    stream_gw --> plan_rubin_gw_unidentified_burst
    style plan_rubin_gw_unidentified_burst fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_ztf_gw_bns_nsbh_search["ztf-gw-bns-nsbh-search<br/>production · 1 steps"]
    stream_gw --> plan_ztf_gw_bns_nsbh_search
    style plan_ztf_gw_bns_nsbh_search fill:#dbeafe,stroke:#2563eb,color:#1f2937
    stream_neutrino{"NEUTRINO Stream"}
    root --> stream_neutrino
    plan_rubin_neutrino_ehe["rubin-neutrino-ehe<br/>P1 · production · 2 steps"]
    stream_neutrino --> plan_rubin_neutrino_ehe
    style plan_rubin_neutrino_ehe fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_neutrino_coincidence["rubin-neutrino-coincidence<br/>P2 · production · 2 steps"]
    stream_neutrino --> plan_rubin_neutrino_coincidence
    style plan_rubin_neutrino_coincidence fill:#dbeafe,stroke:#2563eb,color:#1f2937
    plan_rubin_neutrino_standard["rubin-neutrino-standard<br/>P3 · production · 4 steps"]
    stream_neutrino --> plan_rubin_neutrino_standard
    style plan_rubin_neutrino_standard fill:#dbeafe,stroke:#2563eb,color:#1f2937
    stream_solar_system{"SOLAR_SYSTEM Stream"}
    root --> stream_solar_system
    plan_rubin_sso_pha_impactor["rubin-sso-pha-impactor<br/>production · 2 steps · 2 tiers"]
    stream_solar_system --> plan_rubin_sso_pha_impactor
    style plan_rubin_sso_pha_impactor fill:#dbeafe,stroke:#2563eb,color:#1f2937
    stream_tde{"TDE Stream"}
    root --> stream_tde
    plan_tdamm_tde_nearby["tdamm-tde-nearby<br/>production · 8 steps"]
    stream_tde --> plan_tdamm_tde_nearby
    style plan_tdamm_tde_nearby fill:#dbeafe,stroke:#2563eb,color:#1f2937
    stream_xrb{"XRB Stream"}
    root --> stream_xrb
    plan_tdamm_xrb_outburst_simultaneous["tdamm-xrb-outburst-simultaneous<br/>production · 5 steps"]
    stream_xrb --> plan_tdamm_xrb_outburst_simultaneous
    style plan_tdamm_xrb_outburst_simultaneous fill:#dbeafe,stroke:#2563eb,color:#1f2937
    style root fill:#1e293b,stroke:#0f172a,color:#f8fafc
```

## Catalog of Community Observing Plans

### Gravitational Waves (`plans/gw/`)

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **Binary Black Hole AGN-Disk Flare Monitoring Campaign** | `gw` | `production` | `automatic` | 3 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-bbh-agn-flare.md) |
| **IGWN IR1 Multi-Facility Binary Neutron Star Kilonova Campaign** | `gw` | `production` | `hybrid` | 6 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-bns-ir1-production.md) |
| **IGWN IR1 Binary Neutron Star Rehearsal Drill** | `gw` | `rehearsal` | `automatic` | 4 | `rehearsal_internal` | [View Decision Tree](gw-bns-ir1-rehearsal.md) |
| **Survey-Agnostic GW Multi-Candidate Photometric & Spectroscopic Triage Plan** | `gw/bns` | `production` | `hybrid` | 4 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-candidate-triage.md) |
| **Confirmed GW Counterpart Multi-Wavelength Characterization Plan** | `gw/bns` | `production` | `hybrid` | 3 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-counterpart-characterization.md) |
| **Rubin Observatory IR1 Binary Black Hole Merger ToO Strategy** | `gw/bbh` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-gw-bbh-ir1.md) |
| **Rubin Observatory IR1 Binary Neutron Star Merger ToO Strategy (Gold/Silver/Bronze)** | `gw/bns` | `production` | `hybrid` | 6 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-gw-bns-ir1.md) |
| **Rubin Observatory IR1 Gravitationally Lensed BNS Merger ToO Strategy** | `gw/lensed_bns` | `production` | `automatic` | 6 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-gw-lensed-bns-ir1.md) |
| **Rubin Observatory IR1 Neutron Star-Black Hole Merger ToO Strategy (Gold/Silver/Bronze)** | `gw/nsbh` | `production` | `hybrid` | 6 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-gw-nsbh-ir1.md) |
| **Rubin Observatory IR1 Sub-Solar Mass Merger ToO Strategy (Gold/Silver)** | `gw/ssm` | `production` | `hybrid` | 4 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-gw-ssm-ir1.md) |
| **Rubin Observatory Unidentified Gravitational-Wave Burst ToO Strategy (Advisory Board)** | `gw/unidentified_burst` | `production` | `advisory_board_vetted` | 4 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-gw-unidentified-burst.md) |
| **ZTF Wide-Field GW BNS/NSBH Search Plan (Broad Triggers)** | `gw/bns` | `production` | `automatic` | 1 | `quicklook_immediate_reduced_24h` | [View Decision Tree](ztf-gw-bns-nsbh-search.md) |

### High-Energy Neutrinos (`plans/neutrino/`)

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **Rubin Observatory Coincident Neutrino + GW/GRB Deep ToO Campaign** | `neutrino/neutrino_mm_coincidence` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-neutrino-coincidence.md) |
| **Rubin Observatory Extremely-High-Energy (>1 PeV) Neutrino Deep ToO Campaign** | `neutrino/ehe_neutrino` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-neutrino-ehe.md) |
| **Rubin Observatory Standard High-Energy Neutrino ToO Campaign** | `neutrino/standard_neutrino` | `production` | `automatic` | 4 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-neutrino-standard.md) |

### Gamma-Ray Bursts (`plans/grb/`)

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **Rubin Observatory Local Galaxy Cluster / Nearby Galaxy Coincident GRB ToO Strategy** | `grb/cluster_local_grb` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-grb-cluster-local.md) |
| **Rubin Observatory Gravitationally Lensed GRB (GLINT) ToO Strategy** | `grb/lensed_grb` | `production` | `automatic` | 1 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-grb-lensed.md) |
| **Rubin Observatory Merger-Driven Long GRB ToO Strategy** | `grb/merger_long_grb` | `production` | `automatic` | 3 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-grb-merger-long.md) |
| **Rubin Observatory Prompt-Polarization GRB (COSI / POLAR-2) ToO Strategy** | `grb/polarized_grb` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-grb-polarized.md) |
| **Rubin Observatory Short Gamma-Ray Burst (Fermi-GBM) ToO Strategy** | `grb/short_grb` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-grb-short.md) |
| **Rubin Observatory Ultra-Long and Multiply Triggered GRB ToO Strategy** | `grb/ultra_long_grb` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-grb-ultralong.md) |
| **Rubin Observatory Very High Energy (VHE, >100 GeV) GRB ToO Strategy (GBM & LAT)** | `grb/vhe_grb` | `production` | `automatic` | 4 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-grb-vhe.md) |
| **TDAMM & Rubin Ultra-Long / Multiply-Triggered GRB Multi-Facility Plan** | `grb/ultra_long_grb` | `production` | `hybrid` | 6 | `immediate_public` | [View Decision Tree](tdamm-grb-ulgrb-multifacility.md) |

### Solar System Objects (`plans/solar-system/`)

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **Rubin Observatory Small Potentially Hazardous Asteroid (PHA) Impactor ToO Strategy** | `solar_system/pha_impactor` | `production` | `automatic` | 2 | `immediate_public` | [View Decision Tree](rubin-sso-pha-impactor.md) |

### Galactic Supernovae (`plans/galactic-sn/`)

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **Rubin Observatory Galactic Supernova (SNEWS) ToO Strategy** | `galactic_sn/galactic_supernova` | `production` | `automatic` | 2 | `immediate_public` | [View Decision Tree](rubin-galactic-sn-snews.md) |

### Tidal Disruption Events (`plans/tde/`)

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **TDAMM Nearby Tidal Disruption Event (<65 Mpc) Pre-Peak & Multi-Year Plan** | `tde/nearby_tde` | `production` | `advisory_board_vetted` | 8 | `immediate_public` | [View Decision Tree](tdamm-tde-nearby.md) |

### X-Ray Binaries (`plans/xrb/`)

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **TDAMM Bright LMXRB Outburst Strictly Simultaneous Multiwavelength Plan** | `xrb/bright_lmxrb_outburst` | `production` | `advisory_board_vetted` | 5 | `immediate_public` | [View Decision Tree](tdamm-xrb-outburst-simultaneous.md) |
