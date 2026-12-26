"""Centred, editable offset guides and side-specific dependencies."""

from io import BytesIO

import numpy as np
from PIL import Image
import pytest

from core.csv_export import write_case_csv
from core.engine import Session
from core.scene_files import append_csv_metadata, read_csv


def study():
    image = BytesIO()
    Image.new("L", (640, 520), 135).save(image, format="PNG")
    case = Session("Guide test")
    case.open("guide.png", image.getvalue())
    return case


@pytest.mark.parametrize("side", ["left", "right"])
def test_offset_guides(side, tmp_path):
    case = study()
    c = case.controller
    case.settings.pelvic_active_side = side
    prefix = side + "_"
    acet, fem = "post_acetabular_offset", "post_femoral_offset"

    def place(key, *points):
        c.start(key)
        for point in points:
            assert c.place(*point)
        assert not c._active_node

    def read(base):
        return np.array(c.points_for_role(prefix + base))

    place("reference", (100, 206), (520, 182))
    place("shaft_axis", (345, 265), (395, 260), (360, 406), (410, 402))
    place("femur_head", (315, 160), (345, 130), (375, 160))
    for key in (acet, fem):
        assert c.missing_dependencies(key, side) == ["the active-side Implant Head Center"]
        c.start(key)
        assert not c._active_node
    place("implant_head", (328, 185), (348, 165), (368, 185))
    for key in (acet, fem):
        assert not c.missing_dependencies(key, side)
        assert c.missing_dependencies(key, "right" if side == "left" else "left")
    centre = read("implantHeadCenter")[0]
    c.start(acet)
    assert c._active_node is c.node_for_role(prefix + "postOpAcetabularOffsetLineA")
    np.testing.assert_allclose(read("postOpAcetabularOffsetLineB").mean(axis=0), centre)
    assert c.place(275, 175) and c.place(270, 245)
    assert c._active_node is None
    place(fem)
    assert c._numeric_results["pelvic_result_" + prefix + "post_global_offset"][0] > 0
    place("acetabular_offset", (285, 172), (280, 241))
    place("femoral_offset")
    roles = ("postOpAcetabularOffsetLineB", "postOpFemoralOffsetLine", "acetabularOffsetLineB", "femoralOffsetLine")
    adjusted = {}
    for role in roles:
        pts = read(role)
        mid = pts.mean(axis=0)
        expected = centre if role.startswith("postOp") else read("femurHeadCenter")[0]
        np.testing.assert_allclose(mid, expected)
        direction = pts[1] - pts[0]
        if "cetabular" in role:
            a, b = c.points_for_role("referenceLine")
            assert abs(np.dot(direction, a-b)) < 1e-6
        else:
            a, b = read("shaftAxis")
            assert np.linalg.norm(np.cross(direction, a-b)) < 1e-6
        assert c.move(prefix + role, 0, 381, 260)
        c.update_derived()
        assert np.linalg.norm(read(role).mean(axis=0) - mid) > 2
        adjusted[role] = read(role)
    path = tmp_path / "guide.csv"
    write_case_csv(path, c, case.case_name, "Guide test")
    append_csv_metadata(path, case.get_settings(), case.image)
    restored = study()
    restored.restore(read_csv(path.read_bytes()))
    for role, expected in adjusted.items():
        np.testing.assert_allclose(restored.controller.points_for_role(prefix + role), expected, atol=1e-4)
    place(fem)
    np.testing.assert_allclose(read("postOpFemoralOffsetLine").mean(axis=0), centre)
