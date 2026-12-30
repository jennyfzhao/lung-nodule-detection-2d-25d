# Frozen cohort records

| File | Contents |
|---|---|
| pilot_selection.csv | Public IDC patient IDs and CT series UIDs for all ten original downloads |
| pilot_split.json | Exact nine-patient pilot partition; absent patient 0009 excluded for annotation review |
| pilot_annotation_qc.csv | Original ten-patient report: ROI counts, ROI/SOP-z mismatches, consensus boxes and positive slices |
| expansion_selection.csv | Frozen random 50 newly selected study IDs/series UIDs and estimated series sizes |
| expansion_qc.csv | Actual download and annotation/geometry audit of all 50 selected cases |
| expanded_included.csv | Public identifiers for the 49 included studies |
| expanded_split.json | Frozen split: 33 train, 8 val, 8 fresh independent test |

Expansion selected using IDC index 0.14.0 / IDC data 26.0.0, seed 42, from 985 eligible patients after excluding all ten pilot IDs and requiring one uniquely matched XML and CT series per patient. Total estimated size: 6.335372176 GB (decimal). Verified unique patients and no overlap. All 50 series downloaded and audited on 2026-12-30; refer to [cohort QC](../../docs/expanded-cohort.md) for inclusion details. Three expanded training experiments and the final independent evaluation are recorded in the [experiment log](../README.md).

These are public de-identified collection identifiers and aggregate counts, not scans or local filesystem paths. Dataset credit: Armato III et al., Data From LIDC-IDRI, TCIA (2015), https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX. Use the collection under its applicable data usage terms.
