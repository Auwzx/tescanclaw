# Executed in the disposable editor panel by tests/check.py.
import os
from tescanformat import LAYERS


def verify(ok, message):
    if not ok:
        raise ValueError(message)


verify("Tescan EBL" in pya.Technology.technology_names(), "Tescan technology missing")
_layout_view.active_cellview().technology = "Tescan EBL"
_layout_view.load_layer_props(lyp)
markers = [pya.Box(x - 5000, y - 5000, x + 5000, y + 5000)
           for x, y in [(50000, 50000), (50000, -50000), (-50000, -50000)]]
for box in markers:
    _top_cell.shapes(_layout.layer(0, 2)).insert(box)
place_origins(_layout, _top_cell)
verify(len(list(_top_cell.each_inst())) == 2, "Two initial Origins expected")
# Synthetic test rectangles for asymmetric bounding boxes. No sample or user file is needed.
graphics = [pya.Box(-1000, 2000, 65000, 4000), pya.Box(-200000, -80000, 200000, 80000)]
for i, box in enumerate(graphics):
    _top_cell.shapes(_layout.layer(i, 1)).insert(box)
expected = [pya.Box(-60000, -65000, 70000, 65000), pya.Box(-205000, -205000, 205000, 205000)]
verify(place_exposures(_layout, _top_cell) == expected, "Incorrect Exposure bounds")
live = list(_top_cell.each_inst())
verify(len(live) == 4 and all(i.is_pcell() for i in live), "Expected four live PCells")
_layout_view.show_all_cells()
output = os.path.join(folder, "roundtrip")
hollow_exposures(_layout_view)
_layout_view.save_layer_props(output + ".lyp")
_layout_view.load_layer_props(output + ".lyp")
hollow_exposures(_layout_view)
seen = []
it = _layout_view.begin_layers()
while not it.at_end():
    node = it.current()
    if node.source_datatype == 3 and node.source_layer in (0, 1):
        seen.append(node.source_layer)
        original_color = node.frame_color
        for color in [0x2aa198, original_color]:
            copy = node.dup()
            copy.frame_color = color
            _layout_view.set_layer_properties(it, copy)
            verify(it.current().frame_color & 0xffffff == color & 0xffffff,
                   f"Layer RGB mismatch: {hex(it.current().frame_color)} vs {hex(color)}")
        for visible in [False, True]:
            copy = node.dup()
            copy.visible = visible
            _layout_view.set_layer_properties(it, copy)
            verify(it.current().visible == visible, "Layer toggle")
    it.next()
verify(sorted(seen) == [0, 1], "Duplicate or hidden layers")
verified = []
for fmt in ["gds", "oas"]:
    path = output + "." + fmt
    _layout.write(path)
    ly = pya.Layout()
    ly.read(path)
    top = ly.top_cell()
    verify(ly.dbu == 0.001 and len(list(top.each_inst())) == 4, "Lost hierarchy in " + fmt)
    actual = [s.bbox() for s in top.shapes(ly.find_layer(0, 2)).each()]
    verify(len(actual) == 3 and all(b in actual for b in markers), "Marker bounds")
    for i in (0, 1):
        verify(top.bbox_per_layer(ly.find_layer(i, 1)) == graphics[i], "Graphic " + fmt)
        iterator = top.begin_shapes_rec(ly.find_layer(i, 3))
        origins, exposures = [], []
        while not iterator.at_end():
            shape = iterator.shape()
            box = shape.bbox().transformed(iterator.trans())
            if shape.is_polygon() or shape.is_box():
                exposures.append((box, str(shape.property(LAYERS))))
            elif shape.is_path() and box.width() + box.height() > 0:
                origins.append(box)
            iterator.next()
        verify(exposures == [(expected[i], str(i))], f"{fmt} exposure {i}: {exposures}")
        verify(len(origins) == 2 and all(b.center() == pya.Point(50000, 50000)
               and b.width() + b.height() == 100 for b in origins), f"{fmt} Origin {i}: {list(map(str, origins))}")
    verified.append(fmt)
result = {"verified": verified}
