"""Portable Windows setup and launcher. Core setup uses only Python 3.11+."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
from datetime import datetime

if sys.version_info < (3, 11):
    sys.exit("Python 3.11+ required. Install 64-bit Python 3.11, then retry.")
import tomllib

ROOT = Path(__file__).resolve().parent
RUN = ROOT / ".runtime"
PROFILE = RUN / "KLayoutHome"
SKILL = ROOT / "skills" / "tescanclaw"
SETTINGS = RUN / "launcher.json"
SERVER = ROOT / "config" / "klayoutclaw.toml"
WORKER = RUN / "worker" / "Scripts" / "python.exe"


def find_editor(explicit=None):
    if explicit:
        paths = [Path(explicit)]
    else:
        paths = []
        if SETTINGS.is_file():
            paths.append(Path(json.loads(SETTINGS.read_text("utf-8"))["editor"]))
        for key in ("APPDATA", "LOCALAPPDATA", "ProgramFiles"):
            if os.getenv(key):
                paths.append(Path(os.environ[key]) / "KLayout" / "klayout_app.exe")
        if exe := shutil.which("klayout_app.exe"):
            paths.append(Path(exe))
    for p in paths:
        if p.is_file() and p.name.lower() == "klayout_app.exe":
            return p.resolve()
    raise ValueError('Cannot locate KLayout editor. Run setup.cmd --klayout "D:\\...\\klayout_app.exe"')


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def plan_config(config):
    data = config.read_bytes() if config.exists() else b""
    current = tomllib.loads(data.decode("utf-8-sig"))
    block = SERVER.read_bytes()
    desired = tomllib.loads(block.decode())["mcp_servers"]["klayoutclaw"]
    servers = current.get("mcp_servers", {})
    if "klayoutclaw" in servers:
        item = servers["klayoutclaw"]
        if (item.get("url") != desired["url"] or item.get("enabled") is False
                or "command" in item):
            raise ValueError(f"Conflicting or disabled klayoutclaw entry in {config}. Review it first.")
        return None
    result = data + (b"\n\n" if data else b"") + block
    parsed = tomllib.loads(result.decode("utf-8-sig"))
    if parsed["mcp_servers"]["klayoutclaw"] != desired:
        raise ValueError("Cannot append MCP configuration safely")
    return result


def skill_files(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def install_codex(home, target, replace=False):
    config = home / "config.toml"
    new_config = plan_config(config)
    if config.is_symlink() or target.is_symlink() or (target.exists() and target.resolve() != target.absolute()):
        raise ValueError(f"Check linked Skill destination: {target}")
    changed = not target.exists() or skill_files(target) != skill_files(SKILL)
    if changed and target.exists() and not replace:
        raise ValueError(f"Existing Skill differs: {target}. Review before using --replace-skill.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    if changed:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as staging:
            staged = Path(staging) / "tescanclaw"
            shutil.copytree(SKILL, staged, ignore=shutil.ignore_patterns("__pycache__"))
            backup = None
            if target.exists():
                backup = target.parent.parent / "tescanclaw-backups" / stamp
                backup.parent.mkdir(parents=True, exist_ok=True)
                target.rename(backup)
                print("Skill backup:", backup)
            try:
                staged.rename(target)
            except OSError:
                if backup:
                    backup.rename(target)
                raise
    if new_config is not None:
        if config.exists():
            backup = home / f"config.toml.tescanclaw-{stamp}.bak"
            shutil.copy2(config, backup)
            print("Config backup:", backup)
        atomic_write(config, new_config)
    print("Skill:", target)
    print("MCP:", config)


def setup(args):
    editor = find_editor(args.klayout)
    if not args.no_codex:
        home = (args.codex_home or Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")).resolve()
        target = home / "skills" / "tescanclaw"
        modern = Path.home() / ".agents" / "skills" / "tescanclaw"
        if not args.codex_home and not os.getenv("CODEX_HOME") and modern.exists():
            if target.exists():
                raise ValueError(f"Two existing Skill folders. Resolve the duplicate: {target} and {modern}")
            target = modern
        install_codex(home, target, args.replace_skill)
    for src, dst in (("KlayoutClaw/pymacros", "pymacros"), ("Tescan", "salt/Tescan")):
        shutil.copytree(ROOT / "vendor" / src, PROFILE / dst, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    atomic_write(SETTINGS, json.dumps({"editor": str(editor)}).encode())
    print("Editor:", editor)
    print("KLAYOUT_HOME:", PROFILE)
    print("Ready. Run launch.cmd, restart Codex and open a new chat.")


def environment():
    tmp = RUN / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, KLAYOUT_HOME=str(PROFILE), KLAYOUT_MCP_BIND="127.0.0.1",
               KLAYOUT_MCP_URL="http://127.0.0.1:8765/mcp", TEMP=str(tmp), TMP=str(tmp),
               PYTHONDONTWRITEBYTECODE="1", NO_PROXY="127.0.0.1,localhost")
    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHON_PATH", "KLAYOUT_PATH"):
        env.pop(key, None)
    if WORKER.is_file() and (RUN / "worker.ready").is_file():
        env["PYTHON_PATH"] = str(WORKER)
    return env


def launch(hidden=False):
    if not SETTINGS.exists():
        raise ValueError("Run setup.cmd first.")
    editor = find_editor()
    with socket.socket() as sock:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", 8765))
        except OSError as exc:
            raise RuntimeError("Cannot bind 127.0.0.1:8765. Check for another running editor or service.") from exc
    startup = None
    if hidden and os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    return subprocess.Popen([str(editor), "-e"], cwd=editor.parent,
                            env=environment(), startupinfo=startup)


def install_workers():
    env = environment()
    ready = RUN / "worker.ready"
    ready.unlink(missing_ok=True)
    subprocess.run([sys.executable, "-m", "venv", str(RUN / "worker")], env=env, check=True)
    subprocess.run([str(WORKER), "-m", "pip", "install", "--no-cache-dir",
                    "--only-binary=:all:", "-r", str(ROOT / "config/workers.txt")], env=env, check=True)
    subprocess.run([str(WORKER), "-c", "import klayout.db, numpy, scipy, skimage, gdstk, shapely"],
                   env=env, check=True)
    ready.touch()
    print("Workers ready. Restart via launch.cmd.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("setup")
    init.add_argument("--klayout", type=Path)
    init.add_argument("--no-codex", action="store_true")
    init.add_argument("--codex-home", type=Path)
    init.add_argument("--replace-skill", action="store_true")
    sub.add_parser("launch")
    sub.add_parser("workers")
    sub.add_parser("check")
    args = parser.parse_args()
    if args.action == "setup":
        setup(args)
    elif args.action == "launch":
        print("KLayout PID:", launch().pid)
    elif args.action == "workers":
        install_workers()
    elif args.action == "check":
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tests/check.py")],
                       env=environment(), check=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"ERROR: {exc}")
