# Pelvic X-ray Measurements

Editable pelvic radiograph measurements for research, available as a **3D Slicer
extension** and a **web application**. Place and refine landmarks, inspect the
geometry behind each measurement and export coordinates, results and annotated images.

**Research use only. This software is not a medical device.** It is not intended
for diagnosis, treatment planning or other clinical decision-making.

[Open the web app](https://kavehsame.github.io/Pelvic-X-ray-Measurements/app/)
· [Download the Slicer extension](https://github.com/kavehsame/Pelvic-X-ray-Measurements/releases/latest)
· [User manuals](docs/README.md)
· [Software checks](https://kavehsame.github.io/Pelvic-X-ray-Measurements/tests/)

[What changed in 1.8.4](docs/releases/v1.8.4.md)

## Placement guide and optional Planning

Select a measurement to see the next step on the right, with a looping example where available. The upper toolbar includes side selection, case navigation and **Export All / Load Next Image**. Fit the implant head before using either post-operative offset. The guide through its centre appears automatically and remains editable.

To enable **Planning**, tick the box before **Start** on the web or near the top of the Slicer module. The controls appear below the guide. **Planning is experimental. Never rely on it for surgical planning or clinical decisions.**

In **Planning**, **How It Works** explains how to prepare and verify an implant overlay. [Implant overlay guide](docs/implant-overlays.html)

The catalogue uses *MEDACTA Templates* (Medacta International) and *Mathys Templates* (Mathys Ltd. Bettlach), distributed with the OsiriX Team and volz.io’s *Hip Arthroplasty Templating Plugin*, version 3.6.5. [References and licence](docs/implant-overlays.html#sources)

Both editions include 794 AP implant entries from 51 families. Place and rotate a cup or stem, position the retained bone fragment after a straight or stepped cut, or import your own outline pack. The PNG and CSV identify each placed implant by side, component, family and size. The CSV also preserves its ID and the cut coordinates and lengths. The post-op tools can estimate inlay wear on one radiograph from the distance between the fitted head and cup-shell centres.

## Choose an edition

| | Web application | 3D Slicer extension |
| --- | --- | --- |
| Start | Open the website and select **Start** | Add the module to an existing Slicer installation |
| Processing | Runs in the browser on the user's device | Runs in the user's Slicer session |
| Best suited to | A focused, single-radiograph workspace without installation | Work involving Slicer scenes and its imaging tools |
| Export | CSV, annotated PNG and MRB scene | CSV, annotated PNG, MRB scene and optional sampled contour coordinates |
| Guide | [Web manual](docs/web-manual.md) | [Slicer manual](extension_source/SlicerPelvicXrayMeasurements/documentation.md) |

Both editions use editable landmarks and the same measurement definitions. The web
app uses a browser runtime and does not require Slicer, Python or an application
server on the user's computer. Chrome or Edge provides the most convenient folder
export workflow. See [privacy and file handling](docs/privacy.md).

Use the eye beside a measurement to hide or show it. A crossed-out eye marks a hidden overlay. Choose **Shortcuts** beside **User Manual** for the keyboard guide.

## Start a case

1. Open a radiograph, enter an annotator name and choose an output folder.
2. Place the calibration ball when one is available and place the pelvic reference
   at teardrop level whenever feasible.
3. Select the anatomical side. **Right** is on screen left and **Left** is on screen right. Fit the native or implant head, then place the
   measurements manually or use **Auto-place points…**.
4. Inspect and adjust every landmark. Read the results and export the case.

Tools cover native and implant head fitting, shaft and neck axes, acetabular angles,
offsets, leg-length discrepancy, femoral morphology, cup opening geometry, pelvic
and shaft contours, labelled points and custom lines and angles. Shared landmarks
reduce repeated placement while remaining editable. Automatic placement is a
starting estimate, not an anatomical assessment.

## Install in Slicer

Use the **Slicer_extension.zip** bundle for the version you want to test.
Extract it and keep the complete folder together. In Slicer, add the inner
**PelvicXrayMeasurements** folder containing **PelvicXrayMeasurements.py** through
**Application Settings → Modules → Additional module paths**, then restart Slicer.
The module is under **Orthopaedics**.

This ZIP is a complete scripted-module bundle, not an Extensions Manager installer.
It includes the Smart Point Placement models and the processed implant catalogue. GitHub's automatically generated
source archives omit these separately versioned assets. An Extensions Manager
listing requires a separate Slicer catalogue submission; it is not claimed here.
See [installation and downloads](docs/installation.md).

## Tests and evidence

**Selected release checks are available as an [interactive review](https://kavehsame.github.io/Pelvic-X-ray-Measurements/tests/).**
The source retains one selected run for each edition:

- [Slicer unit tests and full CSV replay](extension_source/SlicerPelvicXrayMeasurements/test_reports/current/index.html).
- [Web unit tests and Chrome workflow replay](web/test_reports/current/index.html).

The release check covers 118 Slicer unit tests, 79 web unit tests, all 413 rows of
the native synthetic CSV replay, 19 Chrome workflow groups and 11 component-download
scenarios. The presentation checks cover implant and fragment placement, implant captions on the exported PNG, inlay wear and the offline implant guide. A separate cross-edition replay checks Planning landmarks, template vertices and measurements after reordering a CSV.
The web measurement replay compares 58 measurements and 81 numeric values with a fixed reference.
Interactive checks include multi-guide placement, shaft morphology, four shaft
contours, shared landmarks, Smart Point Placement, custom shortcuts, side selection during navigation, overlay visibility, export and resume after replacing a saved scene.

These tests establish software behaviour on the tested configuration, not clinical
accuracy. A validation study is being performed to compare the tool with established
medical software. See [testing methods and limitations](docs/testing.md). Generated results
are excluded from the downloadable extension and web bundles. Source HTML reports
can be opened locally after downloading the repository.

## Repository layout

```text
.github/                 Automated checks, website deployment and issue templates
docs/                    Manuals, release notes and contributor guidance
extension_source/        Complete Slicer extension, its resources and tests
web/                     Browser measurement core, interface, assets and tests
scripts/                 Shared build, asset, test and packaging commands
```

Runtime dependencies, model weights and generated builds are excluded from Git.
Pinned downloads and checksums make them reproducible build inputs. Finished
bundles and models are distributed through GitHub Releases. The website is deployed
through GitHub Pages. [Development and release instructions](docs/development.md)
explain how both editions are updated and checked together.

**For AI agents and maintainers:** start with [AGENTS.md](AGENTS.md) and the
[technical handover](docs/agent-handover.md). They cover the architecture,
coordinate conventions, measurement rules, tests, assets and release process.

## Credits and licence

**Developed by:** Kaveh Same, MD, MPH, PhD Candidate, Michael Ogon Laboratory for
Orthopedic Research, Orthopedic Hospital Speising, Vienna, Austria.

**In collaboration with:** ImageBiopsy Lab GmbH, Vienna, Austria.

**Code backbone created by:** Codex, OpenAI, California, USA.

Original project code and project artwork use the [Apache License 2.0](LICENSE.txt).
The aggregate Smart Point Placement models use the same licence. Dependencies
retain their own terms; see [third-party notices](THIRD_PARTY.md) and [NOTICE.md](NOTICE.md).
Please cite Kaveh Same, the repository and the software version in research reports.
The [citation file](CITATION.cff) provides structured citation metadata.

[Contributing](CONTRIBUTING.md) · [Support](SUPPORT.md) · [Security](SECURITY.md)
