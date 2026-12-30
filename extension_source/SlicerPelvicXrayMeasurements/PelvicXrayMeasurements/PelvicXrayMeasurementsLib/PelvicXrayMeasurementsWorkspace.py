"""Module-scoped guidance, optional Planning and duplicate case actions in Slicer."""

import json
from pathlib import Path

import qt
import slicer

from PelvicXrayMeasurementsConstants import MeasurementKey


HELP = Path(__file__).resolve().parents[1] / "Resources" / "PlacementHelp"


class WorkspaceMixin:
    def _build_workspace(self):
        self._guide_key = self._guide_clip = self._guide_movie = None
        self._guide_map = {entry["slicer"]: entry["clips"]
                           for entry in json.loads((HELP / "tools.json").read_text()).values()}
        self._workspace_dock = self._workspace_toolbar = None
        self._workspace_active = False
        rail = self._guide_rail = qt.QWidget()
        rail.setMinimumWidth(280)
        rail.setMaximumWidth(420)
        layout = qt.QVBoxLayout(rail)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(7)
        self.guide_title = qt.QLabel("Ready")
        self.guide_title.setWordWrap(True)
        self.guide_title.setStyleSheet("font-weight: bold; font-size: 15px;")
        layout.addWidget(self.guide_title)
        layout.addWidget(self.instructions_label)
        self.guide_image = qt.QLabel()
        self.guide_image.setAlignment(qt.Qt.AlignCenter)
        self.guide_image.setStyleSheet("background: #090b0d; border-radius: 6px;")
        self.guide_image.hide()
        layout.addWidget(self.guide_image)
        self.guide_footer = qt.QWidget()
        footer = qt.QHBoxLayout(self.guide_footer)
        footer.setContentsMargins(0, 0, 0, 1)
        self.guide_mode = qt.QLabel()
        self.guide_mode.setWordWrap(True)
        footer.addWidget(self.guide_mode, 1)
        self.pause_example = qt.QPushButton("Pause")
        self.pause_example.connect("clicked(bool)", self._toggle_example)
        footer.addWidget(self.pause_example)
        self.guide_footer.hide()
        layout.addWidget(self.guide_footer)

        self.planning_scroll = qt.QScrollArea()
        self.planning_scroll.setWidgetResizable(True)
        self.planning_scroll.setFrameShape(qt.QFrame.NoFrame)
        self.planning_scroll.setMinimumHeight(130)
        self.planning_scroll.setWidget(self.planning_panel)
        layout.addWidget(self.planning_scroll, 1)
        self._rail_space = qt.QWidget()
        layout.addWidget(self._rail_space, 1)
        self.enable_planning.connect("toggled(bool)", self._toggle_planning)
        self._toggle_planning(False)

        controls = self._case_actions()
        window = slicer.util.mainWindow()
        if window is None:
            # Slicer can instantiate the module without a main window in tests.
            self.layout.insertWidget(0, controls)
            self.layout.insertWidget(1, rail)
        else:
            dock = self._workspace_dock = qt.QDockWidget("Placement guide", window)
            dock.setObjectName("PXMPlacementGuide")
            dock.setFeatures(qt.QDockWidget.NoDockWidgetFeatures)
            dock.setWidget(rail)
            dock.hide()
            window.addDockWidget(qt.Qt.RightDockWidgetArea, dock)
            toolbar = self._workspace_toolbar = qt.QToolBar("Pelvic measurements", window)
            toolbar.setObjectName("PXMCaseToolbar")
            toolbar.setMovable(False)
            toolbar.addWidget(controls)
            toolbar.hide()
            window.addToolBar(qt.Qt.TopToolBarArea, toolbar)

        # The pre- and postoperative shaft buttons deliberately share a measurement.
        # They show different examples even though they write the same MRML roles.
        for key, button in self._measurement_button_items():
            variant = "postShaftAxis" if button is self.postop_shaft_axis_button else str(key)
            button.connect("clicked(bool)", lambda _checked=False, k=variant: self._select_guide(k))
        self.auto_place_button.connect("clicked(bool)", lambda *_: self._clear_guide())

    def _case_actions(self):
        row = qt.QWidget()
        layout = qt.QHBoxLayout(row)
        layout.setContentsMargins(6, 1, 6, 1)
        layout.setSpacing(5)
        self.quick_sides = []
        for index, (text, color) in enumerate((("Left", "#345c97"), ("Right", "#935220"))):
            button = qt.QPushButton(text)
            button.setFixedWidth(66)
            button.setMinimumHeight(27)
            button.setCheckable(True)
            button.setStyleSheet("QPushButton:checked { color: white; background: " + color
                                 + "; border-radius: 4px; padding: 4px 10px; font-weight: bold; }")
            button.connect("clicked(bool)", lambda _checked, i=index: self._pick_side(i))
            self.quick_sides.append(button)
        # Keep selector indices unchanged while displaying the patient’s right on the left.
        for button in reversed(self.quick_sides):
            layout.addWidget(button)
        layout.addSpacing(9)
        self.quick_count = qt.QLabel()
        self.quick_count.setAlignment(qt.Qt.AlignCenter)
        self.quick_count.setMinimumWidth(56)
        self.quick_actions = []
        for label, source in (("‹", self.previous_image_button), ("›", self.next_image_button),
                              ("Export All / Load Next Image", self.save_all_and_next_button)):
            button = qt.QPushButton(label)
            if len(label) == 1:
                button.setFixedWidth(34)
                button.setToolTip(source.toolTip)
                button.setAccessibleName(source.toolTip)
            button.connect("clicked(bool)", lambda _checked, original=source: original.click())
            self.quick_actions.append((button, source))
            layout.addWidget(button)
            if source is self.previous_image_button:
                layout.addWidget(self.quick_count)
        return row

    def _pick_side(self, index):
        self.side_selector.setCurrentIndex(index)
        self._sync_workspace()

    def _toggle_planning(self, enabled):
        self._shortcut_focus()
        # Account for the native scrollbar and button font on each platform.
        fit = self.planning_panel.minimumSizeHint.width() + 42
        self._guide_rail.setMinimumWidth(max(346, fit) if enabled else 280)
        self.planning_scroll.setVisible(enabled)
        self._rail_space.setVisible(not enabled)
        for control in self.cut_result_controls:
            control.setVisible(enabled)
        if not enabled:
            self.reconstruction_window.hide()
            if self._guide_key in self.planning_buttons and self._guide_key != MeasurementKey.CUP_CENTER:
                self._clear_guide()
                self.instructions_label.setText("Choose a measurement for the active side.")
            self._selected_plan_kind = self._plan_drag = None
            if (self.active_placement_measurement_key in self.planning_buttons
                    and self.active_placement_measurement_key != MeasurementKey.CUP_CENTER):
                self._finish_plan_placement()
                self._clear_guide()
                self.instructions_label.setText("Choose a measurement for the active side.")
        if self._workspace_active:
            self.refresh_ui()

    def _sync_workspace(self):
        if not hasattr(self, "quick_sides"):
            return
        image = self.current_image_node()
        image_id = image.GetID() if image else None
        if getattr(self, "_guide_image_id", None) != image_id:
            self._guide_image_id = image_id
            self._clear_guide()
        for index, button in enumerate(self.quick_sides):
            button.setChecked(self.side_selector.currentIndex == index)
            button.setEnabled(self.side_selector.isEnabled())
        for button, source in self.quick_actions:
            button.setEnabled(source.isEnabled())
        self.quick_count.setText(self.image_position_label.text)
        self._refresh_clip()

    def _show_workspace(self, visible):
        self._workspace_active = visible
        self._shortcut_focus()
        for widget in (self._workspace_dock, self._workspace_toolbar):
            if widget is not None:
                widget.setVisible(visible)
        if not visible:
            self._clear_guide()

    def _remove_workspace(self):
        if not hasattr(self, "_workspace_dock"):
            return
        self._show_workspace(False)
        window = slicer.util.mainWindow()
        if window and self._workspace_dock is not None:
            window.removeDockWidget(self._workspace_dock)
            window.removeToolBar(self._workspace_toolbar)
            self._workspace_dock.deleteLater()
            self._workspace_toolbar.deleteLater()
            self._workspace_dock = self._workspace_toolbar = None

    def _select_guide(self, key):
        self._guide_key = str(key)
        button = (self.postop_shaft_axis_button if key == "postShaftAxis"
                  else self.measurement_buttons.get(key))
        self.guide_title.setText(button.text if button else "Placement guide")
        self._refresh_clip()

    def _clear_guide(self):
        self._guide_key = None
        self.guide_title.setText("Ready")
        self._refresh_clip()

    def _refresh_clip(self):
        key = self._guide_key
        mode, description = "default", "Example"
        if key in ("neckAxis", "implantNeckAxis"):
            prefix = "neck_axis" if key == "neckAxis" else "implant_neck_axis"
            single = getattr(self, prefix + "_use_single_guide_check").isChecked()
            locked = getattr(self, prefix + "_lock_to_center_check").isChecked()
            mode = ("single" if single else "two") + ("_locked" if locked else "_free")
            description = ("One guide" if single else "Two guides") + " · Centre lock " + ("on" if locked else "off")
        name = self._guide_map.get(key, {}).get(mode)
        if name == self._guide_clip:
            return
        if self._guide_movie is not None:
            self._guide_movie.stop()
            self.guide_image.clear()
            self._guide_movie.deleteLater()
            self._guide_movie = None
        self._guide_clip = name
        self.guide_image.hide()
        self.guide_footer.hide()
        if not name:
            return
        movie = qt.QMovie(str(HELP / (name + ".gif")))
        if not movie.isValid():
            movie.deleteLater()
            return
        self._guide_movie = movie
        self.guide_mode.setText(description)
        self.pause_example.setText("Pause")
        self.guide_image.setMovie(movie)
        self.guide_image.show()
        self.guide_footer.show()
        movie.start()

    def _toggle_example(self, _checked=False):
        if self._guide_movie:
            pause = self.pause_example.text == "Pause"
            self._guide_movie.setPaused(pause)
            self.pause_example.setText("Play" if pause else "Pause")
