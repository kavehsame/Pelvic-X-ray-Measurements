# Changelog

## 1.8.4

- Keep the selected anatomical side when moving between images, including after export.
- Open **Shortcuts → Custom tools** to assign or clear keys. The ten built-in shortcuts stay locked.
- Disconnect the Slicer Planning display before removing the old scene during image changes.

## 1.8.3

- Use the eye beside a measurement to hide or show its overlay. Both Femoral Shaft Axis rows now show the same state.
- Open **Shortcuts** beside **User Manual** to see the ten keyboard shortcuts. **S** exports the current case. **Shift+S** exports and advances.
- The web app reopens replaced scenes during case navigation.
- Slicer opens the bundled manual directly from the module.

## 1.8.2

- Show placement instructions and looping examples on the right. Neck examples follow the selected guide count and centre lock.
- Require the implant head centre for both post-operative offsets. Place the head guide automatically and keep it editable.
- Make Planning optional. Add side selection, image navigation and export with advance to the top bar.
- Show **Right** on screen left and **Left** on screen right, matching an AP radiograph. The active-side indicator moves with the selection.
- Open AP Reconstruction beside the radiograph. Use catalogue guides when available and optionally mark replacements.
- Align templates with native landmarks and adjust selected implants with the keyboard.
- Compare native and simulated AP geometry and preview reduction of the retained fragment.
- Show and export the distance from the native lesser trochanter tip to each medial cut endpoint.
- Show the published CPAH type I–IX from the native lateral centre-edge and neck–shaft angles.

## 1.8.1

- Export the side, component, family and catalogue size of every placed implant on the annotated PNG. The CSV also records the template ID.
- Keep straight and stepped resection landmarks and lengths in the CSV and remove the cut-length rows from the results panel and PNG summary.
- Recover implant labels from the catalogue for 1.8.0 CSVs and retain the labels when reopening a new CSV without its session pack.

## 1.8.0

- Add automatic retained-bone selection, manual border tracing, rotation handles for fragments and implants, and local session overlay packs.
- Add straight and stepped femoral neck cuts, a movable bone fragment and 794 calibrated AP implant templates.
- Add an independent cup-shell circle and a single-film estimate of inlay wear.
- Restore editable annotations by their recorded names and point indices when reading earlier or reordered PXM CSVs.

## 1.7.1

- Use the arrow cursor in the web viewer and show the hand only while dragging to pan.
- Highlight landmarks within reach, allow clicks to cycle through overlapping landmarks and keep the chosen landmark selected throughout a drag.
- Display source pixels without smoothing at high magnification, including during panning.
- Add **Go to image** directly below the filename and count in the web case list.

## 1.7.0

- Render exported annotations and text at a useful resolution for small source images while the radiograph fills the frame.
- Centre the web PNG measurement summary at the bottom.
- Add bilateral Anterior Acetabular Wall and Posterior Acetabular Wall contours, with distinct colours and complete coordinate export.
- Preview the curve towards the pointer during web contour placement.
- Enlarge morphology-index help to fit the screen.
- Add a technical agent handover and extend synthetic replay and presentation checks.

## 1.6.1

- Smaller JSON component transfers, verified caching, interrupted-download reuse and transient retries for web startup.
- Clear download errors with details for IT support and a restricted-network notice on the landing page.
- Existing measurement, annotation and export behaviour retained; matching Slicer version label.

## 1.6.0

- Slicer extension and browser-based web application with dedicated manuals.
- Editable native and implant measurements, shared-landmark placement, custom
  points, lines and angles, pelvic contours and four femoral-shaft contours.
- Smart Point Placement with selectable feature groups and editable suggestions.
- CCR defined as B/A, with the project morphology schematic and study citation.
- Local CSV, image and scene exports, annotator names, comments and case resume.
- Live web measurement updates, panning during placement, Shift-drag window
  adjustment and verified reuse of the browser's cached software package.
- Corrected CSV restoration of curve interpolation, neck-axis settings, calibration
  and visibility; a newer CSV takes precedence over an older scene in the same export.
- Corrected NIfTI spacing when a valid sform differs from the header's pixdim values.
- Updated unit tests, full measurement replay and interactive workflow checks.

The edition-specific manuals retain their earlier development history. This log
describes the combined publication version; it does not imply that every feature
was introduced at the same time.
