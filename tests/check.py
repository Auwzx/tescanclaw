"""Start a hidden KLayout test process. Never attach to another running server."""
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / "vendor/KlayoutClaw/tests")]
import tescanclaw as tc
from check_klayout_gui import call, check_gui, require, in_test_view


def ready(proc):
    until = time.monotonic() + 50
    while time.monotonic() < until:
        if proc.poll() is not None:
            raise RuntimeError(f"Editor exited early: {proc.returncode}")
        try:
            with socket.create_connection(("127.0.0.1", 8765), 1):
                break
        except OSError:
            time.sleep(0.25)
    else:
        raise RuntimeError("Editor MCP did not start within 50 s")
    pong = call("ping")
    require(pong.get("pid") == proc.pid and pong.get("status") == "ok",
            "Unexpected server PID or ping failure")
    print("PASS ping", proc.pid, flush=True)


def check_technology(folder):
    name = "TESCANCLAW_CHECK"
    require(call("create_layout", name=name, dbu=0.001)["top_cell"] == name, "create_layout")
    require(name in call("get_layout_info")["cells"], "active cell")
    code = (tc.SKILL / "scripts/technology.py").read_text(encoding="utf-8")
    code += f"\nfolder = {str(folder)!r}\nlyp = {str(tc.SKILL / 'assets/tescan.lyp')!r}\n"
    code += (root / "tests/readback.py").read_text(encoding="utf-8")
    details = in_test_view(name, code)
    require(details.get("verified") == ["gds", "oas"], str(details))
    xml = ET.parse(folder / "roundtrip.lyp")
    layers = [(p.findtext("name"), m.findtext("source"), m)
              for p in xml.findall("properties") for m in p.findall("group-members")]
    require(len(layers) == 5, f"Unexpected LYP members: {len(layers)}")
    expected = {("Graphic", "0/1@1"), ("Graphic", "1/1@1"), ("Marker", "0/2@1"),
                ("Technologic", "0/3@1 #0..1000"), ("Technologic", "1/3@1 #0..1000")}
    require({(g, s) for g, s, _ in layers} == expected, "LYP layer sources differ")
    for group, src, m in layers:
        require(m.findtext("visible") == "true", "Layer hidden: " + src)
        if group == "Technologic":
            color = "#0000ff" if src.startswith("1/") else "#ff0000"
            require(m.findtext("frame-color").lower() == color and not m.findtext("fill-color")
                    and m.findtext("dither-pattern") == "I1", "Exposure styling: " + ET.tostring(m, encoding="unicode"))
    print("PASS Tescan EBL, Marker, Origin, Exposure, LAYERS, GDS/OAS and LYP", flush=True)
    in_test_view(name, "result = {}")
    require(call("close_layout_view", mode="current")["closed"] == 1, "close test panel")


def main():
    require(tc.SETTINGS.exists(), "Run setup.cmd first")
    require(os.getenv("KLAYOUT_MCP_URL") == "http://127.0.0.1:8765/mcp", "Run via check.cmd")
    with tempfile.TemporaryDirectory(dir=tc.RUN, prefix="check ") as tmp:
        folder = Path(tmp)
        profile = folder / "profile"
        for name in ("pymacros", "salt/Tescan"):
            shutil.copytree(tc.PROFILE / name, profile / name)
        tc.PROFILE = profile
        proc = tc.launch(hidden=True)
        try:
            ready(proc)
            check_gui(workers_from_server_env="PYTHON_PATH" in tc.environment())
            check_technology(folder)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=15)
    print("PASS isolated editor closed")


if __name__ == "__main__":
    main()
