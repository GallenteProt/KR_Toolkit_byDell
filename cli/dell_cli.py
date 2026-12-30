"""DayZ tools for terminal use and agent automation."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import knowledge


MODULE_RUNNERS = {
    "p3d-info": ("p3d-parser", "py3d", ("info",)),
    "p3d-validate": ("p3d-parser", "py3d", ("validate",)),
    "p3d-diff": ("p3d-parser", "py3d", ("diff",)),
    "p3d-preflight": ("dayz-model-preflight", "dayz_model_preflight", ("check",), "p3d-parser"),
    "animation": ("dayz-animation-formats", "dayz_animation_formats", ("inspect",)),
    "navmesh": ("dayz-navmesh-compare", "compare_navmesh.py", ()),
    "layout-preview": ("dayz-layout-viewer", "build_viewer.py", (), "dayz-ui-lab"),
    "layout-check": ("dayz-ui-lab", "dayz_ui_lab/parse.py", ()),
    "layout-ids": ("dayz-ui-lab", "dayz_ui_lab/widget_ids.py", ("derive",)),
    "layout-diff": ("dayz-ui-lab", "dayz_ui_lab/diff.py", ()),
    "layout-scenario": ("dayz-ui-lab", "dayz_ui_lab/render.py", ()),
    "p3d-to-glb": ("p3d-gltf-viewer", "dayz_3d_viewer", ("p3d-to-glb",), "p3d-parser"),
    "rvmat-inspect": ("p3d-gltf-viewer", "dayz_3d_viewer", ("parse-rvmat",), "p3d-parser"),
    "p3d-html": ("p3d-gltf-viewer", "dayz_3d_viewer", ("build-viewer",), "p3d-parser"),
    "odol-inspect": ("dayz-odol-strict", "dayz_odol_strict", ("inspect",)),
    "odol-diff": ("dayz-odol-strict", "dayz_odol_strict", ("diff",)),
    "remesh": ("dayz-auto-remesh", "dayz_auto_remesh", ("run",)),
    "remesh-gate": ("dayz-auto-remesh", "dayz_auto_remesh", ("gate",)),
    "terrain-builder": ("dayz-terrain-builder-runner", "tbrunner.py", ()),
    "knowledge-chunk": ("mod-knowledge-tools", "tools/kb/chunk.py", ()),
}


@dataclass(frozen=True)
class ExternalTool:
    environment: str
    entry: str
    runner: str = "exe"
    arguments: tuple[str, ...] = ()
    usage: str = ""


EXTERNAL_TOOLS = {
    "world-craft-build": ExternalTool("DELL_WORLD_CRAFT_BUILD", "world_craft_real.exe",
                                      usage="<source-or-project> <output> <mapping.dze> [mods...] [--map-id ID]"),
    "map-convert": ExternalTool("DELL_MAP_CONVERTER", "dzconv.exe"),
    "asset-collision": ExternalTool("DELL_ASSET_WORKBENCH_ROOT",
                                    "tools/workbench.py", "python", ("prepare-collision",)),
    "asset-texture-check": ExternalTool("DELL_ASSET_WORKBENCH_ROOT",
                                        "tools/workbench.py", "python", ("texture-check",)),
    "vehicle-proxy-audit": ExternalTool("DELL_VEHICLE_PROXY_ROOT",
                                       "scripts/vehicle_proxy_contract.py", "python", ("audit",)),
    "vehicle-proxy-preview": ExternalTool("DELL_VEHICLE_PROXY_ROOT",
                                         "scripts/vehicle_proxy_contract.py", "python", ("preview",)),
    "model-catalog": ExternalTool("DELL_MODEL_CATALOG_ROOT", "tools/catalog.mjs", "node"),
    "model-extract": ExternalTool("DELL_MODEL_CATALOG_ROOT", "tools/extract-p3d.mjs", "node",
                                  usage="<archive.pbo> <output-directory>"),
    "layout-framework": ExternalTool("DELL_LAYOUT_STUDIO_ROOT",
                                     "apps/layoutstudio/tools/framework-export.mjs", "node",
                                     usage="Read one import or export request as JSON from stdin."),
    "layout-forge": ExternalTool("DELL_AGENTIC_SCRIPTS", "layout_forge.py", "python",
                                 usage="health | inspect | apply | preview | verify"),
    "pbo-catalog": ExternalTool("DELL_AGENTIC_SCRIPTS", "pbo_catalog.py", "python"),
    "semantic-index": ExternalTool("DELL_AGENTIC_SCRIPTS", "semantic_index.py", "python"),
    "cpg-bridge": ExternalTool("DELL_AGENTIC_SCRIPTS", "cpg_bridge.py", "python"),
    "enforce-lsp": ExternalTool("DELL_ENFORCE_LSP_EXE", "enforce-script-lsp.exe", usage="Start the LSP over stdio."),
    "testbench": ExternalTool("DELL_TESTBENCH_ROOT", "tools/run-tests.ps1", "powershell",
                               usage="<PowerShell parameters from the DZ Testbench README>"),
    "workshop": ExternalTool("DELL_WORKSHOP_EXE", "dell-dayz-publisher.exe"),
    "observer-build": ExternalTool("DELL_WORLD_OBSERVER_ROOT", "tools/build_pbo.py", "python",
                                   usage="Build the PBO from the explicitly configured World Observer checkout."),
    "server-admin-headless": ExternalTool("DELL_SERVER_ADMIN_ROOT", "app/launcher.mjs", "node",
                                           ("--headless",), "Start the configured server-admin agent."),
}

TOOLKIT_COMMANDS = ("validate", "pbo-diff", "log-check")
KR_COMMANDS = {
    "kr-build": "ProjectBuilder.exe",
    "kr-unpack": "PboUnpacker.exe",
    "kr-model": "ModelConverter.exe",
    "kr-texture": "TextureConverter.exe",
    "kr-debinarize": "DeBinarizer.exe",
    "kr-imageset": "ImagesetEditor.exe",
    "kr-texture-edit": "TextureEditor.exe",
    "kr-animation": "AnmConverter.exe",
    "kr-sound": "SoundConverter.exe",
    "kr-sign": "AddonSigner.exe",
}
DESCRIPTIONS = {
    "validate": "Static addon validation for Enforce, config, UI and materials",
    "pbo-diff": "Compare the contents of two uncompressed PBOs",
    "log-check": "Analyze an existing DayZ script log",
    "p3d-info": "Inspect MLOD structure, LODs and materials",
    "p3d-validate": "Validate an MLOD model",
    "p3d-diff": "Compare two MLOD models",
    "p3d-preflight": "Validate an MLOD model against a project contract",
    "animation": "Inspect RTM or SEAnim",
    "navmesh": "Compare TESM 6 / DNAV 11 navigation meshes",
    "layout-preview": "Export a .layout preview to HTML",
    "layout-check": "Parse and check a .layout file",
    "layout-ids": "Report widget IDs for a .layout file",
    "layout-diff": "Compare structured UI reports",
    "layout-scenario": "Render a bounded offline layout scenario and emit its report",
    "p3d-to-glb": "Convert a local MLOD model to glTF or GLB",
    "rvmat-inspect": "Read material stages and references from RVMAT files",
    "p3d-html": "Generate an HTML preview for a local MLOD model",
    "odol-inspect": "Inspect an ODOL model with a locally supplied reader",
    "odol-diff": "Compare two strict ODOL anatomy reports",
    "remesh": "Run the existing headless remesh pipeline",
    "remesh-gate": "Check remesh geometry against acceptance limits",
    "terrain-builder": "Operate an explicitly selected Terrain Builder instance",
    "knowledge-chunk": "Split local Markdown into JSONL and SQL sections",
    "knowledge": "Find and read local Knowledge Pack documents with line numbers",
    "vanilla": "Find vanilla declarations in local scripts or a YADZ Diff index",
    "runtime-status": "Check the configured DayZ runtime MCP bridge",
    "runtime-stdio": "Relay stdio to the configured DayZ runtime MCP",
    "qts": "Call the installed KR QTS command line",
    "kr-build": "Build a DayZ addon from source using KR Project Builder",
    "kr-unpack": "Extract a PBO using KR PBO Unpacker",
    "kr-model": "Convert ODOL to MLOD using KR Model Converter",
    "kr-texture": "Convert PAA and EDDS using KR Texture Converter",
    "kr-debinarize": "Make binary configs readable using KR DeBinarizer",
    "kr-imageset": "Work with texture atlases using KR Imageset Editor",
    "kr-texture-edit": "Process textures using KR Texture Editor",
    "kr-animation": "Convert ANM and TXA using KR ANM Converter",
    "kr-sound": "Convert WAV to OGG using KR Sound Converter",
    "kr-sign": "Sign a PBO using KR Addon Signer",
    "world-craft-build": "Run the World Craft headless build example",
    "map-convert": "Run the map-viewer dzconv terrain converter",
    "asset-collision": "Generate collision geometry through the local Asset Workbench",
    "asset-texture-check": "Check textures and materials through Asset Workbench",
    "vehicle-proxy-audit": "Audit vehicle proxies against a local manifest",
    "vehicle-proxy-preview": "Generate a vehicle proxy inspection preview",
    "model-catalog": "Build the model catalog from local model/config data",
    "model-extract": "Extract only P3D entries from a local PBO",
    "layout-framework": "Import or export through the LayoutStudio portable framework",
    "layout-forge": "Use the existing Dell Layout Forge command adapter",
    "pbo-catalog": "Find addon dependencies in the existing PBO index",
    "semantic-index": "Index and query local mod source symbols",
    "cpg-bridge": "Query a project-scoped Enforce graph through its CLI adapter",
    "enforce-lsp": "Run the installed Enforce language server over stdio",
    "testbench": "Run the existing DZ Testbench against a selected DayZServer setup",
    "workshop": "Validate or publish through the installed Dell Workshop Publisher",
    "observer-build": "Build a World Observer PBO from its local checkout",
    "server-admin-headless": "Run the existing locally configured server administration agent",
}

HERE = Path(__file__).resolve().parent
VANILLA_SCANNER_DIR = "modules/dayz-script-validator/source/scripts"
YADZ_LOOKUP_ENTRY = "modules/dayz-diff-lookup/source/scripts/dayz_diff.mjs"
CLI_COMMANDS = {
    "list": "List commands and descriptions",
    "doctor": "Report available backends and configured paths as JSON",
    "describe": "Describe a command without running its backend",
}

REPORT_CONTRACTS = {
    "validate": {
        "output": "stdout_json", "alternate_output_option": "--terse",
        "exit_codes": {0: "PASS", 1: "FAIL", 2: "WARN"},
        "fields": ["status", "errors", "warnings", "info.skipped_checks"],
        "evidence": "static_analysis_only",
    },
    "pbo-diff": {
        "output": "json_file", "output_option": "--out", "requires_new_file": True,
        "exit_codes": {0: "report_written_not_necessarily_equal", 1: "comparison_error", 2: "usage_error"},
        "fields": ["only_old", "only_new", "differing", "differing_not_ignored", "props_equal"],
        "evidence": "artifact_comparison_only",
    },
    "log-check": {
        "output": "stdout_json",
        "exit_codes": {0: "clean_warnings_or_unproven", 1: "fail_current_addon", 2: "dependency_issue_read_only"},
        "fields": ["verdict", "evidence_current", "freshness", "compile_side", "compile_claim_allowed"],
        "evidence": "correlate_log_with_actual_run_and_side",
    },
}


def toolkit_root():
    return Path(os.environ.get("DELL_DAYZ_TOOLS_ROOT", HERE / "dayz-tools")).expanduser().resolve()


def kr_executable(name):
    root = os.environ.get("DELL_KR_TOOLKIT_ROOT")
    if not root and os.environ.get("LOCALAPPDATA"):
        root = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "KR DevToolkit"
    if root and (Path(root) / name).is_file():
        return Path(root) / name
    return shutil.which(name)


def qts_executable():
    root = os.environ.get("DELL_KR_QTS_EXE")
    if root:
        path = Path(root).expanduser()
        path = path.with_name("qtsctl.exe") if path.name.casefold() == "kr_qts.exe" else path
        return path.resolve() if path.is_file() else None
    executable = shutil.which("qtsctl.exe")
    if executable:
        return executable
    sibling = HERE.parent.parent / "KR_QTS" / "qtsctl.exe"
    return sibling if sibling.is_file() else None


def configured_executable(value):
    path = Path(value).expanduser()
    if path.is_file():
        return path.absolute()
    if path.name == value:
        return shutil.which(value)
    return None


def node_executable():
    if os.environ.get("DELL_NODE_EXE"):
        return configured_executable(os.environ["DELL_NODE_EXE"])
    bundled = HERE / "node/node.exe"
    return bundled if bundled.is_file() else shutil.which("node")


def external_entry(tool):
    configured = os.environ.get(tool.environment)
    if tool.runner == "exe":
        entry = Path(configured) if configured else shutil.which(tool.entry)
        return Path(entry).resolve() if entry and Path(entry).is_file() else None
    if not configured:
        return None
    entry = (Path(configured) / tool.entry).resolve()
    return entry if entry.is_file() else None


def external_runner(tool):
    if tool.runner == "exe":
        return [], None
    if tool.runner == "python":
        python = configured_executable(os.environ.get("DELL_TOOLS_PYTHON") or sys.executable)
        return ([str(python)], None) if python else (None, "Configure DELL_TOOLS_PYTHON.")
    if tool.runner == "node":
        node = node_executable()
        return ([str(node)], None) if node else (None, "Configure DELL_NODE_EXE.")
    shell = shutil.which("pwsh") or shutil.which("powershell")
    return ([shell, "-NoProfile", "-File"], None) if shell else (None, "Install pwsh or powershell and add it to PATH.")


def module_entry(name, root):
    module, entry, *_ = MODULE_RUNNERS[name]
    source = root / "modules" / module / "source"
    return source / (entry if entry.endswith(".py") else f"{entry}/__main__.py")


def backend(name, root):
    if name in TOOLKIT_COMMANDS:
        entry = root / "toolkit.py"
        return [sys.executable, str(entry), name] if entry.is_file() else None
    if name in MODULE_RUNNERS:
        if not module_entry(name, root).is_file():
            return None
        return [sys.executable, str(Path(__file__).resolve()), "_module", str(root), name]
    if name in KR_COMMANDS:
        executable = kr_executable(KR_COMMANDS[name])
    elif name == "qts":
        executable = qts_executable()
    else:
        return None
    return [str(executable)] if executable else None


def _discoverable(check):
    # Path errors can contain configured values. Discovery emits only stable identifiers.
    try:
        return bool(check())
    except (OSError, ValueError, RuntimeError, TypeError):
        return False


def describe(name):
    """Report default route prerequisites, not backend health or argument validity.

    Route fields contain only static dispatch metadata, never a resolved argv.
    Configuration targets name prerequisites and their normal configuration sources.
    A required target needs a local input from one of those sources for the active route.
    """
    configuration = []
    missing = []

    def config(target, environment, *, options=(), required=False, fallbacks=()):
        configuration.append({
            "target": target, "environment": environment, "options": list(options),
            "required": required, "fallbacks": list(fallbacks),
        })

    def check(target, probe):
        if not _discoverable(probe):
            missing.append(target)

    kind, entry, runner, arguments = "builtin", None, "python", ()
    if name in EXTERNAL_TOOLS:
        tool = EXTERNAL_TOOLS[name]
        kind, entry, runner, arguments = "external", tool.entry, tool.runner, tool.arguments
        config("entry", tool.environment, required=runner != "exe",
               fallbacks=("PATH",) if runner == "exe" else ())
        check("entry", lambda: external_entry(tool) is not None)
        if runner == "python":
            config("runner", "DELL_TOOLS_PYTHON", fallbacks=("current Python",))
        elif runner == "node":
            config("runner", "DELL_NODE_EXE", fallbacks=("bundled Node.js", "PATH"))
        elif runner == "powershell":
            config("runner", None, fallbacks=("pwsh on PATH", "powershell on PATH"))
        check("runner", lambda: external_runner(tool)[0] is not None)
    elif name in (*TOOLKIT_COMMANDS, *MODULE_RUNNERS):
        kind, entry = "toolkit", "toolkit.py"
        arguments = (name,)
        if name in MODULE_RUNNERS:
            kind, entry = "module", module_entry(name, Path()).as_posix()
            arguments = MODULE_RUNNERS[name][2]
        config("entry", "DELL_DAYZ_TOOLS_ROOT", fallbacks=("bundled dayz-tools",))
        check("entry", lambda: backend(name, toolkit_root()) is not None)
        if name == "odol-inspect":
            config("reader", "DAYZ_ODOL_BACKEND_ROOT", options=("--backend-root",), required=True)
            check("reader", lambda: os.environ.get("DAYZ_ODOL_BACKEND_ROOT")
                  and Path(os.environ["DAYZ_ODOL_BACKEND_ROOT"]).is_dir())
    elif name in KR_COMMANDS:
        kind, entry, runner = "kr", KR_COMMANDS[name], "exe"
        config("entry", "DELL_KR_TOOLKIT_ROOT", fallbacks=("LOCALAPPDATA/Programs/KR DevToolkit", "PATH"))
        check("entry", lambda: kr_executable(entry))
    elif name == "qts":
        kind, entry, runner = "qts", "qtsctl.exe", "exe"
        config("entry", "DELL_KR_QTS_EXE", fallbacks=("PATH", "sibling KR_QTS"))
        check("entry", qts_executable)
    elif name == "knowledge":
        config("knowledge_pack", "DAYZ_KNOWLEDGE_PACK_HOME", options=("--root",),
               fallbacks=("bundled section: dell", "knowledge configure"))
        if not knowledge.DELL_DOCS.is_dir():
            check("knowledge_pack", lambda: knowledge.pack_root(None))
    elif name == "vanilla":
        yadz = os.environ.get("YADZ_DIFF_HOME")
        config("entry", "DELL_DAYZ_TOOLS_ROOT", fallbacks=("bundled dayz-tools",))
        config("vanilla_scripts", "DAYZ_VANILLA_ROOT", options=("--root",), required=not yadz)
        config("yadz_index", "YADZ_DIFF_HOME", options=("--yadz-root",), required=bool(yadz))
        config("runner", "DELL_NODE_EXE", fallbacks=("bundled Node.js", "PATH"))
        if yadz:
            kind, entry, runner = "yadz", YADZ_LOOKUP_ENTRY, "node"
            check("entry", lambda: (toolkit_root() / entry).is_file())
            check("runner", node_executable)
            check("yadz_index", lambda: (Path(yadz).resolve() / "dist/api.json").is_file())
        else:
            entry = f"{VANILLA_SCANNER_DIR}/build_vanilla_index.py"
            scripts = os.environ.get("DAYZ_VANILLA_ROOT")

            def scanner_found():
                root = toolkit_root()
                return (root / entry).is_file() and (
                    root / VANILLA_SCANNER_DIR / "shared/method_recognition.py").is_file()

            check("entry", scanner_found)
            check("vanilla_scripts", lambda: scripts and Path(scripts).resolve().is_dir())
    elif name in ("runtime-status", "runtime-stdio"):
        kind, runner = "runtime", "profile"
        config("profile", "DELL_RUNTIME_PROFILE", options=("--profile",), required=True)
        profile = os.environ.get("DELL_RUNTIME_PROFILE")
        check("profile", lambda: profile and Path(profile).expanduser().resolve().is_file())

    return {
        "schema_version": 1,
        "command": name,
        "description": DESCRIPTIONS[name] if name in DESCRIPTIONS else CLI_COMMANDS[name],
        "route": {"kind": kind, "entry": entry, "runner": runner, "arguments": list(arguments)},
        "availability": {"available": not missing, "missing": missing},
        "configuration": configuration,
        **({"report": REPORT_CONTRACTS[name]} if name in REPORT_CONTRACTS else {}),
    }


def describe_cli(arguments):
    class DescribeParser(argparse.ArgumentParser):
        def error(self, message):
            # argparse otherwise echoes arbitrary unrecognized arguments verbatim.
            super().error("expected a public command and --json; use DellTools.cmd list --json")

    # Keep legacy root help and list output unchanged.
    parser = DescribeParser(prog="DellTools.cmd describe", description=CLI_COMMANDS["describe"],
                            allow_abbrev=False)
    parser.add_argument("command", help="A command from list, or list, doctor, describe")
    parser.add_argument("--json", required=True, action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args(arguments)
    if args.command not in DESCRIPTIONS and args.command not in CLI_COMMANDS:
        parser.error("unknown command")
    print(json.dumps(describe(args.command), indent=2))
    return 0


def doctor(root):
    def available_file(path):
        return str(path) if path and Path(path).expanduser().is_file() else None

    def available_directory(path):
        return str(path) if path and Path(path).expanduser().is_dir() else None

    return {
        "dayz_tools": available_file(root / "toolkit.py"),
        "modules": {key: available_file(module_entry(key, root)) for key in MODULE_RUNNERS},
        "kr_tools": {key: available_file(kr_executable(name)) for key, name in KR_COMMANDS.items()},
        "qts": available_file(qts_executable()),
        "node": available_file(node_executable()),
        "vanilla_root": available_directory(os.environ.get("DAYZ_VANILLA_ROOT") or os.environ.get("YADZ_DIFF_HOME")),
        "runtime_profile": available_file(os.environ.get("DELL_RUNTIME_PROFILE")),
        "knowledge_root": available_directory(knowledge.configured_root()),
        "external_tools": {
            key: {"configuration": tool.environment,
                  "entry_found": external_entry(tool) is not None,
                  "runner_found": external_runner(tool)[0] is not None}
            for key, tool in EXTERNAL_TOOLS.items()
        },
    }


def run_backend(name, command, arguments):
    try:
        return subprocess.run([*command, *arguments]).returncode
    except OSError as error:
        print(f"{name}: could not launch backend {command[0]}: {error}", file=sys.stderr)
        return 127


def run_module(toolkit: Path, action: str, arguments: list[str]):
    import runpy

    module, entry, prefix, *dependencies = MODULE_RUNNERS[action]
    root = toolkit / "modules"
    source = root / module / "source"
    sys.path[:0] = [str(source), *(str(root / name / "source") for name in dependencies)]
    sys.argv = [entry, *prefix, *arguments]
    if entry.endswith(".py"):
        script = source / entry
        sys.path.insert(0, str(script.parent))
        runpy.run_path(str(script), run_name="__main__")
    else:
        runpy.run_module(entry, run_name="__main__", alter_sys=True)


def vanilla(root: Path, query: str, toolkit: Path) -> list:
    scripts = toolkit / VANILLA_SCANNER_DIR
    sys.path.insert(0, str(scripts))
    import build_vanilla_index as scanner
    from shared.method_recognition import collect_method_signature

    terms = query.casefold().split(".", 1)
    if not all(terms) or not root.is_dir():
        raise ValueError("Укажите папку vanilla scripts и имя класса или Class.Method.")
    results = []
    # Older external toolkits only expose the path-based scanner.
    scan_text = getattr(scanner, "scan_text", None)
    needle = terms[-1]
    for path in sorted(root.rglob("*.c")):
        raw = path.read_text(encoding="utf-8", errors="replace")
        if needle not in raw.casefold():
            continue
        relative = path.relative_to(root).as_posix()
        declarations = scan_text(raw, relative) if scan_text else scanner.scan_file(path, relative)
        lines = raw.splitlines()
        for kind in ("classes", "methods", "members"):
            for entry in declarations[kind]:
                name = entry["name"]
                owner = entry.get("owner", "")
                if len(terms) == 2 and owner.casefold() != terms[0]:
                    continue
                if needle not in name.casefold():
                    continue
                number = entry["line"]
                declaration = lines[number - 1].strip()
                if kind == "methods":
                    declaration = collect_method_signature(lines, number - 1)[0].strip()
                results.append({
                    "symbol": f"{owner}.{name}" if owner else name,
                    "kind": kind, "file": str(path), "line": number,
                    "declaration": declaration,
                })
    results.sort(key=lambda result: (
        result["symbol"].rsplit(".", 1)[-1].casefold() != needle,
        result["kind"] != "classes", result["symbol"].casefold(),
    ))
    return results[:50]


def profile_command(profile: Path) -> list[str]:
    data = json.loads(profile.read_text(encoding="utf-8-sig"))
    command = data.get("command") if isinstance(data, dict) else None
    args = data.get("args", []) if isinstance(data, dict) else []
    if not isinstance(command, str) or not command or not isinstance(args, list):
        raise ValueError("Профиль MCP должен содержать command и массив args.")
    if not all(isinstance(arg, str) for arg in args):
        raise ValueError("Аргументы профиля MCP должны быть строками.")
    return [command, *args]


def mcp_probe(profile: Path) -> dict:
    from queue import Empty, Queue
    from threading import Thread
    import time

    deadline = time.monotonic() + 20
    responses = Queue()
    with subprocess.Popen(profile_command(profile), cwd=profile.resolve().parent,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as process:
        def read_responses():
            try:
                for line in process.stdout:
                    responses.put(line)
            except (OSError, UnicodeError) as error:
                responses.put(error)
            finally:
                responses.put(None)

        Thread(target=read_responses, daemon=True).start()

        def request(method, params=None, request_id=None):
            message = {"jsonrpc": "2.0", "method": method}
            if params is not None:
                message["params"] = params
            if request_id is not None:
                message["id"] = request_id
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            if request_id is None:
                return None
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Runtime MCP не ответил за 20 секунд.")
                try:
                    line = responses.get(timeout=remaining)
                except Empty as error:
                    raise TimeoutError("Runtime MCP не ответил за 20 секунд.") from error
                if line is None:
                    raise ValueError("Runtime MCP завершился до ответа.")
                if isinstance(line, Exception):
                    raise ValueError(f"Не удалось прочитать ответ Runtime MCP: {line}") from line
                try:
                    reply = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"Некорректный JSON от Runtime MCP ({method}): {error}") from error
                if not isinstance(reply, dict):
                    raise ValueError(f"Ответ Runtime MCP ({method}) должен быть JSON-объектом.")
                if reply.get("id") != request_id:
                    continue
                if "error" in reply:
                    error = reply["error"]
                    message = error.get("message") if isinstance(error, dict) else None
                    raise ValueError(message or f"Ошибка Runtime MCP ({method}).")
                result = reply.get("result")
                if not isinstance(result, dict):
                    raise ValueError(f"Ответ Runtime MCP ({method}) должен содержать объект result.")
                return result

        try:
            server = request("initialize", {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "KR DevToolkit by Dell", "version": "0.1.0"},
            }, 1)
            request("notifications/initialized")
            tools = request("tools/list", {}, 2).get("tools")
            if not isinstance(tools, list) or any(
                not isinstance(tool, dict) or not isinstance(tool.get("name"), str) for tool in tools
            ):
                raise ValueError("Ответ Runtime MCP (tools/list) должен содержать массив tools с именами инструментов.")
            names = [tool["name"] for tool in tools]
            bridge = request("tools/call", {"name": "bridge_status", "arguments": {}}, 3) if "bridge_status" in names else None
            return {"server": server, "tools": names, "bridge_status": bridge}
        finally:
            try:
                process.stdin.close()
            except BrokenPipeError:
                pass
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()


def run_module_cli(arguments):
    runner = argparse.ArgumentParser()
    runner.add_argument("toolkit", type=Path)
    runner.add_argument("tool", choices=MODULE_RUNNERS)
    runner.add_argument("arguments", nargs=argparse.REMAINDER)
    internal = runner.parse_args(arguments)
    try:
        run_module(internal.toolkit, internal.tool, internal.arguments)
    except (OSError, ImportError) as error:
        print(str(error), file=sys.stderr)
        return 127
    return 0


def print_top_level_help():
    descriptions = {**CLI_COMMANDS, **DESCRIPTIONS}
    groups = (
        ("Discovery and reference", (*CLI_COMMANDS, "knowledge", "vanilla")),
        ("Validation and runtime", (*TOOLKIT_COMMANDS, "runtime-status", "runtime-stdio")),
        ("Bundled asset, UI, terrain and knowledge tools", MODULE_RUNNERS),
        ("KR DevToolkit and QTS", ("qts", *KR_COMMANDS)),
        ("Optional local backends", EXTERNAL_TOOLS),
    )
    print(f"""usage: DellTools.cmd <command> [arguments]
       DellTools.cmd -h | --help | -help

{__doc__}
Use it to inspect DayZ mods and assets, validate changes, and route commands to existing local tools.

Getting started (run from your project directory):
  DellTools.cmd list --json                  List backend and tool commands as JSON.
  DellTools.cmd describe <command> --json    Inspect a route without running its backend.
  DellTools.cmd doctor                      Check which local entries are available.
  DellTools.cmd <command> --help             Show command help (may invoke its backend).

Bundled workflow guide (no setup required):
  DellTools.cmd knowledge show dell/agent-workflows.md --line 1 --lines 30

Command catalog ({len(DESCRIPTIONS)} tool commands plus {len(CLI_COMMANDS)} discovery commands):""")
    width = max(map(len, descriptions))
    for title, names in groups:
        print(f"\n{title}:")
        for name in names:
            print(f"  {name:<{width}}  {descriptions[name]}")


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments in (["-h"], ["--help"], ["-help"]):
        print_top_level_help()
        return 0
    if arguments and arguments[0] == "describe":
        return describe_cli(arguments[1:])
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    if arguments and arguments[0] == "_module":
        return run_module_cli(arguments[1:])
    if arguments and arguments[0] in EXTERNAL_TOOLS:
        name, *rest = arguments
        tool = EXTERNAL_TOOLS[name]
        entry = external_entry(tool)
        runner, runner_hint = external_runner(tool)
        if rest in (["--help"], ["-h"]) and (tool.usage or entry is None or runner is None):
            print(f"{name}: {DESCRIPTIONS[name]}")
            print(f"Configure {tool.environment} for the local backend.")
            if runner_hint:
                print(runner_hint)
            if tool.usage:
                print(tool.usage)
            return 0
        if entry is None:
            print(f"{name}: backend not found. Configure {tool.environment}.", file=sys.stderr)
            return 127
        if runner is None:
            print(f"{name}: backend runner not found. {runner_hint}", file=sys.stderr)
            return 127
        return run_backend(name, [*runner, str(entry), *tool.arguments], rest)
    if arguments and arguments[0] in (*TOOLKIT_COMMANDS, *MODULE_RUNNERS, *KR_COMMANDS, "qts"):
        name, *rest = arguments
        if name == "knowledge-chunk" and rest in (["--help"], ["-h"]):
            print("knowledge-chunk <local-markdown.md>  # writes .jsonl and .sql next to the file")
            return 0
        root = toolkit_root()
        command = backend(name, root)
        if not command:
            variable = "DELL_KR_QTS_EXE" if name == "qts" else (
                "DELL_KR_TOOLKIT_ROOT" if name in KR_COMMANDS else "DELL_DAYZ_TOOLS_ROOT")
            print(f"{name}: backend not found. Configure {variable}.", file=sys.stderr)
            return 127
        if name == "qts" and rest == ["--help"]:
            rest = ["help"]
        return run_backend(name, command, rest)

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    listing = commands.add_parser("list", help=CLI_COMMANDS["list"], description=CLI_COMMANDS["list"])
    listing.add_argument("--json", action="store_true", help="Emit only machine-readable JSON")
    commands.add_parser("doctor", help=CLI_COMMANDS["doctor"], description=CLI_COMMANDS["doctor"])
    knowledge.add_parser(commands)
    search = commands.add_parser("vanilla", help=DESCRIPTIONS["vanilla"], description=DESCRIPTIONS["vanilla"])
    search.add_argument("query")
    source = search.add_mutually_exclusive_group()
    source.add_argument("--root", type=Path, help="Local vanilla scripts directory")
    source.add_argument("--yadz-root", type=Path, help="YADZ directory containing dist/api.json")
    for name in ("runtime-status", "runtime-stdio"):
        command = commands.add_parser(name, help=DESCRIPTIONS[name], description=DESCRIPTIONS[name])
        command.add_argument("--profile", type=Path, help="JSON stdio profile or DELL_RUNTIME_PROFILE")
    for name in (*TOOLKIT_COMMANDS, *MODULE_RUNNERS, *KR_COMMANDS, *EXTERNAL_TOOLS, "qts"):
        commands.add_parser(name, help=DESCRIPTIONS[name])
    args = parser.parse_args(arguments)
    try:
        if args.action == "list":
            inventory = []
            for name, text in DESCRIPTIONS.items():
                item = {"command": name, "description": text}
                if name in EXTERNAL_TOOLS:
                    item["configuration"] = EXTERNAL_TOOLS[name].environment
                inventory.append(item)
            if args.json:
                print(json.dumps(inventory, indent=2))
            else:
                for item in inventory:
                    print(f"{item['command']:<18} {item['description']}")
            return 0
        if args.action == "doctor":
            print(json.dumps(doctor(toolkit_root()), indent=2))
            return 0
        if args.action == "knowledge":
            print(json.dumps(knowledge.execute(args), indent=2, ensure_ascii=False))
            return 0
        if args.action == "vanilla":
            root = toolkit_root()
            yadz = args.yadz_root or (os.environ.get("YADZ_DIFF_HOME") if not args.root else None)
            if yadz:
                node = node_executable()
                if not node:
                    raise ValueError("Node.js is required for a YADZ Diff index. Configure DELL_NODE_EXE.")
                lookup = root / YADZ_LOOKUP_ENTRY
                if not lookup.is_file():
                    raise ValueError("YADZ Diff backend not found. Configure DELL_DAYZ_TOOLS_ROOT.")
                action = "member" if "." in args.query else "search"
                env = dict(os.environ, YADZ_DIFF_HOME=str(Path(yadz).resolve()))
                return subprocess.run([str(node), str(lookup), action, args.query], env=env).returncode
            scripts = args.root or os.environ.get("DAYZ_VANILLA_ROOT")
            if not scripts:
                raise ValueError("Set --root to local vanilla scripts, or use --yadz-root.")
            print(json.dumps(vanilla(Path(scripts).resolve(), args.query, root), indent=2, ensure_ascii=False))
            return 0
        profile = args.profile or os.environ.get("DELL_RUNTIME_PROFILE")
        if not profile:
            raise ValueError("Set --profile or DELL_RUNTIME_PROFILE to a local stdio profile.")
        profile = Path(profile).expanduser().resolve()
        if args.action == "runtime-stdio":
            return subprocess.run(profile_command(profile), cwd=profile.parent).returncode
        result = mcp_probe(profile)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(args.action == "runtime-status" and
                   (result["bridge_status"] is None or result["bridge_status"].get("isError", False)))
    except (OSError, ValueError, ImportError, KeyError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    raise SystemExit(main())
