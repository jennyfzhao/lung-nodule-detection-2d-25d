# Interactive research viewer demonstration

[Watch the 34-second captioned walkthrough (MP4)](research-viewer-demo.mp4) · [Run the viewer locally](../local-viewer.md)

These are cropped captures of the live Streamlit viewer running the frozen 2.5D model on validation study 02. The walkthrough is assembled from actual screenshot states; it is not a continuous recording or an inference-speed benchmark. This case yielded three grouped candidates from 109 axial slices at the frozen 0.10 threshold. It is illustrative, not a representative estimate of performance.

![Research viewer with the study selector, frozen threshold and candidate list](viewer-overview.jpg)

## Compare overlays

| Model only (amber) | Reader-consensus reference only (green) |
|---|---|
| ![Model candidate 1 on axial slice 68](model.jpg) | ![Consensus reference on the same axial slice](reference.jpg) |

![Candidate 1 with both overlays enabled and the grouped candidate table](both.jpg)

![Candidate 2 at axial slice 48 with overlays enabled](candidate2.jpg)

The score is detector confidence, not a probability of cancer. Approximate box dimensions are not clinical measurements. Independent test data were not used for these examples; the recorded independent test matched 8 of 15 references (53.3%) with 1.25 unmatched predictions per scan across eight studies.

## Data attribution

The CT images and reader annotations illustrated in these limited, cropped screenshots are derived from the public de-identified LIDC-IDRI collection, with lung-window rendering and model/reference overlays added. Images and reader annotations are distributed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/); see the [TCIA collection and usage policy](https://www.cancerimagingarchive.net/collection/lidc-idri/). Raw DICOM/XML data, model weights, private review records and full candidate image exports are not included.

Armato III, S. G., McLennan, G., Bidaut, L., McNitt-Gray, M. F., Meyer, C. R., Reeves, A. P., Zhao, B., Aberle, D. R., Henschke, C. I., Hoffman, E. A., Kazerooni, E. A., MacMahon, H., Van Beek, E. J. R., Yankelevitz, D., Biancardi, A. M., Bland, P. H., Brown, M. S., Engelmann, R. M., Laderach, G. E., Max, D., Pais, R. C., Qing, D. P. Y., Roberts, R. Y., Smith, A. R., Starkey, A., Batra, P., Caligiuri, P., Farooqi, A., Gladish, G. W., Jude, C. M., Munden, R. F., Petkovska, I., Quint, L. E., Schwartz, L. H., Sundaram, B., Dodd, L. E., Fenimore, C., Gur, D., Petrick, N., Freymann, J., Kirby, J., Hughes, B., Casteele, A. V., Gupte, S., Sallam, M., Heath, M. D., Kuhn, M. H., Dharaiya, E., Burns, R., Fryd, D. S., Salganicoff, M., Anand, V., Shreter, U., Vastagh, S., Croft, B. Y., Clarke, L. P. (2015). *Data From LIDC-IDRI* [Data set]. The Cancer Imaging Archive. https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX

The National Cancer Institute and Foundation for the National Institutes of Health are acknowledged for their critical role in creating the public LIDC/IDRI database.
