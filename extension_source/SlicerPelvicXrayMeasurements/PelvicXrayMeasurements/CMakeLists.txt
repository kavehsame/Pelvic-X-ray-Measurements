set(MODULE_NAME PelvicXrayMeasurements)

set(MODULE_PYTHON_SCRIPTS
  ${MODULE_NAME}.py
  PelvicXrayMeasurementsLib/__init__.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsWorkspace.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsControls.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsCalculations.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsAutoPlacement.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsCSVImport.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsCaseExport.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsCaseWorkflow.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsConstants.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsFormatting.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsGeometry.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsImageExport.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsNodeSpecs.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsPlanning.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsPlanInteraction.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsTemplateDisplay.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsResults.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsSavedCSV.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsScene.py
  PelvicXrayMeasurementsLib/PelvicXrayMeasurementsWorkflow.py
)

set(MODULE_PYTHON_RESOURCES
  Resources/PlacementHelp/acetabular_offset.gif
  Resources/PlacementHelp/acetabular_offset_tha.gif
  Resources/PlacementHelp/calibration_ball.gif
  Resources/PlacementHelp/cup_center.gif
  Resources/PlacementHelp/ellipse.gif
  Resources/PlacementHelp/extrusion.gif
  Resources/PlacementHelp/femoral_offset.gif
  Resources/PlacementHelp/femoral_offset_tha.gif
  Resources/PlacementHelp/femur_head.gif
  Resources/PlacementHelp/implant_head.gif
  Resources/PlacementHelp/implant_neck_free.gif
  Resources/PlacementHelp/implant_neck_locked.gif
  Resources/PlacementHelp/implant_neck_single.gif
  Resources/PlacementHelp/implant_neck_single_locked.gif
  Resources/PlacementHelp/inclination.gif
  Resources/PlacementHelp/lce.gif
  Resources/PlacementHelp/leg_length.gif
  Resources/PlacementHelp/morphology.gif
  Resources/PlacementHelp/neck_free.gif
  Resources/PlacementHelp/neck_locked.gif
  Resources/PlacementHelp/neck_single.gif
  Resources/PlacementHelp/neck_single_free.gif
  Resources/PlacementHelp/reference_line.gif
  Resources/PlacementHelp/shaft_axis.gif
  Resources/PlacementHelp/shaft_axis_tha.gif
  Resources/PlacementHelp/sharp.gif
  Resources/PlacementHelp/stem_alignment.gif
  Resources/PlacementHelp/tonnis.gif
  Resources/PlacementHelp/tools.json
  Resources/shortcuts.json
  Resources/tool-shortcuts.json
  Resources/Icons/eye.svg
  Resources/Icons/eye-off.svg
  Resources/Icons/${MODULE_NAME}.svg
  Resources/Icons/${MODULE_NAME}.png
  Resources/morphology_parameters_pothong_2023.png
  Resources/implant-overlays.html
  Resources/planning_templates.json
  Resources/planning_landmarks.json
  Resources/planning_artwork.zip
  Resources/AutoPlacement/auto_point_model.json
  Resources/AutoPlacement/auto_point_image_model.npz
)

slicerMacroBuildScriptedModule(
  NAME ${MODULE_NAME}
  SCRIPTS ${MODULE_PYTHON_SCRIPTS}
  RESOURCES ${MODULE_PYTHON_RESOURCES}
)
