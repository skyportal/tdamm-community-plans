# TDAMM Community Observing Plan Decision Trees

Auto-generated from [`plans/*.json`](../../plans/) by `tdamm-plans-visualize`.

## Cross-Stream Alert Routing

```mermaid
flowchart TD
    root(["Incoming Astronomical Alert<br/>GCN Kafka · SCiMMA · TNS · ATel · SNEWS · JPL Scout"])
    stream_grb{"GRB Stream"}
    root --> stream_grb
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
    plan_rubin_gw_bns_ir1["rubin-gw-bns-ir1<br/>production · 6 steps · 4 tiers"]
    stream_gw --> plan_rubin_gw_bns_ir1
    style plan_rubin_gw_bns_ir1 fill:#dbeafe,stroke:#2563eb,color:#1f2937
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

| Plan | Trigger | Mode | Governance | Steps | Release Policy | Diagram |
|---|---|---|---|---:|---|---|
| **Binary Black Hole AGN-Disk Flare Monitoring Campaign** | `gw` | `production` | `automatic` | 3 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-bbh-agn-flare.md) |
| **IGWN IR1 Multi-Facility Binary Neutron Star Kilonova Campaign** | `gw` | `production` | `hybrid` | 6 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-bns-ir1-production.md) |
| **IGWN IR1 Binary Neutron Star Rehearsal Drill** | `gw` | `rehearsal` | `automatic` | 4 | `rehearsal_internal` | [View Decision Tree](gw-bns-ir1-rehearsal.md) |
| **Survey-Agnostic GW Multi-Candidate Photometric & Spectroscopic Triage Plan** | `gw/bns` | `production` | `hybrid` | 4 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-candidate-triage.md) |
| **Confirmed GW Counterpart Multi-Wavelength Characterization Plan** | `gw/bns` | `production` | `hybrid` | 3 | `quicklook_immediate_reduced_24h` | [View Decision Tree](gw-counterpart-characterization.md) |
| **Rubin Observatory IR1 Binary Neutron Star Merger ToO Strategy (Gold/Silver/Bronze)** | `gw/bns` | `production` | `hybrid` | 6 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-gw-bns-ir1.md) |
| **Rubin Observatory Coincident Neutrino + GW/GRB Deep ToO Campaign** | `neutrino/neutrino_mm_coincidence` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-neutrino-coincidence.md) |
| **Rubin Observatory Extremely-High-Energy (>1 PeV) Neutrino Deep ToO Campaign** | `neutrino/ehe_neutrino` | `production` | `automatic` | 2 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-neutrino-ehe.md) |
| **Rubin Observatory Standard High-Energy Neutrino ToO Campaign** | `neutrino/standard_neutrino` | `production` | `automatic` | 4 | `rubin_alerts_immediate_pixels_80h` | [View Decision Tree](rubin-neutrino-standard.md) |
| **TDAMM & Rubin Ultra-Long / Multiply-Triggered GRB Multi-Facility Plan** | `grb/ultra_long_grb` | `production` | `hybrid` | 6 | `immediate_public` | [View Decision Tree](tdamm-grb-ulgrb-multifacility.md) |
| **TDAMM Nearby Tidal Disruption Event (<65 Mpc) Pre-Peak & Multi-Year Plan** | `tde/nearby_tde` | `production` | `advisory_board_vetted` | 8 | `immediate_public` | [View Decision Tree](tdamm-tde-nearby.md) |
| **TDAMM Bright LMXRB Outburst Strictly Simultaneous Multiwavelength Plan** | `xrb/bright_lmxrb_outburst` | `production` | `advisory_board_vetted` | 5 | `immediate_public` | [View Decision Tree](tdamm-xrb-outburst-simultaneous.md) |
| **ZTF Wide-Field GW BNS/NSBH Search Plan (Broad Triggers)** | `gw/bns` | `production` | `automatic` | 1 | `quicklook_immediate_reduced_24h` | [View Decision Tree](ztf-gw-bns-nsbh-search.md) |
