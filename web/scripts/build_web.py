"""Build the static, install-free site from source and pinned local assets."""

import ast
import base64
import gzip
import hashlib
from html import escape
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from markdown import markdown

SCRIPTS = Path(__file__).resolve().parents[1]
CORE = SCRIPTS / "core"
REFERENCE_ASSETS = SCRIPTS / "assets"
STEP = SCRIPTS.parent
sys.path.insert(0, str(STEP / "scripts"))
from project import EXTENSION, implant_files, within
WEB = SCRIPTS / "ui"
RUNTIME = SCRIPTS / "runtime"
PLACEMENT = EXTENSION / "PelvicXrayMeasurements/Resources/PlacementHelp"
OUTPUT = STEP / "build"
OUTPUT.mkdir(exist_ok=True)
DIST = OUTPUT / "web"
ASSETS = REFERENCE_ASSETS
MODEL_FILES = ("auto_point_model.json", "auto_point_image_model.npz")
PYDICOM_WHEEL = "pydicom-3.0.2-py3-none-any.whl"


def digest(content):
    return hashlib.sha256(content).hexdigest()


def write(path, data):
    if not path.resolve().is_relative_to(STEP):
        raise RuntimeError(f"Output path escapes this repository: {path}")
    path.write_bytes(data)


def data_uri(path):
    return (
        f"data:image/png;base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"
    )


def archive_core(model_files):
    buf = BytesIO()
    with ZipFile(buf, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        sources = {f"core/{p.name}": p.read_bytes() for p in CORE.glob("*.py")}
        sources["core/__init__.py"] = b""
        sources.update({f"core/{name}": data for name, data in implant_files(CORE).items()})
        sources["core/planning_landmarks.json"] = (CORE / "planning_landmarks.json").read_bytes()
        sources.update(
            {f"core/resources/{name}": content for name, content in model_files.items()}
        )
        for entry, content in sorted(sources.items()):
            info = ZipInfo(entry, date_time=(2026, 11, 17, 0, 0, 0))
            archive.writestr(info, content, compress_type=ZIP_DEFLATED)
    return buf.getvalue()


def pydicom_code(wheel):
    """Keep the decoder and licence. Omit the upstream medical test files."""
    buffer = BytesIO()
    omitted = 0
    with (
        ZipFile(BytesIO(wheel)) as original,
        ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive,
    ):
        for info in original.infolist():
            name = info.filename
            if info.is_dir() or name.endswith(".dist-info/RECORD"):
                continue
            if name.startswith(
                ("pydicom/data/charset_files/", "pydicom/data/test_files/")
            ) or name.lower().endswith(
                (
                    ".dcm",
                    ".dicom",
                    ".ima",
                    ".jpg",
                    ".jpeg",
                    ".png",
                    ".tif",
                    ".tiff",
                    ".nrrd",
                    ".nii",
                )
            ):
                omitted += 1
                continue
            archive.writestr(info, original.read(info))
    return buffer.getvalue(), omitted


def build_payload(runtime, model_files):
    items = {
        name: content for name, content in runtime.items() if not name.endswith(".txt")
    }
    items["pydicom-code.zip"], omitted = pydicom_code(items.pop(PYDICOM_WHEEL))
    # Share the installed Slicer resources. Check all variants at build time.
    guides = json.loads((PLACEMENT / "tools.json").read_bytes())
    for item in guides.values():
        for name in item["clips"].values():
            data = within(PLACEMENT / (name + ".gif")).read_bytes()
            if not data.startswith(b"GIF89a") or b"NETSCAPE2.0" not in data:
                raise ValueError(f"Invalid placement animation: {name}")
            items["help/" + name + ".gif"] = data
    items["worker.js"] = (WEB / "worker.js").read_bytes()
    items["core.zip"] = archive_core(model_files)
    offsets, size = {}, 0
    for name, content in sorted(items.items()):
        offsets[name] = [size, len(content)]
        size += len(content)
    manifest = json.dumps(offsets, separators=(",", ":")).encode()
    return struct.pack("<I", len(manifest)) + manifest + b"".join(
        items[name] for name in offsets
    ), omitted


def component_documents(transport, payload_hash, chunk_size=512 * 1024):
    """Encode bounded, explicitly described JSON components for static hosting."""
    if chunk_size <= 0 or not transport:
        raise ValueError("A non-empty payload and positive component size are required.")
    records, files = [], {}
    for index, offset in enumerate(range(0, len(transport), chunk_size)):
        block = transport[offset : offset + chunk_size]
        name = f"components/{payload_hash}/{index:03d}.json"
        record = {"path": name, "index": index, "offset": offset,
                  "bytes": len(block), "sha256": digest(block)}
        document = {"format": "pelvic-runtime-component-v1", "encoding": "base64", "compression": "gzip",
                    "payloadSha256": payload_hash, **{k: v for k, v in record.items() if k != "path"},
                    "data": base64.b64encode(block).decode("ascii")}
        content = (json.dumps(document, separators=(",", ":")) + "\n").encode("utf-8")
        records.append({**record, "documentBytes": len(content)})
        files[name] = content
    return records, files


def read_help():
    constants = {}
    for node in ast.parse((ASSETS / "hover_help.py").read_text()).body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            for name in set(names) & {"HELP", "RESULTS"}:
                constants[name] = ast.literal_eval(node.value)
    help_map = {
        **constants["HELP"],
        **{f"result_{key}": pair for key, pair in constants["RESULTS"].items()},
    }
    help_map["post_shaft_axis"] = help_map["shaft_axis"]
    for key in (
        "tonnis",
        "sharp",
        "lce",
        "acetabular_offset",
        "femoral_offset",
        "extrusion",
    ):
        label, body = help_map[key]
        help_map[key] = (
            label,
            body + " Redraws alternate between shared and manual landmarks.",
        )
    help_map.update(
        {
            "browse_input": (
                "Input Folder",
                "Choose a folder to read radiographs from this device.",
            ),
            "browse_output": (
                "Output Folder",
                "Choose the local folder where the app should write exports and look for saved work.",
            ),
            "fit": ("Fit", "Fit the whole radiograph in the viewer."),
            "pan": (
                "Pan",
                "Drag the image while keeping the current placement. Toggle Pan off to continue placing points, or hold Space and drag for temporary panning.",
            ),
            "rotate": ("Rotate", "Rotate 90° clockwise before placing annotations."),
            "mirror": ("Mirror", "Flip left and right before placing annotations."),
            "view_window": (
                "Window",
                "Adjust grayscale limits or invert the display. Hold Shift and drag up or down over the image to move both limits together.",
            ),
            "auto": (
                "Smart Point Placement",
                "Review and place selected suggestions after fitting the calibration ball, reference line and one head type.",
            ),
            "export_all": ("Export All", "Save an MRB scene, CSV and annotated PNG."),
            "export_csv": (
                "Export CSV",
                "Save measurements, landmarks, placed implant details and comments.",
            ),
            "export_image": (
                "Export Image",
                "Save visible annotations and placed implant labels. Measurement values are optional.",
            ),
            "export_scene": (
                "Export Scene",
                "Save the radiograph and annotations as a single MRB scene.",
            ),
        }
    )
    return help_map


def licences(runtime):
    notices = [
        ("Pelvic X-ray Measurements licence", (ASSETS / "LICENSE.txt").read_text()),
        ("Project notices", (ASSETS / "NOTICE.md").read_text()),
    ]
    for name, content in sorted(runtime.items()):
        if name.endswith("-LICENSE.txt"):
            notices.append((name, content.decode("utf-8")))
        if name.endswith(".whl"):
            with ZipFile(BytesIO(content)) as archive:
                for item in archive.namelist():
                    if ".dist-info/licenses/" in item and not item.endswith("/"):
                        text = archive.read(item).decode("utf-8", "replace")
                        label = (
                            name.split("-")[0]
                            + " · "
                            + item.split(".dist-info/licenses/")[1]
                        )
                        notices.append((label, text))
    return "<h2>Software licences</h2>" + "".join(
        f"<details><summary>{escape(title)}</summary><pre>{escape(content)}</pre></details>"
        for title, content in notices
    )


def main():
    manifest = json.loads((RUNTIME / "manifest.json").read_text())
    binaries = {name: (RUNTIME / name).read_bytes() for name in manifest}
    for name, contents in binaries.items():
        assert digest(contents) == manifest[name]["sha256"], name
    version = next(
        node.value.value
        for node in ast.parse((CORE / "engine.py").read_text()).body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "VERSION"
    )
    models = {name: (ASSETS / name).read_bytes() for name in MODEL_FILES}
    assert json.loads(models[MODEL_FILES[0]])["shaft_image_model_sha256"] == digest(
        models[MODEL_FILES[1]]
    )
    payload, omitted = build_payload(binaries, models)
    transport = gzip.compress(payload, compresslevel=9, mtime=0)
    components, component_files = component_documents(transport, digest(payload))
    # Preserve the original engine budget. Compressed manufacturer PNGs incur
    # up to one extra base64 character per three bytes in the JSON transport.
    artwork = CORE / "planning_artwork.zip"
    image_overhead = (artwork.stat().st_size + 2) // 3 if artwork.is_file() else 0
    if sum(map(len, component_files.values())) > len(payload) + image_overhead:
        raise ValueError("The component download exceeds the engine and PNG transport budget.")
    overlay_guide = (STEP / "docs" / "implant-overlays.html").read_bytes()
    app_config = {
        "version": version,
        # Preserve the checksum-keyed local cache used by the earlier loader.
        # This is a virtual Cache API key, never a network download.
        "payload": "runtime.bin",
        "payloadSize": len(payload),
        "payloadHash": digest(payload),
        "components": components,
        "transportSize": len(transport),
        "transportHash": digest(transport),
        "componentTimeoutMs": 30_000,
        "help": read_help(),
        "placement": json.loads((PLACEMENT / "tools.json").read_bytes()),
        "shortcuts": json.loads((PLACEMENT.parent / "shortcuts.json").read_bytes()),
        "shortcutTools": json.loads((PLACEMENT.parent / "tool-shortcuts.json").read_bytes()),
        "eyes": [(PLACEMENT.parent / "Icons" / name).read_text(encoding="utf-8")
                 for name in ("eye.svg", "eye-off.svg")],
        "overlayGuide": overlay_guide.decode("utf-8"),
        "schematic": data_uri(ASSETS / "morphology_parameters_pothong_2023.png"),
    }
    js = "\n".join(
        [
            f"const APP_CONFIG = {json.dumps(app_config).replace('<', chr(92) + 'u003c')};",
            (WEB / "viewer.js").read_text(),
            (WEB / "download.js").read_text(),
            (WEB / "app.js").read_text(),
        ]
    )
    assert "</script" not in js.lower()
    template = (WEB / "index.html").read_text()
    manual = markdown((STEP / "docs/web-manual.md").read_text(), extensions=("tables",))
    replacements = {
        "VERSION": version,
        "ICON": data_uri(ASSETS / "favicon.png"),
        "ART": data_uri(ASSETS / "application_icon.png"),
        "STYLE": (WEB / "style.css").read_text(),
        "MANUAL": manual,
        "LICENCES": licences(binaries),
        "APPLICATION": js,
        "SCRIPT_HASH": base64.b64encode(hashlib.sha256(js.encode()).digest()).decode(),
    }
    for key, value in replacements.items():
        template = template.replace("@@" + key + "@@", value)
    assert "@@APPLICATION@@" not in template
    if not DIST.resolve().is_relative_to(STEP):
        raise RuntimeError("The distribution folder escapes this repository.")
    DIST.mkdir(exist_ok=True)
    files = {**component_files, "index.html": template.encode(), "implant-overlays.html": overlay_guide}
    for name, data in files.items():
        (DIST / name).parent.mkdir(parents=True, exist_ok=True)
        write(DIST / name, data)
    report = {
        "version": version,
        "distribution": "build/web",
        "models": {n: digest(b) for n, b in models.items()},
        "pydicom_test_assets_excluded": omitted,
        "payload": {"bytes": len(payload), "sha256": digest(payload)},
        "transport": {"compression": "gzip", "bytes": len(transport), "sha256": digest(transport)},
        "component_count": len(components),
        "component_download_bytes": sum(len(data) for data in component_files.values()),
        "files": {
            name: {"bytes": len(data), "sha256": digest(data)}
            for name, data in files.items()
        },
    }
    write(
        OUTPUT / "build_manifest.json", (json.dumps(report, indent=2) + "\n").encode()
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
