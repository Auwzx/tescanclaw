"""Run in KLayout's Python interpreter. Coordinates and lengths are in µm."""
import math
import pya


def hollow_exposures(view):
    """Restore border-only defaults after LYP load and before saving new layer properties."""
    it = view.begin_layers()
    seen = []
    while not it.at_end():
        node = it.current()
        if str(node.source).split(" ")[0] in ("0/3@1", "1/3@1"):
            props = node.dup()
            props.lower_hier_level = 0
            props.upper_hier_level = 1000
            props.visible = True
            props.dither_pattern = 1
            props.clear_fill_color()
            view.set_layer_properties(it, props)
            seen.append(node.source_layer)
        it.next()
    if sorted(seen) != [0, 1]:
        raise ValueError("Check missing or duplicate Technologic members in LYP")
    view.show_all_cells()


def _variant(layout, name, args):
    lib = pya.Library.library_by_name("Tescan")
    if lib is None:
        raise RuntimeError("Load Tescan EBL before creating the layout.")
    decl = lib.layout().pcell_declaration(name)
    if decl is None or len(decl.get_parameters()) != len(args):
        raise RuntimeError("Check the installed Tescan PCell signature for " + name)
    return layout.add_pcell_variant(lib, decl.id(), args)


def place_origins(layout, cell, center=(50, 50), size=0.1):
    """Insert in a fresh top cell, together with the fixed markers."""
    if size <= 0:
        raise ValueError("Origin size must be positive")
    for i in (0, 1):
        params = [pya.LayerInfo(i, 3), pya.DPoint(-size / 2, 0), size, size]
        vid = _variant(layout, "Origin", params)
        # Two integer arguments to DTrans select rotation/mirror in pya.
        cell.insert(pya.DCellInstArray(vid, pya.DTrans(pya.DVector(*center))))


def place_exposures(layout, cell, margin=5, marker=(0, 2)):
    """Insert both Exposures once. Return world bounds in DBU. Use None to omit markers."""
    if margin < 0:
        raise ValueError("Margin cannot be negative")
    pad = math.ceil(margin / layout.dbu - 1e-9)
    bounds = []
    for i in (0, 1):
        layer = layout.find_layer(i, 1)
        if layer is None or cell.bbox_per_layer(layer).empty():
            raise ValueError(f"Missing Graphic {i}/1")
        b = cell.bbox_per_layer(layer)
        if i == 0 and marker is not None:
            m = layout.find_layer(*marker)
            if m is None or cell.bbox_per_layer(m).empty():
                raise ValueError("Missing markers. Use marker=None only if explicitly omitted.")
            b = b + cell.bbox_per_layer(m)
        side = max(b.width(), b.height()) + 2 * pad
        x = (b.left + b.right - side) // 2
        y = (b.bottom + b.top - side) // 2
        bounds.append(pya.Box(x, y, x + side, y + side))
    for i, box in enumerate(bounds):
        w = box.width() * layout.dbu
        params = [pya.LayerInfo(i, 3), pya.DPoint(w, w), w, w, w, w, str(i)]
        vid = _variant(layout, "Exposure", params)
        cell.insert(pya.CellInstArray(vid, pya.Trans(box.left, box.bottom)))
    return bounds
