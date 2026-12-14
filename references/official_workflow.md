# Official RootPainter Workflow

This is a task-oriented index of the cloned upstream documentation and source code. The authoritative copy is under `references/root_painter_repository`.

## Primary Sources

- Main installation and supported architecture: `root_painter_repository/README.md`
- Concise raw-data-to-measurements guide: `root_painter_repository/docs/mini_guide.md`
- Troubleshooting: `root_painter_repository/docs/FAQ.md`
- Worked chest X-ray example: `root_painter_repository/docs/cxr_lung_tutorial.md`
- Windows trainer setup: `root_painter_repository/docs/windows_11_trainer_install.md`
- Client source: `root_painter_repository/painter/src/main/python`
- Trainer source: `root_painter_repository/trainer/src`

## Supported Runtime

The README describes a GUI client plus a training/segmentation server:

```powershell
pip install root-painter-trainer
start-trainer
```

The server creates and watches the sync directory. Its required top-level folders are:

```text
root_painter_sync/
|-- datasets/
|-- projects/
|-- instructions/
|-- executed_instructions/
`-- failed_instructions/
```

For current trainer source, `trainer/pyproject.toml` declares Python `>=3.11,<3.13`, PyTorch, torchvision, scikit-image, SciPy, NumPy, Pillow, and imagecodecs. The README says a suitable NVIDIA GPU or Apple Silicon machine is needed for training and segmentation.

The Windows 11 document gives a concrete older pinned recipe: Python 3.11.9, CUDA 12.4 wheels, `root-painter-trainer==0.2.27.5`, then `start-trainer`. Treat that file as a version-specific troubleshooting recipe; do not assume its pins equal the current source version.

## Dataset Creation

From the RootPainter client:

1. Select **Create training dataset**.
2. Choose a source image directory.
3. Select all images or a random sample.
4. Set the maximum tiles per image.
5. Set the target width and height.
6. Name and create the dataset.

The official mini guide gives a reproducible starting example:

- sample from 1000 images;
- target size 750 pixels;
- one tile per image.

The source permits `png`, `jpg`, `jpeg`, `tif`, and `tiff` images. Dataset names and source filenames must be unique. Generated dataset files are stored in the sync directory under `datasets/<dataset_name>`.

## Project Creation

Create a project that references the RootPainter dataset. Choose either random initial weights or an existing model. Source creates:

```text
projects/<project_name>/
|-- <project_name>.seg_proj
|-- annotations/
|   |-- train/
|   `-- val/
|-- segmentations/
|-- models/
|-- messages/
`-- logs/
```

The project JSON stores the project name, relative dataset path, original model, project location, and shuffled image filenames.

## Annotation and Interactive Training

Use red/foreground for the target and green/background for non-target. Leave ambiguous regions undefined.

The official mini guide's sequence is:

1. Annotate two clear images containing both foreground and background.
2. Start training from the network menu.
3. Annotate four additional clear images.
4. On image seven, begin correcting model errors.
5. Correct false negatives with foreground and false positives with background.
6. Use a larger background brush and a smaller foreground brush.
7. On slow servers or connections, use 12-18 clear examples before corrective annotation and set pre-segment to 1, later increasing toward 5-10 if useful.

Do not annotate images without the target. Do not select more than roughly 10 times more soil/background than target/foreground. Avoid foreground strokes on soil and background strokes on roots because these annotation errors are especially harmful.

Training messages report epochs without progress. The FAQ states that stopping around 60 epochs is not mandatory; use segmentation quality and corrected metrics to decide when the model is sufficient.

## Corrective Metrics

The client computes metrics from the initial model prediction and the corrected segmentation:

- `accuracy`
- `tp`, `tn`, `fp`, `fn`
- `precision`
- `recall`
- `f1`, which is also the Dice coefficient
- `annot_fg`, `annot_bg`
- `area_true`, `area_pred`, `area_error`
- optional interaction duration and click counts

Export metrics from the client's extras menu. Exported files are written under:

```text
projects/<project_name>/metrics/<timestamp>_metrics.csv
```

Metrics are trustworthy error estimates only if correcting approximately all visible error in each image. The FAQ says a running mean Dice above 0.8 can be reported for root examples, but a universal acceptable threshold cannot be chosen without considering effect size, sample number, variance, and the downstream trait.

## Folder Segmentation

After training:

1. Open **Segment folder** from the network menu.
2. Select the full image directory.
3. Select one or more models.
4. Choose output format.
5. Write results into a clearly named project results folder.
6. Wait for all images listed in the official progress dialog.

Multiple models can be ensembled into one prediction per image or run in batch into model-specific output folders. Use a descriptive model-specific output folder for research auditability.

## Measurements

### Length

**Measurements > Extract length** exports:

```csv
file_name,length_pixels
```

The implementation skeletonizes the foreground blue channel and counts skeleton pixels. Convert to physical length only when pixel size is known and isotropic in the analyzed plane.

### Count

**Measurements > Extract count** exports:

```csv
file_name,count
```

Count is the number of connected foreground components.

### Region properties

**Measurements > Extract region properties** exports per connected region:

```csv
file_name,x,y,diameter,area,perimeter,eccentricity
```

Eccentricity can be disabled for images larger than 5000 by 5000 pixels because the official source warns that its calculation may crash RootPainter in that case.

## RhizoVision Handoff

RootPainter's default segmentation stores foreground in the PNG blue channel. The official **Convert segmentations for RhizoVision Explorer** operation inverts the blue-channel foreground to a RhizoVision-compatible mask:

```text
foreground = (blue_channel == 0)
```

Convert the final folder segmentation rather than an intermediate interactive segmentation.

## Composites and Reporting

Use **Extract composites** to overlay the final folder segmentation on the original image. Generate random composites, inspect failures, and export the metrics plot to supplement the methods and results. Preserve the plot and representative composites with the analysis package.

## If Training or Segmentation Does Not Load

Check, in order:

1. Both client and trainer are running.
2. The client's sync directory is correct.
3. The client and trainer use the same sync directory.
4. Segmentation instruction files are being written to `instructions/`.
5. The server is reading those instructions and producing outputs.
6. For cloud sync, Google Drive is fully synchronized; mirror mode is safer than stream mode.
7. The server reports GPU available and a positive batch size.

Consult the full FAQ before making changes because many apparent bugs are synchronization or configuration failures.
