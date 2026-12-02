#!/usr/bin/env python3
"""Rebuild the four fictional examples and original schematic connector assets.

This is a bounded demonstration, not a workbook importer or a manufacturing CAD
generator. Coordinates are illustrative drawing units, not product dimensions.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import xml.etree.ElementTree as ET

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[1]
PAGE = (841.89, 595.28)
INK = "#263541"
LIGHT = "#74818a"
METADATA = ("company", "logo", "cable_name", "drawing_no", "cable_no",
            "revision", "drawn_by", "checked_by")
COLORS = {
    "red": "#b73e45", "black": "#29333d", "blue": "#356cba",
    "green": "#33815d", "brown": "#80553e", "orange": "#bc6b27",
    "yellow": "#b28b1c", "violet": "#8054a0", "gray": "#73808a",
    "pink": "#b76d99", "white": "#9da7af", "cyan": "#2a8294",
}


class Scene:
    """A small path/text display list shared by SVG, PDF and DXF writers."""
    def __init__(self, width, height):
        self.width, self.height, self.items = width, height, []

    def add(self, kind, **kw):
        self.items.append(dict(kind=kind, **kw))

    def line(self, points, color=INK, width=1, **kw):
        self.add("polyline", points=points, color=color, width=width, **kw)

    def rect(self, x, y, w, h, **kw):
        self.line([(x, y), (x+w, y), (x+w, y+h), (x, y+h), (x, y)], **kw)

    def circle(self, x, y, r, color=INK, width=1, **kw):
        self.add("circle", x=x, y=y, r=r, color=color, width=width, **kw)

    def text(self, x, y, value, size=10, color=INK, **kw):
        self.add("text", x=x, y=y, value=str(value), size=size, color=color, **kw)

    def place(self, other, x, y, scale=1, rotation=0):
        angle = math.radians(rotation)
        def point(px, py):
            return (x+scale*(px*math.cos(angle)-py*math.sin(angle)),
                    y+scale*(px*math.sin(angle)+py*math.cos(angle)))
        for item in other.items:
            p = dict(item)
            if p["kind"] == "polyline":
                p["points"] = [point(*xy) for xy in p["points"]]
            else:
                p["x"], p["y"] = point(p["x"], p["y"])
                if p["kind"] == "circle":
                    p["r"] *= scale
                else:
                    p["size"] *= scale
                    p["rotation"] = p.get("rotation", 0) + rotation
            p["width"] = p.get("width", 1) * scale
            self.items.append(p)


def rectangular(asset_id, count, columns):
    rows = count // columns
    s = Scene(78 if columns == 2 else 54, 28 + rows * 25)
    s.rect(3, 10, s.width-6, s.height-16, width=1.6)
    s.rect(s.width/2-9, 3, 18, 7, width=1.3)
    pins = []
    for n in range(count):
        row, col = divmod(n, columns)
        x = 27 + col*25 if columns == 2 else 27
        y = 28 + row*25
        s.rect(x-5, y-5, 10, 10, width=.8)
        s.text(x-12, y-7, n+1, 7)
        pins.append(dict(number=n+1, x=x, y=y))
    return asset(asset_id, s, pins, "illustrative_face")


def asset(asset_id, scene, pins, view):
    return dict(asset_id=asset_id, fictional=True,
                origin="original_parameterized_geometry",
                scope="schematic_only_not_manufacturing_CAD",
                units="drawing_units", view=view,
                pin_order="illustrative_only_not_a_product_pinout",
                size=[scene.width, scene.height], pins=pins,
                primitives=scene.items)


def catalog():
    result = {}
    for count in (2, 4, 6, 8):
        key = f"generic_single_{count:02d}"
        result[key] = rectangular(key, count, 1)
    for count in (4, 6, 8):
        key = f"generic_double_{count:02d}"
        result[key] = rectangular(key, count, 2)
    for count in (10, 12, 16):
        key = f"generic_ribbon_{count:02d}"
        result[key] = rectangular(key, count, 2)
    s = Scene(108, 108)
    s.circle(54, 54, 47, width=1.6)
    s.line([(47, 9), (47, 17), (61, 17), (61, 9)], width=1.2)
    pins = []
    for n, (x, y) in enumerate(((37, 37), (71, 37), (37, 71), (71, 71)), 1):
        s.circle(x, y, 6)
        s.text(x-3, y-10, n, 8)
        pins.append(dict(number=n, x=x, y=y))
    result["generic_circular_04"] = asset("generic_circular_04", s, pins, "illustrative_face")
    s = Scene(87, 48)
    s.rect(7, 12, 33, 24, width=1.5)
    s.rect(40, 18, 39, 12, width=1.2)
    s.line([(12, 15), (12, 33)], color=LIGHT)
    result["generic_ferrule"] = asset("generic_ferrule", s, [dict(number=1, x=7, y=24)], "illustrative_side")
    s = Scene(98, 58)
    s.rect(5, 19, 30, 20, width=1.5)
    # Two open tines, intentionally not a closed ring terminal.
    s.line([(35, 19), (51, 19), (62, 7), (91, 7), (91, 18),
            (69, 18), (60, 29), (69, 40), (91, 40), (91, 51),
            (62, 51), (51, 39), (35, 39)], width=1.5)
    result["generic_fork"] = asset("generic_fork", s, [dict(number=1, x=5, y=29)], "illustrative_side")
    return result


def as_scene(a):
    s = Scene(*a["size"])
    s.items = a["primitives"]
    return s


def rgb(value):
    return tuple(int(value[i:i+2], 16)/255 for i in (1, 3, 5))


def paint_pdf(c, scene, font):
    for p in scene.items:
        c.setStrokeColorRGB(*rgb(p["color"]))
        c.setFillColorRGB(*rgb(p["color"]))
        c.setLineWidth(p.get("width", 1))
        if p["kind"] == "polyline":
            path = c.beginPath()
            path.moveTo(p["points"][0][0], scene.height-p["points"][0][1])
            for x, y in p["points"][1:]:
                path.lineTo(x, scene.height-y)
            c.drawPath(path)
        elif p["kind"] == "circle":
            c.circle(p["x"], scene.height-p["y"], p["r"], fill=0)
        else:
            c.saveState()
            c.translate(p["x"], scene.height-p["y"])
            c.rotate(-p.get("rotation", 0))
            c.setFont(font, p["size"])
            c.drawString(0, 0, p["value"])
            c.restoreState()


def pdf(path, scenes, font):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(scenes[0].width, scenes[0].height), invariant=1)
    c.setTitle("")
    c.setAuthor("")
    c.setSubject("")
    c.setCreator("Fictional schematic demo generator")
    for s in scenes:
        c.setPageSize((s.width, s.height))
        paint_pdf(c, s, font)
        c.showPage()
    c.save()
    # Strip automatic dates and other document properties from public outputs.
    # No source path, local username or font path is written into the PDF.
    writer = PdfWriter()
    for page in PdfReader(buffer).pages:
        writer.add_page(page)
    writer.add_metadata({"/Title": "", "/Author": "", "/Subject": "",
                         "/Creator": "Fictional schematic demo generator"})
    with path.open("wb") as stream:
        writer.write(stream)


def svg(path, scene):
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                      width=str(scene.width), height=str(scene.height),
                      viewBox=f"0 0 {scene.width} {scene.height}")
    for p in scene.items:
        props = {"fill": "none", "stroke": p["color"], "stroke-width": str(p.get("width", 1))}
        for key in ("role", "wire", "pin"):
            if key in p:
                props[f"data-{key}"] = str(p[key])
        if p["kind"] == "polyline":
            ET.SubElement(root, "polyline", points=" ".join(f"{x:.3f},{y:.3f}" for x, y in p["points"]), **props)
        elif p["kind"] == "circle":
            ET.SubElement(root, "circle", cx=str(p["x"]), cy=str(p["y"]), r=str(p["r"]), **props)
        else:
            props.update(fill=p["color"], stroke="none", x=str(p["x"]), y=str(p["y"]))
            props["font-family"] = "sans-serif"
            props["font-size"] = str(p["size"])
            if p.get("rotation"):
                props["transform"] = f'rotate({p["rotation"]} {p["x"]} {p["y"]})'
            ET.SubElement(root, "text", **props).text = p["value"]
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def dxf(path, scene):
    """Minimal ASCII DXF R12: arbitrary units; LINE, CIRCLE and editable TEXT."""
    parts = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    def put(*items):
        parts.extend(str(x) for x in items)
    for p in scene.items:
        if p["kind"] == "polyline":
            for (x1, y1), (x2, y2) in zip(p["points"], p["points"][1:]):
                put(0, "LINE", 8, "SCHEMATIC", 10, x1, 20, scene.height-y1, 30, 0,
                    11, x2, 21, scene.height-y2, 31, 0)
        elif p["kind"] == "circle":
            put(0, "CIRCLE", 8, "SCHEMATIC", 10, p["x"], 20, scene.height-p["y"], 30, 0, 40, p["r"])
        else:
            put(0, "TEXT", 8, "LABELS", 10, p["x"], 20, scene.height-p["y"], 30, 0,
                40, p["size"], 1, p["value"], 50, -p.get("rotation", 0))
    put(0, "ENDSEC", 0, "EOF")
    path.write_text("\n".join(parts)+"\n", encoding="ascii")


def frame():
    s = Scene(*PAGE)
    s.rect(24, 24, PAGE[0]-48, PAGE[1]-48, width=1.2)
    # Labels are the only text in the template. Every value region stays empty.
    x0, top, total = 24, 491, PAGE[0]-48
    s.line([(x0, top), (x0+total, top)], width=1.2)
    widths = (total*.38, total*.25, total*.22, total*.15)
    labels = (("Company", "Cable name", "Drawing no.", "Revision"),
              ("Logo", "Cable no.", "Drawn by", "Checked by"))
    row_height = (PAGE[1]-24-top)/2
    s.line([(x0, top+row_height), (x0+total, top+row_height)], width=.8)
    x = x0
    for col, width in enumerate(widths):
        if col:
            s.line([(x, top), (x, PAGE[1]-24)], width=.8)
        for row in range(2):
            s.text(x+7, top+row*row_height+12, labels[row][col], 7, LIGHT, role="field-label")
        x += width
    return s


def heading(s, value, subtitle):
    s.text(48, 59, value, 17)
    s.text(48, 78, subtitle, 9, LIGHT)


def dim(s, x1, x2, y, value):
    s.line([(x1, y), (x2, y)], color=LIGHT, width=.7)
    for x in (x1, x2):
        s.line([(x, y-5), (x, y+5)], color=LIGHT, width=.7)
    s.line([(x1+5, y-2), (x1, y), (x1+5, y+2)], color=LIGHT, width=.7)
    s.line([(x2-5, y-2), (x2, y), (x2-5, y+2)], color=LIGHT, width=.7)
    s.text((x1+x2)/2-17, y-7, f"{value} mm", 10)


def connector(s, a, x, y, scale=1, caption=""):
    s.place(as_scene(a), x, y, scale)
    if caption:
        s.text(x, y-12, caption, 10)
    return {p["number"]: (x+scale*p["x"], y+scale*p["y"]) for p in a["pins"]}


def wire(s, points, color, wire_id, label_xy):
    s.line(points, color=COLORS[color], width=1.6, role="wire", wire=wire_id)
    s.text(*label_xy, color.capitalize(), size=9, role="wire-color", wire=wire_id)


def small_double(demo, cat):
    s = frame()
    heading(s, "FICTIONAL DEMO / Small double-row connector", "Direct diagonal segments start at cavity centers. Pin numbers are illustrative.")
    left = connector(s, cat["generic_double_04"], 88, 182, 1.35, "A / generic_double_04")
    right = connector(s, cat["generic_single_04"], 690, 157, 1.3, "B / generic_single_04")
    b = demo["branches"][0]
    dim(s, 204, 673, 119, b["length_mm"])
    for i, w in enumerate(b["wires"]):
        y = 176+i*46
        wire(s, [left[w["from"]["pin"]], (290, y), (595, y), right[w["to"]["pin"]]], w["color"], f"wire-{i+1}", (350, y-7))
    s.text(88, 397, "Illustrative connections: A1-B1, A2-B2, A3-B3, A4-B4", 10)
    s.text(88, 421, "No manufacturing dimensions, material specification or tolerance is defined.", 9, LIGHT)
    return s


def y_branch(demo, cat):
    s = frame()
    heading(s, "FICTIONAL DEMO / Shared-connector Y harness", "A shared housing does not mean its separate conductors are electrically joined.")
    shared = connector(s, cat["generic_double_08"], 67, 186, 1.2, "S / generic_double_08")
    upper = connector(s, cat["generic_single_04"], 690, 104, .96, "U / generic_single_04")
    lower = connector(s, cat["generic_single_04"], 690, 315, .96, "L / generic_single_04")
    dim(s, 352, 664, 111, demo["branches"][0]["length_mm"])
    dim(s, 352, 664, 441, demo["branches"][1]["length_mm"])
    n = 0
    for branch_index, branch in enumerate(demo["branches"]):
        destination = upper if branch_index == 0 else lower
        for i, w in enumerate(branch["wires"]):
            trunk_y = 222+n*17
            end = destination[w["to"]["pin"]]
            wire(s, [shared[w["from"]["pin"]], (262, trunk_y), (320, trunk_y),
                     (488, end[1]), end], w["color"], f"wire-{n+1}", (530, end[1]-6))
            n += 1
    s.text(67, 464, "Unused cavities have no outgoing wire. Branch lengths do not define a shared-trunk length.", 9, LIGHT)
    return s


def ribbon_fanout(demo, cat):
    s = frame()
    heading(s, "FICTIONAL DEMO / More than eight ribbon contacts", "Fanout begins at the shell edge. Internal cavity-to-edge paths are intentionally unspecified.")
    a = cat["generic_ribbon_12"]
    connector(s, a, 60, 169, .94, "A / generic_ribbon_12")
    connector(s, a, 706, 169, .94, "B / generic_ribbon_12")
    b = demo["branches"][0]
    dim(s, 172, 667, 111, b["length_mm"])
    for i, w in enumerate(b["wires"]):
        edge_y = 185+i*12
        y = 146+i*24
        wire(s, [(60+.94*(a["size"][0]-3), edge_y), (283, y),
                 (566, y), (706+.94*3, edge_y)], w["color"], f"wire-{i+1}", (377, y-5))
        s.text(309, y-5, w["from"]["pin"], 8, role="connection-pin")
        s.text(533, y-5, w["to"]["pin"], 8, role="connection-pin")
    s.text(60, 461, "Numbers beside the parallel conductors specify the fictional connection mapping, not a hidden shell route.", 9, LIGHT)
    return s


def circular_expanded(demo, cat):
    s = frame()
    heading(s, "FICTIONAL DEMO / Four circular contacts expanded", "The main diagram expands contacts into one row; the separate face view shows a fictional pin order.")
    s.text(170, 143, "C / expanded contact row", 10)
    s.line([(166, 157), (584, 157)], color=LIGHT)
    b = demo["branches"][0]
    for i, w in enumerate(b["wires"]):
        x = 194+i*112
        s.circle(x, 177, 7, width=1.2)
        s.text(x-3, 164, w["from"]["pin"], 9)
        wire(s, [(x, 184), (x, 338)], w["color"], f"wire-{i+1}", (x+9, 256))
        # Rotate each independent ferrule as a complete primitive group.
        s.place(as_scene(cat["generic_ferrule"]), x+15.6, 333.45, .65, 90)
        s.text(x-8, 414, f"F{i+1}", 9)
    s.line([(133, 184), (133, 338)], color=LIGHT, width=.7)
    s.line([(128, 184), (138, 184)], color=LIGHT)
    s.line([(128, 338), (138, 338)], color=LIGHT)
    s.text(81, 264, f'{b["length_mm"]} mm', 9)
    s.text(645, 143, "C / illustrative face", 10)
    connector(s, cat["generic_circular_04"], 652, 171, 1.1)
    s.text(641, 318, "Pin order applies only", 9, LIGHT)
    s.text(641, 332, "to this fictional example.", 9, LIGHT)
    s.text(170, 455, "Four separate generic_ferrule ends; no common electrical node is implied.", 9, LIGHT)
    return s


BUILDERS = {"small_double_row": small_double, "y_branch": y_branch,
            "ribbon_fanout": ribbon_fanout, "circular_expanded": circular_expanded}

# The renderer has four fixed layouts. Fail closed if the fixture's topology
# changes instead of rendering a different connector or endpoint silently.
TOPOLOGIES = {
    "small_double_row": (
        {"A": "generic_double_04", "B": "generic_single_04"},
        [[("A", n, "B", n) for n in range(1, 5)]]),
    "y_branch": (
        {"S": "generic_double_08", "U": "generic_single_04", "L": "generic_single_04"},
        [[("S", p, "U", n) for n, p in enumerate((1, 3, 5), 1)],
         [("S", p, "L", n) for n, p in enumerate((2, 4, 6), 1)]]),
    "ribbon_fanout": (
        {"A": "generic_ribbon_12", "B": "generic_ribbon_12"},
        [[("A", n, "B", n) for n in range(1, 13)]]),
    "circular_expanded": (
        {"C": "generic_circular_04", **{f"F{n}": "generic_ferrule" for n in range(1, 5)}},
        [[("C", n, f"F{n}", 1) for n in range(1, 5)]]),
}


def validate_fixture(data, cat):
    if data.get("schema_version") != "1.0" or data.get("fictional") is not True:
        raise ValueError("The demonstration requires schema_version 1.0 and fictional=true")
    if data.get("metadata") != {key: "" for key in METADATA}:
        raise ValueError("All eight metadata values must stay blank in this public demonstration")
    if [d["id"] for d in data["demos"]] != list(BUILDERS):
        raise ValueError("Only the four bundled demonstration layouts are supported")
    expected_counts = [4, 6, 12, 4]
    for demo, expected in zip(data["demos"], expected_counts):
        if demo["style"] != demo["id"]:
            raise ValueError("Demo style must match its supported layout ID")
        expected_connectors, expected_routes = TOPOLOGIES[demo["id"]]
        models = {c["id"]: c["asset"] for c in demo["connectors"]}
        if models != expected_connectors or len(models) != len(demo["connectors"]):
            raise ValueError("Changing the fixed connector layout requires a renderer update")
        routes = [[(w["from"]["connector"], w["from"]["pin"],
                    w["to"]["connector"], w["to"]["pin"])
                   for w in branch["wires"]] for branch in demo["branches"]]
        if routes != expected_routes:
            raise ValueError("Changing the fixed connection topology requires a renderer update")
        connectors = {key: cat[model] for key, model in models.items()}
        all_wires = []
        for branch in demo["branches"]:
            if (type(branch["length_mm"]) not in (int, float)
                    or not math.isfinite(branch["length_mm"]) or branch["length_mm"] <= 0):
                raise ValueError("Fictional length_mm must be positive")
            all_wires.extend(branch["wires"])
            for w in branch["wires"]:
                if w["color"] not in COLORS:
                    raise ValueError("Unsupported demonstration color")
                for key in ("from", "to"):
                    end = w[key]
                    if (type(end["pin"]) is not int
                            or end["pin"] not in {p["number"] for p in connectors[end["connector"]]["pins"]}):
                        raise ValueError("Unknown fixture pin")
        if len(all_wires) != expected:
            raise ValueError("This bounded layout does not support a different wire count")


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="demo-output", help="Output directory, relative to the package root unless absolute")
    parser.add_argument("--font", default=os.environ.get("CABLE_DRAWING_FONT"), help="Optional TrueType font path (or CABLE_DRAWING_FONT); default: built-in Helvetica")
    args = parser.parse_args()
    out = Path(args.output).expanduser()
    if not out.is_absolute():
        out = ROOT / out
    out = out.resolve()
    font = "Helvetica"
    if args.font:
        font = "DemoFont"
        pdfmetrics.registerFont(TTFont(font, str(Path(args.font).expanduser())))
    fixture = json.loads((ROOT / "examples/fictional/synthetic.json").read_text(encoding="utf-8"))
    cat = catalog()
    validate_fixture(fixture, cat)
    for dirname in ("assets/connectors", "templates", "examples/fictional"):
        (out/dirname).mkdir(parents=True, exist_ok=True)
    files = []
    for key, a in cat.items():
        base = out/"assets/connectors"/key
        dump(base.with_suffix(".json"), a)
        svg(base.with_suffix(".svg"), as_scene(a))
        dxf(base.with_suffix(".dxf"), as_scene(a))
        files.extend(base.with_suffix(ext) for ext in (".json", ".svg", ".dxf"))
    blank = frame()
    pdf(out/"templates/blank_frame.pdf", [blank], font)
    svg(out/"templates/blank_frame.svg", blank)
    files.extend(out/"templates"/name for name in ("blank_frame.pdf", "blank_frame.svg"))
    examples = out/"examples/fictional"
    dump(examples/"synthetic.json", fixture)
    scenes = [BUILDERS[d["id"]](d, cat) for d in fixture["demos"]]
    booklet = examples/"demo_booklet.pdf"
    pdf(booklet, scenes, font)
    files.extend((booklet, examples/"synthetic.json"))
    reader = PdfReader(booklet)
    for i, (demo, scene) in enumerate(zip(fixture["demos"], scenes)):
        base = examples/demo["id"]
        writer = PdfWriter()
        writer.add_page(reader.pages[i])
        writer.add_metadata({"/Title": "", "/Author": "", "/Subject": "", "/Creator": "Fictional schematic demo generator"})
        with base.with_suffix(".pdf").open("wb") as stream:
            writer.write(stream)
        svg(base.with_suffix(".svg"), scene)
        files.extend((base.with_suffix(".pdf"), base.with_suffix(".svg")))
    dump(out/"manifest.json", {
        "schema_version": "1.0", "fictional": True,
        "scope": "four_bounded_schematic_demos_only",
        "asset_count": len(cat), "demo_count": len(scenes),
        "generated_files": [{"path": p.relative_to(out).as_posix(),
                             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(files)],
        "font_policy": "built_in_Helvetica_or_user_supplied_TrueType_no_path_recorded",
    })
    print(f"Generated {len(cat)} original schematic assets, a blank frame and {len(scenes)} fictional demos.")


if __name__ == "__main__":
    main()
