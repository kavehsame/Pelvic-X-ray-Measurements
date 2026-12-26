"""Planning through browser placement, both legacy CSV dialects and reconstructed overlays."""

import csv
import io
import json
from pathlib import Path
import random

import numpy as np
from PIL import Image
import pytest

from core import planning
from core.csv_export import write_case_csv
from core.engine import Session
from core.scene_files import read_csv, append_csv_metadata, read_mrb, write_mrb


def open_case():
    image = io.BytesIO()
    Image.fromarray(np.arange(10000, dtype=np.uint16).reshape(100, 100)).save(image, format="PNG")
    session = Session("Research Reader")
    session.open("planning-phantom.png", image.getvalue())
    return session


def place(controller, key, coordinates):
    controller.start(key)
    for x, y in coordinates:
        assert controller.place(x, y), key
    if key == "bone_fragment":
        controller.expire_placement()
    assert controller._active_node is None, key


def shuffle_csv(raw, future=True):
    source = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    rows = list(source)
    if future:
        rows.append(dict(section="point", name="Future curve", details="right_futureCurve"))
    random.Random(490).shuffle(rows)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=["future_column", *reversed(source.fieldnames)])
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


@pytest.mark.parametrize("fixture", ["dummy_expected_full_export.csv", "SyntheticFullCase_reference.csv"])
def test_older_exports_restore_the_same_after_reordering(fixture):
    path = (
        Path(__file__).resolve().parents[2]
        / "extension_source/SlicerPelvicXrayMeasurements/Testing/Python/end_to_end_replay"
        / fixture
    )
    if not path.is_file():
        path = Path(__file__).parent / "fixtures" / fixture
    original = read_csv(path.read_bytes())
    shuffled = read_csv(shuffle_csv(path.read_bytes()))
    assert len(original["points"]) > 70
    for key in ("settings", "attributes", "curve_types", "curve_segments"):
        assert shuffled[key] == original[key]
    assert sorted(shuffled["points"]) == sorted(original["points"])
    for role, points in original["points"].items():
        np.testing.assert_array_equal(shuffled["points"][role], points)


def test_planning_and_wear_bilateral_csv_and_scene(tmp_path):
    s = open_case()
    c = s.controller
    assert c.missing_dependencies("template_cup")
    assert c.missing_dependencies("bone_fragment")
    place(c, "calibration", [(10, 20), (20, 10), (30, 20)])  # 25 mm / 20 px
    place(c, "implant_head", [(40, 40), (50, 30), (60, 40)])
    place(c, "cup_center", [(35, 44), (53, 26), (71, 44)])  # 3–4–5 px eccentricity
    value = lambda side, key: c._numeric_results.get(f"pelvic_result_{side}_{key}", (None, ""))[0]
    assert value("left", "inlay_wear") == pytest.approx(6.25)
    assert value("right", "inlay_wear") is None
    place(c, "straight_resection", [(40, 60), (50, 60)])
    place(c, "stepped_resection", [(40, 65), (43, 69), (51, 69)])
    place(c, "cut_height_landmark", [(43, 64)])
    assert value("left", "straight_cut_height") == pytest.approx(6.25)
    assert value("left", "stepped_resection") == pytest.approx(16.25)
    assert value("left", "step_medial") == pytest.approx(6.25)
    c.planning_options({"key": "bone_fragment", "cut": "stepped"})
    place(c, "bone_fragment", [(51, 78), (40, 78)])
    assert c.planning_node("left", "bone_fragment").curve_type == 0
    place(c, "fragment_pose", [(70, 69)])
    c.planning_options({"key": "fragment_pose", "angle": 30})
    assert len(s.snapshot()["fragments"]) == 1
    np.testing.assert_allclose(c.points_for_role("left_planningLesserTrochanterTip"),
                               [c.current_image_node().from_image([43, 64])])
    assert value("left", "straight_cut_height") == pytest.approx(6.25)
    for component in ("cup", "stem"):
        choices = [
            i
            for i in planning.ITEMS.values()
            if i["component"] == component and i["side"] in ("both", "left")
        ]
        if choices:
            key = "template_" + component
            c.planning_options({"key": key, "choice": {"id": choices[-1]["id"], "angle": -15}})
            place(c, key, [(53, 44)])
            shell = c._existing_model_for_role("left_" + planning.TOOLS[key][1] + "Outline")
            item = choices[-1]
            assert len(shell.path.points) == (4 if "image" in item else len(item["outline"]))
            assert shell.GetAttribute("PXM.TemplateArtwork") == item.get("image")
    s.settings.pelvic_active_side = "right"
    c.update_derived()
    place(c, "cup_center", [(20, 50), (30, 40), (40, 50)])
    place(c, "implant_head", [(25, 50), (30, 45), (35, 50)])
    assert value("right", "inlay_wear") == 0
    s.settings.pelvic_comments = "Planning, bilateral\nmasked case"
    path = tmp_path / "planning.csv"
    write_case_csv(path, c, s.case_name, "Research Reader")
    append_csv_metadata(path, s.get_settings(), s.image)
    native_rows = list(csv.DictReader(io.StringIO(path.read_text("utf-8-sig"))))
    measure = {r["name"]: r for r in native_rows if r["section"] == "measurement"}
    assert float(measure["Left_PostOp_ProjectedHeadPenetration"]["corrected_value_mm"]) == pytest.approx(6.25)
    assert float(measure["Right_PostOp_ProjectedHeadPenetration"]["raw_value"]) == 0
    assert all("Left_" + suffix in measure for _, suffix, _ in planning.LENGTH_FIELDS)
    assert float(measure["Left_Planning_StraightResection_CalcarToLesserTrochanterTip"]["corrected_value_mm"]) == pytest.approx(6.25)
    _, scene = read_mrb(write_mrb(s.image, c, s.case_name, s.get_settings()))
    before = s.snapshot()
    for saved in [read_csv(shuffle_csv(path.read_bytes())), scene]:
        resumed = open_case()
        resumed.restore(saved)
        again = resumed.snapshot()
        assert again["fragments"] == before["fragments"]
        assert resumed.settings.pelvic_comments == s.settings.pelvic_comments
        for role in (
            "left_cupShellCenter",
            "right_cupShellCenter",
            "left_resectionSteppedOutline",
            "left_planningCupAnchorOutline",
            "left_planningStemAnchorOutline",
        ):

            def coords(snapshot, target):
                return next((m["points"] for m in snapshot["markups"] if m["role"] == target), [])

            np.testing.assert_allclose(coords(again, role), coords(before, role), atol=1e-6)
    place(c, "cup_center", [(15, 20), (20, 20), (25, 20)])
    assert value("right", "inlay_wear") is None
    assert not c.points_for_role("right_inlayWearLine")
    assert value("left", "inlay_wear") == pytest.approx(6.25)


def test_moved_fragment_samples_the_intact_source():
    image = np.arange(256, dtype=np.uint16).reshape(16, 16)
    source = image.copy()
    plan = planning.fragment_projection(
        [(2, 2), (6, 2)], [(6, 6), (2, 6)], [(8, 8)], 0, lambda p: p, (1, 1), rows_down=True
    )
    result = planning.compose_fragments(image, [plan])
    assert result[3, 3] == image.min()
    assert result[9, 7] == source[3, 3]
    np.testing.assert_array_equal(image, source)
    plan = planning.fragment_projection(
        [(2, 2), (6, 2)], [(6, 6), (2, 6)], [(4, 2)], 90, lambda p: p, (2, 1), rows_down=True
    )
    rotated = np.array(plan["matrix"]) @ [5, 2, 1]
    np.testing.assert_allclose(rotated, [4, 4], atol=1e-10)


def test_reconstruction_follows_pose_and_keeps_manual_fragment(tmp_path):
    session = open_case()
    c = session.controller
    scale = 1.25
    place(c, "calibration", [(10, 20), (20, 10), (30, 20)])
    place(c, "reference", [(15, 60), (75, 60)])
    place(c, "femur_head", [(52, 44), (60, 36), (68, 44)])
    place(c, "shaft_axis", [(68, 64), (78, 64), (68, 83), (78, 83)])
    place(c, "lld", [(32, 62), (67, 62)])
    place(c, "straight_resection", [(57, 58), (75, 58)])
    c.retained_bone(mode="manual", kind="straight")
    assert c.place(82, 82) and c.place(49, 83)
    c.expire_placement()
    for kind in ("cup", "stem"):
        item = planning.default_template(kind, "left")
        assert item is not None
        c.planning_options({"key": "template_" + kind, "choice": {"id": item["id"], "angle": 0}})
        place(c, "template_" + kind, [(65, 47)])
    place(c, "plan_cup_landmarks", [(64, 47), (62, 44), (67, 49)])
    place(c, "plan_stem_axis", [(74, 59), (75, 75)])
    c.start("plan_stem_head", "Standard")
    assert c.place(64, 42)
    c.start("plan_stem_head", "Long")
    assert c.place(62, 41)
    assert session.settings.pelvic_head_options[-2:] == ["Standard", "Long"]
    target = c.planning_node("left", "fragment_pose").points[0].copy()
    before = c.planning_node("left", "template_stem").points[0].copy()
    assert c.reconstruction_action({"operation": "head", "kind": "stem", "label": "Standard"})
    np.testing.assert_allclose(c.planning_node("left", "template_stem").points[0], before)
    projected = session.settings.pelvic_reconstruction_left
    assert projected["leg_change"] * scale == pytest.approx(6.25)
    assert projected["centre_lateral"] * scale == pytest.approx(5)
    assert session.settings.pelvic_reconstruction_balance["planned_lld"] * scale == pytest.approx(6.25)
    assert c.reconstruction_action({"operation": "reduce", "checked": True})
    np.testing.assert_allclose(session.settings.pelvic_reduction_shift_left, [0, -5, 0], atol=1e-8)
    np.testing.assert_allclose(c.planning_node("left", "fragment_pose").points[0], target)
    volume = c.current_image_node()
    np.testing.assert_allclose(c.points_for_role("left_plannedStemHead"), [volume.from_image([64, 47])])

    path = tmp_path / "reconstruction.csv"
    write_case_csv(path, c, session.case_name, "Research Reader")
    append_csv_metadata(path, session.get_settings(), session.image)
    rows = {r["name"]: r for r in csv.DictReader(io.StringIO(path.read_text("utf-8-sig")))}
    assert float(rows["Left_Planning_LegLengthChange"]["corrected_value_mm"]) == pytest.approx(6.25)
    assert "Left_Planning_SimulatedGlobalOffset" in rows
    restored = open_case()
    restored.restore(read_csv(shuffle_csv(path.read_bytes())))
    assert restored.settings.pelvic_head_option == "Standard"
    np.testing.assert_allclose(restored.settings.pelvic_reduction_shift_left, [0, -5, 0], atol=1e-8)
    assert c.reconstruction_action({"operation": "reduce", "checked": False})
    np.testing.assert_allclose(c.points_for_role("left_plannedStemHead"), [volume.from_image([64, 42])])
    assert c.reconstruction_action({"operation": "nudge", "kind": "stem", "key": "Right"})
    assert np.linalg.norm(c.planning_node("left", "template_stem").points[0] - before) * scale == pytest.approx(.5)
    assert c.reconstruction_action({"operation": "align", "kind": "stem"})
    axis = c.points_for_role("left_plannedStemAxis")
    for point in axis:
        assert planning.shaft_offset(point, c.points_for_role("left_shaftAxis")) == pytest.approx(0, abs=1e-8)


def test_cpah_published_matrix_and_boundaries():
    lce = (-1, 23, 33.001)
    neck = (140, 120, 119.999)
    assert [planning.cpah_type(c, n) for c in lce for n in neck] == [
        "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX",
    ]
    assert planning.cpah_type(33, 139.999) == "V"
    assert planning.cpah_type(22.999, 140) == "I"
    assert planning.cpah_type(33, None) is None
    assert planning.cpah_type(np.nan, 130) is None


def test_catalogue_guides_and_reversible_manual_override():
    s = open_case()
    c = s.controller
    place(c, "calibration", [(10, 20), (20, 10), (30, 20)])
    place(c, "reference", [(15, 60), (75, 60)])
    for kind, ident in (("cup", "Mathys/52.34.1006"), ("stem", "Mathys/52.34.0201")):
        c.planning_options({"key": "template_" + kind, "choice": {"id": ident, "angle": 0}})
        place(c, "template_" + kind, [(65, 47)])
    assert s.settings.pelvic_reconstruction_geometry == {"cup": True, "axis": True, "head": True}
    assert s.settings.pelvic_head_option == "Option 3"
    planned = c.points_for_role("left_plannedCupCentre")[0].copy()
    place(c, "plan_cup_landmarks", [(64, 47), (62, 44), (67, 49)])
    assert s.settings.pelvic_applied_plan_cup_landmarks
    assert not np.allclose(c.points_for_role("left_plannedCupCentre")[0], planned)
    c.start("plan_cup_landmarks")
    assert c._active_node is None and not s.settings.pelvic_applied_plan_cup_landmarks
    np.testing.assert_allclose(c.points_for_role("left_plannedCupCentre")[0], planned)
    assert c.reconstruction_action({"operation": "head", "kind": "stem", "label": "Option 1"})
    c.start("plan_stem_head", "Option 1")
    assert c.place(66, 46)
    assert s.settings.pelvic_manual_head_options == ["Option 1"]
    c.start("plan_stem_head", "Option 1")
    assert c._active_node is None and not s.settings.pelvic_manual_head_options
    assert s.settings.pelvic_head_option == "Option 3"


def test_unavailable_template_does_not_erase_other_measurements():
    s = open_case()
    role = "left_planningStemAnchor"
    saved = {
        "points": {role: [[1, 2, 0]], "referenceLine": [[0, 1, 0], [1, 1, 0]]},
        "settings": {},
        "attributes": {
            role: {planning.TEMPLATE_ATTRIBUTE: json.dumps({"id": "external-unknown", "angle": 5})}
        },
    }
    s.restore(saved)
    assert s.settings.pelvic_template_stem == {"id": "external-unknown", "angle": 5}
    report = s.settings.pelvic_placed_left_stem
    assert report["caption"] == "Left stem · external-unknown · Size unavailable"
    assert report["metadata"]["Left_Planning_Stem_Size"] == ""
    assert s.controller._existing_model_for_role(role + "Outline") is None
    assert len(s.controller.points_for_role("referenceLine")) == 2


def test_placed_custom_implant_identity_survives_without_its_pack(tmp_path, monkeypatch):
    session = open_case()
    controller = session.controller
    place(controller, "calibration", [(10, 20), (20, 10), (30, 20)])
    item = {"id": "qa/stem", "family": "Research, stem", "size": "2 / high offset",
            "component": "stem", "side": "right", "outline": [[0, 0], [2, 0], [0, 8], [0, 0]]}
    monkeypatch.setitem(planning.ITEMS, item["id"], item)
    session.settings.pelvic_active_side = "right"
    controller.planning_options({"key": "template_stem", "choice": {"id": item["id"], "angle": 11}})
    assert session.settings.pelvic_placed_right_stem is None
    place(controller, "template_stem", [(50, 50)])
    path = tmp_path / "placed.csv"
    write_case_csv(path, controller, session.case_name, "Test reader")
    monkeypatch.delitem(planning.ITEMS, item["id"])
    resumed = open_case()
    resumed.restore(read_csv(shuffle_csv(path.read_bytes())))
    assert resumed.settings.pelvic_placed_right_stem["caption"] == "Right stem · Research, stem · Size 2 / high offset"
    assert resumed.settings.pelvic_placed_left_stem is None
    restored = tmp_path / "restored.csv"
    write_case_csv(restored, resumed.controller, resumed.case_name, "Test reader")
    rows = csv.DictReader(io.StringIO(restored.read_text("utf-8-sig")))
    fields = {r["name"]: r["details"] for r in rows if r["name"].startswith("Right_Planning_Stem_")}
    assert fields == {"Right_Planning_Stem_Component": "stem", "Right_Planning_Stem_Family": item["family"],
                      "Right_Planning_Stem_Size": item["size"], "Right_Planning_Stem_ID": item["id"]}
