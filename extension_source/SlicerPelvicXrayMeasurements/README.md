# Pelvic X-ray Measurements for 3D Slicer

A scripted Slicer module for calibrated pelvic radiograph research. Place editable
landmarks, inspect fitted geometry, calculate bilateral measurements and save a
scene, coordinate CSV or annotated image.

**Research use only.** This software is a research tool, not a medical device. It is not intended for diagnosis, treatment planning or other clinical decision-making.

## Placement guide and Planning

Use the eye beside a measurement to hide or show it. A crossed-out eye marks a hidden overlay. Choose **Shortcuts** beside **User Manual** for the keyboard guide.

The right dock shows instructions and looping examples for placement. The top toolbar repeats the side, navigation and export-and-advance controls. Select **Enable Planning** near the top of the module to show the experimental controls.

**Planning is experimental. Never rely on it for surgical planning or clinical decisions.**

In **Planning**, **How It Works** explains how to prepare and verify an implant overlay. [Implant overlay guide](PelvicXrayMeasurements/Resources/implant-overlays.html)

The catalogue uses *MEDACTA Templates* (Medacta International) and *Mathys Templates* (Mathys Ltd. Bettlach), distributed with the OsiriX Team and volz.io’s *Hip Arthroplasty Templating Plugin*, version 3.6.5. [References and licence](PelvicXrayMeasurements/Resources/implant-overlays.html#sources)

The PNG and CSV identify each placed cup and stem. The CSV keeps the resection coordinates and lengths. Planning includes 794 AP implant entries, straight and stepped cuts and retained-fragment placement. Cup Center and the single-film estimate of inlay wear are available with Planning turned off. The full workflow is in [the extension manual](documentation.md#planning).

## Install the extension bundle

1. Install the Slicer version listed in the release notes.
2. Download and unzip the complete extension bundle from the project's
   [Releases page](https://github.com/kavehsame/Pelvic-X-ray-Measurements/releases).
3. In Slicer, open **Application Settings → Modules → Additional module paths**.
4. Add the **PelvicXrayMeasurements** module folder containing
   **PelvicXrayMeasurements.py**. Keep its helper and Resources folders intact.
5. Restart Slicer and open **Pelvic Xray Measurements**, under **Orthopaedics**.

This bundle includes the processed implant overlays and Smart Point Placement models. GitHub's automatically generated
source archive does not include those separately distributed assets. Developers
building from a checkout can restore both sets of assets with the repository’s build instructions.
An Extensions Manager listing is planned; direct bundle installation is available
independently of catalog approval. Do not install this source ZIP as a compiled
Extensions Manager package.

## Start measuring

Choose a radiograph, enter the annotator name and select an output folder. Place
the calibration ball when present, then the pelvic reference at teardrop level
whenever feasible. Select Left or Right. Use the manual tools or **Auto-place
points…**, inspect every landmark and read the results. Export the editable scene
alongside the CSV when you want to continue the case later.

The [user manual](documentation.md) describes every measurement, contour, shared
landmark, option and export format. Tests are included under **Testing**.

## License, credit and evidence

**Selected software checks: 118 unit tests; a full replay covering all 413 reference
CSV rows; Smart Point Placement; and live multi-guide, morphology, leg-length,
circle-visibility and shaft-contour workflows.** The selected results are available
in the source tree's [interactive test review](test_reports/current/index.html),
including its [CSV replay comparison](test_reports/current/replay/comparison_report.html).
The review records the run date, outcomes and limitations. Only one selected run
is retained in source; reports are excluded from the downloadable extension bundle.
The checks can be rerun with **Testing/Python/verify.py** using **--slicer** and
**--output**. They exercise synthetic cases rather than patient data.

Original project code uses the [Apache License 2.0](LICENSE.txt). Dependencies retain
their own terms; see [NOTICE](NOTICE.md), [credits](CREDITS.md) and
[third-party information](THIRD_PARTY.md). Please cite Kaveh Same, the repository
and the version used in research reports.

Unit tests and synthetic CSV replay verify software behavior. Independent
validation against established medical software is in progress; no completed
clinical validation or medical-device approval is claimed.
