"""Module-scoped keyboard actions, user guides and overlay visibility controls."""

import json
from pathlib import Path

import qt
import slicer


MODULE = Path(__file__).resolve().parents[1]
RESOURCES = MODULE / "Resources"
FOCUS_SIGNAL = "focusChanged(QWidget*,QWidget*)"


class ControlsMixin:
    def _build_guides(self):
        self._keys = json.loads((RESOURCES / "shortcuts.json").read_text(encoding="utf-8"))
        self._shortcuts = []
        self._plan_escape = None
        self._guide_dialog = None
        self._eye_icons = {}
        row = qt.QHBoxLayout()
        self.manual_button = qt.QPushButton("User Manual")
        self.shortcuts_button = qt.QPushButton("Shortcuts")
        for button, callback in ((self.manual_button, self._open_manual),
                                 (self.shortcuts_button, self._open_shortcuts)):
            row.addWidget(button, 1)
            button.connect("clicked()", callback)
        self.layout.addLayout(row)

    def _guide_window(self, title, width, height):
        dialog = qt.QDialog(slicer.util.mainWindow())
        dialog.setWindowTitle(title)
        dialog.setAttribute(qt.Qt.WA_DeleteOnClose)
        dialog.resize(width, height)
        self._guide_dialog = dialog
        dialog.connect("finished(int)", self._guide_closed)
        return dialog, qt.QVBoxLayout(dialog)

    def _guide_closed(self, _result):
        self._guide_dialog = None

    @staticmethod
    def _open_guide(dialog, layout):
        buttons = qt.QDialogButtonBox(qt.QDialogButtonBox.Close)
        buttons.connect("rejected()", dialog.reject)
        layout.addWidget(buttons)
        dialog.open()

    def _open_manual(self):
        # The source download and Extensions Manager have different layouts.
        paths = (MODULE.parent / "documentation.md",
                 MODULE / "PelvicXrayMeasurementsVerification" / "documentation.md")
        manual = next((path for path in paths if path.is_file()), None)
        if not manual:
            self._warn("The user manual is missing from this installation.")
            return
        dialog, layout = self._guide_window("User Manual", 780, 660)
        page = qt.QTextBrowser()
        page.setSearchPaths([str(manual.parent)])
        page.setOpenLinks(False)
        page.connect("anchorClicked(QUrl)", lambda url: self._manual_link(page, manual.parent, url))
        page.setMarkdown(manual.read_text(encoding="utf-8"))
        layout.addWidget(page)
        self._open_guide(dialog, layout)

    @staticmethod
    def _manual_link(page, folder, url):
        if url.fragment() and not url.path():
            page.scrollToAnchor(url.fragment())
        elif url.scheme() in ("http", "https"):
            qt.QDesktopServices.openUrl(url)
        elif url.path() in ("NOTICE.md", "THIRD_PARTY.md", "PelvicXrayMeasurements/Resources/implant-overlays.html"):
            qt.QDesktopServices.openUrl(qt.QUrl.fromLocalFile(str(folder / url.path())))

    def _open_shortcuts(self):
        dialog, layout = self._guide_window("Keyboard shortcuts", 435, 458)
        layout.setContentsMargins(18, 12, 18, 12)
        for group, rows in self._keys.items():
            layout.addWidget(qt.QLabel(f"<b>{group}</b>"))
            grid = qt.QGridLayout()
            for index, (key, _, label) in enumerate(rows):
                grid.addWidget(qt.QLabel(label), index, 0)
                caption = {"Left": "←", "Right": "→"}.get(key, key.replace("+", " + "))
                cap = qt.QLabel(caption)
                cap.setAlignment(qt.Qt.AlignCenter)
                cap.setStyleSheet("padding: 2px 8px; border: 1px solid palette(mid); "
                                  "border-bottom-width: 2px; border-radius: 4px; background: palette(button);")
                grid.addWidget(cap, index, 1)
            grid.setColumnStretch(0, 1)
            layout.addLayout(grid)
        note = "Shortcuts pause while you type, choose an option or use a dialog. Each key works like its button."
        if self.enable_planning.checked:
            note += " With an implant selected in the image, the arrows move it. Press Esc to release it before changing images."
        hint = qt.QLabel(note)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self._open_guide(dialog, layout)

    def _visibility_button(self, key, button):
        eye = qt.QToolButton()
        eye.setAutoRaise(True)
        eye.setCheckable(True)
        eye.setFixedSize(34, 30)
        eye.setIconSize(qt.QSize(21, 21))
        eye.setAccessibleName(button.text + " visibility")
        eye.setProperty("measurementLabel", button.text)
        color = eye.palette.color(qt.QPalette.ButtonText).name()
        if color not in self._eye_icons:
            icon = qt.QIcon()
            for file, state in (("eye.svg", qt.QIcon.Off), ("eye-off.svg", qt.QIcon.On)):
                svg = (RESOURCES / "Icons" / file).read_text(encoding="utf-8")
                pixmap = qt.QPixmap()
                if not pixmap.loadFromData(svg.replace("currentColor", color).encode("utf-8"), "SVG"):
                    raise ValueError(f"Unable to load {file}")
                icon.addPixmap(pixmap, qt.QIcon.Normal, state)
            self._eye_icons[color] = icon
        eye.setIcon(self._eye_icons[color])
        eye.connect("toggled(bool)", lambda hidden: self.on_measurement_visibility_toggled(key, hidden))
        self.measurement_visibility_checks.setdefault(key, []).append(eye)
        return eye

    def _install_shortcuts(self):
        window = slicer.util.mainWindow()
        if window is None:
            return
        self._key_actions = {
            "case-prev": self.previous_image_button, "case-next": self.next_image_button,
            "export-all": self.save_all_button, "top-export": self.save_all_and_next_button,
            "tool-calibration": self.calibration_button, "tool-reference": self.reference_line_button,
            "tool-femur_head": self.femur_head_button, "tool-implant_head": self.implant_head_center_button,
            "auto-place": self.auto_place_button, "fit": None,
        }
        for rows in self._keys.values():
            for key, action, _ in rows:
                shortcut = qt.QShortcut(qt.QKeySequence(key), window)
                shortcut.setAutoRepeat(False)
                shortcut.setEnabled(False)
                shortcut.connect("activated()", lambda name=action: self._run_shortcut(name))
                self._shortcuts.append(shortcut)
        self._plan_escape = qt.QShortcut(qt.QKeySequence("Esc"), window)
        self._plan_escape.setEnabled(False)
        self._plan_escape.setAutoRepeat(False)
        self._plan_escape.connect("activated()", self._release_implant)
        slicer.app.connect(FOCUS_SIGNAL, self._shortcut_focus)

    def _remove_shortcuts(self):
        if self._guide_dialog:
            self._guide_dialog.close()
        if self._shortcuts:
            slicer.app.disconnect(FOCUS_SIGNAL, self._shortcut_focus)
            self._plan_escape.setEnabled(False)
            self._plan_escape.deleteLater()
            self._plan_escape = None
        for shortcut in self._shortcuts:
            shortcut.setEnabled(False)
            shortcut.deleteLater()
        self._shortcuts = []

    def _shortcut_focus(self, _old=None, _new=None):
        # Disable the QShortcuts themselves so arrows and text still reach editors.
        active = self._workspace_active and self._shortcut_context()
        for shortcut in self._shortcuts:
            shortcut.setEnabled(active)
        self._sync_plan_escape()

    def _sync_plan_escape(self):
        # Leave Escape to Slicer during placement and whenever no implant is selected.
        if self._plan_escape is not None:
            plan = getattr(self, "_plan_view", None)
            selected = getattr(self, "_selected_plan_kind", None)
            self._plan_escape.setEnabled(bool(
                self._workspace_active and plan and plan[2].GetVisibility()
                and selected in ("cup", "stem") and not self.active_placement_measurement_key
                and self._shortcut_context()
            ))

    def _release_implant(self):
        if not getattr(self, "_plan_view", None) or getattr(self, "_plan_drag", None):
            return
        self._selected_plan_kind = None
        self._draw_rotation_handle()
        self._plan_view[0].Render()

    @staticmethod
    def _shortcut_context():
        focus = qt.QApplication.focusWidget()
        while focus is not None:
            if any(focus.inherits(kind) for kind in (
                "QLineEdit", "QAbstractSpinBox", "QTextEdit", "QPlainTextEdit", "QComboBox",
                "QAbstractSlider", "QAbstractItemView", "QKeySequenceEdit", "QMenu",
            )):
                return False
            if focus.isWindow():
                return focus == slicer.util.mainWindow()
            focus = focus.parentWidget()
        return True

    def _run_shortcut(self, action):
        if (not self._workspace_active or not self._shortcut_context() or self.case_transition_in_progress
                or self.external_scene_load_in_progress or qt.QApplication.activeModalWidget()
                or qt.QApplication.activePopupWidget() or qt.QApplication.mouseButtons()
                or getattr(self, "_plan_drag", None)):
            return
        if action == "fit":
            view = self._red_slice_widget()
            if view and self.current_image_node():
                view.sliceLogic().FitSliceToAll()
            return
        if action in ("case-prev", "case-next") and not self.active_placement_measurement_key:
            selected = getattr(self, "_selected_plan_kind", None)
            view = self._red_slice_widget()
            focus = qt.QApplication.focusWidget()
            if (selected in ("cup", "stem") and view and focus and view.isAncestorOf(focus)
                    and self._plan_edit("nudge", selected, "Left" if action == "case-prev" else "Right")):
                return
        button = self._key_actions[action]
        if button.isEnabled():
            button.click()
