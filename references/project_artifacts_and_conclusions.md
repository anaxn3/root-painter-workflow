# RootPainter Artifacts and Research Conclusions

## Published Method Evidence

The RootPainter method paper evaluated corrective annotation on three visually
different tasks: chicory root-length extraction from soil, biopore counting,
and root-nodule counting. Its reported findings are:

- five of six corrective-annotation models trained within two hours produced
  measurements strongly correlated with manual measurements;
- greater annotation duration was significantly correlated with model accuracy;
- high-accuracy models were obtained across the three datasets without
  dataset-specific programming or hyperparameter tuning;
- the authors concluded that many datasets can be annotated, trained, and
  processed within one day.

These results support RootPainter as an interactive, transferable segmentation
workflow. They do not guarantee equivalent accuracy on another camera, soil,
root density, image scale, treatment appearance, or biological object.

Reference: Smith et al. (2022), *New Phytologist*,
`https://doi.org/10.1111/nph.18387`.

## Evidence Hierarchy

Keep these layers separate:

1. **Segmentation evidence** - corrective metrics and visual composites.
2. **Measurement evidence** - exported length/count/region CSVs.
3. **Experimental evidence** - treatment assignment, replicates, metadata, and independent validation.
4. **Inference** - cautious conclusion about the sampled experiment, not an automatic biological law.

## Artifact Contract

Expected project artifacts:

```text
projects/<project>/
|-- <project>.seg_proj
|-- annotations/train/*.png
|-- annotations/val/*.png
|-- segmentations/*.png
|-- models/*.pkl or *.pth
|-- messages/
|-- logs/
|-- metrics/*metrics.csv
`-- results/                 # user-selected output location
```

RootPainter's trainer also writes date-stamped training CSVs under `logs/`, such as `*_train.csv`, `*_cur_val.csv`, and `*_prev_val.csv`. Do not confuse these training logs with the client's corrective metrics export.

## Model-Quality Conclusion

Report:

- number and selection rule for corrected images;
- median and range of Dice/F1, precision, recall, and signed area error;
- number of foreground/background pixels or annotations supporting the estimate;
- representative successes and failures;
- model name and seed/initialization when available.

Do not assert that high Dice guarantees correct biological measurement. Thin roots, disconnected roots, occluded roots, low contrast, and treatment-dependent appearance can produce high pixel accuracy while materially biasing length or branching.

Do not compare group traits using different models. If multiple models are compared, preserve model-specific outputs and model-specific quality summaries.

## Measurement Conclusion

For each measurement CSV, record:

- source segmentation folder;
- model file or model name;
- file count and exclusions;
- measurement type and units;
- pixel size and anisotropy;
- image cropping/resizing or tile settings;
- join key used to attach treatment metadata.

The built-in length extractor reports skeleton pixels. A physical length is:

```text
physical root length = length_pixels * pixel_size
```

This is valid only under the same scale assumptions used for the source and segmentation. If images were resized non-uniformly or tiled, derive the scale from the actual processed images rather than the original capture.

## Group-Comparison Handoff

`scripts/summarize_measurements.py` expects a measurements CSV and optional metadata with a filename key and one grouping column. A minimal metadata schema is:

```csv
file_name,group,sample_id
root_control_01.jpg,control,C01
root_biochar_01.jpg,biochar,B01
```

The script reports sample counts and descriptive summaries. With exactly two groups and at least two observations per group, it can compute Welch's t-test and the Mann-Whitney U test when SciPy is available. This post-processing is not implemented by RootPainter.

Choose the confirmatory test from the experimental design before inspecting outcomes. Do not select among tests based on which result is significant. Account for pseudoreplication: multiple roots or images from one plant or plot are not independent field observations.

## Allowed Conclusion Patterns

Use wording such as:

- "Across the sampled images, the corrected model achieved a median Dice of X, with ..."
- "Using model M and the same segmentation/export settings, the analyzed images in treatment A had a median root length of X, compared with Y in treatment B."
- "The estimated group difference was X (95% CI ...); a rank-sum test gave p=..., but images from the same plant were not independent."
- "The image-derived pattern is consistent with ..., but this dataset cannot isolate the causal mechanism."
- "No claim beyond this image set is made because the model was not validated on an independent acquisition batch."

## Conclusions to Avoid

- "Biochar increased root length by X%" from segmentation metrics alone.
- "The model is 95% accurate, so each plant measurement is 95% correct."
- "The treatment caused a change" when treatments were not randomized or images were pseudoreplicated.
- "The method is transferable" without an independent dataset or acquisition batch.
- "Root length in micrometres" without an explicit pixel size and scale check.

## Minimum Analysis-Ready Checklist

- Corrected model metrics exported.
- Final composites inspected for representative and failure cases.
- Full-folder segmentation complete.
- Measurement CSV tied to the model/output folder.
- Experimental metadata joined by filename.
- Duplicate file names and missing joins checked.
- Pixel scale and units documented.
- Biological replicate structure preserved.
- Statistical method chosen before outcome inspection.
- Raw and summarized data retained.
