---
name: root-painter-workflow
description: Plan, audit, run, validate, and interpret RootPainter image-segmentation projects using the bundled official repository documentation. Use for root, rhizobox, biopore, or other biological images analyzed with RootPainter, including installation checks, dataset/project structure, corrective annotation, model quality, segmentation export, length/region measurements, RhizoVision handoff, and evidence-based research summaries. Do not use it as a substitute for X-ray CT reconstruction or other non-RootPainter imaging workflows.
---

# RootPainter Workflow

Use RootPainter's client-server workflow from raw images to a defensible research summary. Base operating instructions on the cloned repository at `references/root_painter_repository`; do not invent CLI options or GUI behavior.

## Start Here

1. Read [references/official_workflow.md](references/official_workflow.md) for the complete supported workflow and exact source locations.
2. Read [references/project_artifacts_and_conclusions.md](references/project_artifacts_and_conclusions.md) before interpreting metrics or writing conclusions.
3. Check the recorded upstream version in [references/source_provenance.md](references/source_provenance.md) whenever behavior differs from the current GitHub page.

For the bundled biochar–rhizosphere review, open the
[online HTML report](https://anaxn3.github.io/root-painter-workflow/) or read
[README.md](README.md). Use the review only as an evidence-linked method
example; it does not contain a real biochar treatment experiment.

## Non-negotiable Rules

- RootPainter training and folder segmentation require a suitable GPU; a Mac with Apple Silicon is also supported according to the official README.
- The current bundled trainer declares Python `>=3.11,<3.13`. Do not attempt to run it with an unsupported interpreter.
- Use the GUI for interactive training and segmentation. Do not invent undocumented command-line flags for those operations.
- Keep datasets, projects, instructions, and generated outputs inside the configured RootPainter sync directory.
- Compare experimental groups with the same model, preprocessing, image scale, and export settings. Changing the model between groups confounds segmentation error with treatment effects.
- Treat corrective metrics as model-agreement diagnostics. Only interpret them as error estimates when all visible errors in each corrected image were annotated.
- Do not turn a segmentation metric into a biological conclusion. Biological claims require the exported trait data, an explicit comparison design, uncertainty reporting, and validation images or samples.
- Preserve the original images, annotations, model files, metrics CSVs, segmentation outputs, and composites.

## Workflow

### 1. Audit the environment

Run:

```powershell
python scripts/check_environment.py
```

Use the result to confirm Python compatibility, trainer installation, GPU availability, and the local upstream version. Follow the official installation section instead of repairing an unsupported environment ad hoc.

### 2. Audit an existing project

Run against a sync directory or one project:

```powershell
python scripts/audit_project.py --sync-dir C:\path\to\root_painter_sync
python scripts/audit_project.py --project C:\path\to\root_painter_sync\projects\my_project
```

Use the report to check dataset/project completeness, annotation and segmentation counts, models, exported metrics, measurement CSVs, and readiness for analysis. The audit is read-only unless `--json-out` is supplied.

### 3. Prepare images and project

Create the training dataset from representative images that include both foreground and background. Avoid a training set dominated by soil or by empty images. Keep a separate evaluation set that spans treatments, acquisition dates, illumination conditions, and difficult edge cases.

### 4. Train interactively

Follow RootPainter's corrective-annotation loop:

1. Annotate two clear images with foreground and background.
2. Start training.
3. Add roughly four more clear images.
4. Once the prediction is recognizably segmenting the target, switch to correcting prediction errors.
5. Track corrected metrics and inspect composites.

For a slow server, use the official recommendation of roughly 12-18 initial clear examples. Do not correct random noise merely to accelerate training.

### 5. Export and measure

After the model is acceptable:

1. Segment the full folder and place outputs in the project's results area.
2. Export corrected metrics and preserve the exported CSV and plot.
3. Extract length, count, or region measurements.
4. Convert masks for RhizoVision when diameter classes or RhizoVision traits are needed.
5. Generate composites from the final folder segmentation, not from intermediate predictions.

### 6. Analyze research measurements

Join RootPainter measurements to experimental metadata by `file_name`. Use:

```powershell
python scripts/summarize_measurements.py `
  --measurements C:\path\to\lengths.csv `
  --metadata C:\path\to\sample_metadata.csv `
  --group-column group `
  --output C:\path\to\results\root_length_summary.md
```

The helper performs descriptive summaries and, for exactly two groups, optional Welch and rank-sum tests when SciPy is available. These statistics are external post-processing, not a RootPainter feature.

### 7. Write the conclusion

Separate three claims:

- **Model claim:** supported by corrective metrics and composites.
- **Measurement claim:** supported by exported trait CSVs and correct pixel-to-physical-unit conversion.
- **Biological claim:** supported by the experimental design and group comparison, with uncertainty and limitations.

Use cautious language for observational or uncontrolled comparisons. State that segmentation-derived differences describe the sampled images and model output unless independent biological or physical validation supports broader inference.

## Reporting Package

Preserve and report:

- upstream repository URL and commit;
- RootPainter and trainer versions;
- Python, PyTorch, CUDA/MPS, and GPU details;
- dataset sampling and exclusion rules;
- model selection rationale and metrics;
- random representative composites, including failures;
- exact segmentation export and measurement settings;
- raw measurement CSV and metadata join;
- group-summary CSV/Markdown and statistical method;
- limitations of 2D segmentation and pixel-scale conversion.

## Troubleshooting

Consult `references/root_painter_repository/docs/FAQ.md` first. Common causes are sync-directory mismatch, client/server not both running, delayed Google Drive synchronization, or missing GPU support. For Windows setup, the official guide is version-specific; use it as written rather than mixing its pinned package versions with unrelated instructions.
