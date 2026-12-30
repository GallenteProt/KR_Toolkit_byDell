"""Build the portable Dell CLI or the KR launcher installer."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / "gui-source"
DESKTOP = GUI / "desktop"
LAUNCHER = DESKTOP / "dev_toolkit"
CLI = ROOT / "cli"
TOOLS = (
    "dayz-script-validator", "dayz-pbo-diff", "dayz-vehicle-proxy-contract", "script-log-check",
    "p3d-parser", "dayz-animation-formats", "dayz-model-preflight",
    "dayz-navmesh-compare", "dayz-layout-viewer", "dayz-ui-lab",
    "p3d-gltf-viewer", "dayz-odol-strict", "dayz-auto-remesh",
    "dayz-terrain-builder-runner", "mod-knowledge-tools",
)
CONFIG = "modules/agent-dev-skills/source/skills/dayz-dev/references/runtime-config.json"


def build(args):
    build_dir = args.build_dir.resolve()
    build_dir.mkdir(parents=True, exist_ok=True)
    if args.cli_only:
        app = build_dir / "KR-Dell-CLI"
        app.mkdir()
    else:
        app = build_dir / "dist/KRDevToolkitDell"
        subprocess.run([
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--windowed",
            "--name", app.name, "--distpath", str(app.parent),
            "--workpath", str(build_dir / "obj"), "--specpath", str(build_dir),
            "--paths", str(DESKTOP), "--paths", str(LAUNCHER),
            "--add-data", f"{DESKTOP / 'icons'}:icons", "--collect-data", "qfluentwidgets",
            str(LAUNCHER / "entry.py"),
        ], check=True)
    resources = app / "dell"
    resources.mkdir()
    shutil.copy2(CLI / "DellTools.cmd", app)
    shutil.copy2(CLI / "Install-DellTools.ps1", app)
    shutil.copy2(CLI / "dell_cli.py", resources)
    shutil.copy2(CLI / "knowledge.py", resources)
    shutil.copytree(CLI / "knowledge-local", resources / "knowledge-local")
    shutil.copy2(ROOT / "AGENTS.md", app)
    shutil.copy2(ROOT / "docs/Dell.md", app / "Dell.md")
    shutil.copy2(ROOT / "docs/CLI-REFERENCE.md", app)
    shutil.copy2(GUI / "LICENSE", resources / "GUI-LICENSE.txt")
    shutil.copy2(ROOT / "THIRD_PARTY_NOTICES.txt", resources)
    shutil.copytree(ROOT / "licenses", resources / "licenses")

    with ZipFile(args.python_zip) as archive:
        archive.extractall(resources / "python")
    # Allow imports next to each backend script and from the explicit PBO reader path.
    for path in (resources / "python").glob("python*._pth"):
        path.unlink()
    with ZipFile(args.node_zip) as archive:
        node = resources / "node"
        node.mkdir()
        for filename in ("node.exe", "LICENSE"):
            member = next(name for name in archive.namelist() if name.split("/")[1:] == [filename])
            (node / filename).write_bytes(archive.read(member))

    checkout = args.dayz_tools.resolve()
    tools = resources / "dayz-tools"
    for name in ("toolkit.py", "LICENSE", "catalog/workspaces.json"):
        source = checkout / name
        if name == "LICENSE" and not source.is_file():
            continue
        target = tools / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    for name in TOOLS:
        source = f"modules/{name}/source"
        shutil.copytree(checkout / source, tools / source,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "fixtures", "tests"))
    diff = "modules/dayz-diff-lookup/source/scripts"
    (tools / diff).mkdir(parents=True)
    for name in ("dayz_diff.mjs", "runtime_config.mjs"):
        shutil.copy2(checkout / diff / name, tools / diff / name)
    config = tools / "modules/dayz-diff-lookup/dayz-dev/references/runtime-config.json"
    config.parent.mkdir(parents=True)
    shutil.copy2(checkout / CONFIG, config)

    args.output.mkdir(parents=True, exist_ok=True)
    if args.cli_only:
        archive = args.output.resolve() / "KR-DevToolkit-by-Dell-CLI-0.1.4-x64"
        shutil.make_archive(str(archive), "zip", app.parent, app.name)
        return
    subprocess.run([
        str(args.iscc.resolve()), f"/O{args.output.resolve()}", f"/DBundle={app}",
        str(ROOT / "installer/Dell.iss"),
    ], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("build-dir", "dayz-tools", "python-zip", "node-zip", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--iscc", type=Path)
    parser.add_argument("--cli-only", action="store_true")
    args = parser.parse_args()
    if not args.cli_only and args.iscc is None:
        parser.error("--iscc is required for the launcher installer")
    build(args)
