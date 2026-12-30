"""Offline tests for agent command discovery."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


DELL = Path(__file__).resolve().parents[1] / "cli"
sys.path.insert(0, str(DELL))
import dell_cli


class AgentDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.toolkit = self.root / "toolkit"
        self.enterContext(patch.dict(os.environ, {
            "DELL_DAYZ_TOOLS_ROOT": str(self.toolkit),
            "DELL_KR_QTS_EXE": str(self.root / "missing-qts.exe"),
            "DELL_KR_TOOLKIT_ROOT": str(self.root / "kr"),
            "DELL_NODE_EXE": str(self.root / "missing-node.exe"),
            "LOCALAPPDATA": str(self.root / "appdata"),
        }, clear=True))
        self.which = self.enterContext(patch.object(dell_cli.shutil, "which", return_value=None))
        for target in ("subprocess.run", "subprocess.Popen", "run_backend", "run_module", "mcp_probe",
                       "profile_command", "vanilla", "knowledge.execute"):
            self.enterContext(patch(f"dell_cli.{target}", side_effect=AssertionError(f"launched {target}")))

    def touch(self, path, contents=""):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        return str(path)

    def cli(self, *arguments):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                status = dell_cli.main(arguments)
            except SystemExit as exc:
                status = exc.code
        return status, out.getvalue(), err.getvalue()

    def describe(self, command):
        before = dict(os.environ)
        status, out, err = self.cli("describe", command, "--json")
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(dict(os.environ), before)
        result = json.loads(out)
        fields = {"schema_version", "command", "description", "route", "availability", "configuration"}
        if command in {"validate", "pbo-diff", "log-check"}:
            fields.add("report")
        self.assertEqual(set(result), fields)
        self.assertEqual((result["schema_version"], result["command"]), (1, command))
        self.assertEqual(set(result["route"]), {"kind", "entry", "runner", "arguments"})
        self.assertEqual(set(result["availability"]), {"available", "missing"})
        self.assertEqual(result["availability"]["available"], not result["availability"]["missing"])
        for item in result["configuration"]:
            self.assertEqual(set(item), {"target", "environment", "options", "required", "fallbacks"})
        self.assertNotIn(str(self.root).replace("\\", "\\\\"), out)
        return result

    def test_every_listed_command_has_a_descriptor_without_changing_list(self):
        expected = [{"command": name, "description": text, **(
            {"configuration": dell_cli.EXTERNAL_TOOLS[name].environment} if name in dell_cli.EXTERNAL_TOOLS else {}
        )} for name, text in dell_cli.DESCRIPTIONS.items()]
        self.assertEqual(self.cli("list", "--json"), (0, json.dumps(expected, indent=2) + "\n", ""))
        for item in expected:
            with self.subTest(command=item["command"]):
                result = self.describe(item["command"])
                self.assertEqual(result["description"], item["description"])
                if "configuration" in item:
                    self.assertEqual(result["configuration"][0]["environment"], item["configuration"])
        for name in ("list", "doctor", "describe"):
            self.assertEqual(self.describe(name)["route"]["kind"], "builtin")

    def test_top_level_help_aliases_show_full_catalog_without_probing_backends(self):
        before = dict(os.environ)
        with patch.object(dell_cli, "toolkit_root", side_effect=AssertionError("resolved toolkit")), \
             patch.object(dell_cli, "external_entry", side_effect=AssertionError("resolved external entry")):
            result = self.cli("--help")
            self.assertEqual(self.cli("-h"), result)
            self.assertEqual(self.cli("-help"), result)
        status, out, err = result
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(dict(os.environ), before)
        self.which.assert_not_called()
        self.assertIn("DayZ tools for terminal use and agent automation", out)
        self.assertIn("Getting started", out)
        self.assertIn("DellTools.cmd describe <command> --json", out)
        self.assertIn("DellTools.cmd knowledge show dell/agent-workflows.md --line 1 --lines 30", out)
        self.assertIn("56 tool commands plus 3 discovery commands", out)
        rows = [line.strip().split(maxsplit=1) for line in out.splitlines()
                if line.startswith("  ") and not line.lstrip().startswith("DellTools.cmd")]
        expected = {**dell_cli.CLI_COMMANDS, **dell_cli.DESCRIPTIONS}
        self.assertEqual(len(rows), len(expected))
        self.assertEqual(dict(rows), expected)

    def test_parser_errors_and_local_help(self):
        for arguments in (("describe",), ("describe", "list"), ("describe", "list", "--j"),
                          ("describe", "unknown-secret", "--json"), ("describe", "_module", "--json"),
                          ("describe", "list", "--json", "--extra=unknown-secret")):
            with self.subTest(arguments=arguments):
                status, out, err = self.cli(*arguments)
                self.assertEqual((status, out), (2, ""))
                self.assertIn("usage: DellTools.cmd describe", err)
                self.assertNotIn("unknown-secret", err)
        descriptions = {**dell_cli.CLI_COMMANDS, **dell_cli.DESCRIPTIONS}
        for name in ("list", "doctor", "describe", "vanilla", "runtime-status", "runtime-stdio"):
            with self.subTest(command=name):
                status, out, err = self.cli(name, "--help")
                self.assertEqual((status, err), (0, ""))
                self.assertIn(descriptions[name], out)
        self.assertEqual(self.cli()[0], 2)
        self.assertEqual(self.cli("knowledge-chunk", "--help"), (
            0, "knowledge-chunk <local-markdown.md>  # writes .jsonl and .sql next to the file\n", ""))

    def test_backend_help_and_other_arguments_keep_their_native_routes(self):
        for name, args, forwarded in (
            ("validate", ("--help",), ["--help"]),
            ("qts", ("--help",), ["help"]),
            ("qts", ("-help", "pack"), ["-help", "pack"]),
            ("kr-build", ("project with spaces", "--", "-h"), ["project with spaces", "--", "-h"]),
        ):
            with self.subTest(command=name, args=args), \
                 patch.object(dell_cli, "backend", return_value=["fake.exe"]) as resolve, \
                 patch.object(dell_cli, "run_backend", return_value=17) as run:
                self.assertEqual(self.cli(name, *args), (17, "", ""))
                resolve.assert_called_once_with(name, self.toolkit)
                run.assert_called_once_with(name, ["fake.exe"], forwarded)
        self.assertEqual(self.cli("kr-build", "--help")[0], 127)

    def test_toolkit_module_kr_and_qts_resolve_as_ordinary_routes(self):
        for name, kind, entry, runner, arguments in (
            ("validate", "toolkit", "toolkit.py", "python", ["validate"]),
            ("p3d-preflight", "module", "modules/dayz-model-preflight/source/dayz_model_preflight/__main__.py",
             "python", ["check"]),
            ("kr-build", "kr", "ProjectBuilder.exe", "exe", []),
            ("qts", "qts", "qtsctl.exe", "exe", []),
        ):
            with self.subTest(command=name):
                result = self.describe(name)
                self.assertEqual(result["route"], {"kind": kind, "entry": entry, "runner": runner,
                                                   "arguments": arguments})
                self.assertEqual(result["availability"]["missing"], ["entry"])
                root = self.toolkit if kind in ("toolkit", "module") else self.root / "kr"
                if kind == "qts":
                    os.environ["DELL_KR_QTS_EXE"] = str(root / "KR_QTS.exe")
                self.touch(root / entry)
                self.assertTrue(self.describe(name)["availability"]["available"])

    def test_external_entry_and_runner_match_doctor_without_leaking_paths(self):
        name = "asset-collision"
        result = self.describe(name)
        self.assertEqual(result["route"], {"kind": "external", "entry": "tools/workbench.py", "runner": "python",
                                           "arguments": ["prepare-collision"]})
        self.assertTrue(result["configuration"][0]["required"])
        self.assertEqual(result["availability"]["missing"], ["entry"])
        os.environ["DELL_ASSET_WORKBENCH_ROOT"] = str(self.root)
        self.touch(self.root / "tools/workbench.py", "raise AssertionError('do not load')")
        os.environ["DELL_TOOLS_PYTHON"] = str(self.root / "missing-python.exe")
        self.assertEqual(self.describe(name)["availability"]["missing"], ["runner"])
        status, out, err = self.cli("doctor")
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(json.loads(out)["external_tools"][name], {
            "configuration": "DELL_ASSET_WORKBENCH_ROOT", "entry_found": True, "runner_found": False,
        })
        os.environ["DELL_TOOLS_PYTHON"] = self.touch(self.root / "python.exe")
        self.assertTrue(self.describe(name)["availability"]["available"])
        self.which.side_effect = lambda entry: str(self.root / entry) if entry == "dzconv.exe" else None
        self.touch(self.root / "dzconv.exe")
        self.assertTrue(self.describe("map-convert")["availability"]["available"])
        os.environ["DELL_MAP_CONVERTER"] = str(self.root / "missing-converter.exe")
        self.assertEqual(self.describe("map-convert")["availability"]["missing"], ["entry"])

    def test_runtime_profile_contents_are_not_read(self):
        for name in ("runtime-status", "runtime-stdio"):
            with self.subTest(command=name), patch.dict(os.environ):
                self.assertEqual(self.describe(name)["availability"]["missing"], ["profile"])
                os.environ["DELL_RUNTIME_PROFILE"] = self.touch(self.root / "profile.json", "PRIVATE_TOKEN")
                with patch.object(Path, "read_text", side_effect=AssertionError("read profile")):
                    result = self.describe(name)
                self.assertTrue(result["availability"]["available"])
                self.assertEqual(result["configuration"][0]["options"], ["--profile"])
                self.assertNotIn("PRIVATE_TOKEN", json.dumps(result))

    def test_vanilla_uses_yadz_instead_of_scripts_when_configured(self):
        scanner = self.toolkit / dell_cli.VANILLA_SCANNER_DIR
        self.touch(scanner / "build_vanilla_index.py")
        self.touch(scanner / "shared/method_recognition.py")
        scripts = self.root / "scripts"
        scripts.mkdir()
        os.environ["DAYZ_VANILLA_ROOT"] = str(scripts)
        self.assertTrue(self.describe("vanilla")["availability"]["available"])
        self.touch(self.toolkit / dell_cli.YADZ_LOOKUP_ENTRY)
        os.environ["YADZ_DIFF_HOME"] = str(self.root / "yadz")
        result = self.describe("vanilla")
        self.assertEqual(result["route"]["kind"], "yadz")
        self.assertEqual(result["availability"]["missing"], ["runner", "yadz_index"])
        os.environ["DELL_NODE_EXE"] = self.touch(self.root / "node.exe")
        self.touch(self.root / "yadz/dist/api.json", "not read or validated")
        self.assertTrue(self.describe("vanilla")["availability"]["available"])

    def test_odol_inspect_checks_reader_but_diff_only_needs_the_module(self):
        inspect = self.describe("odol-inspect")
        self.assertEqual(inspect["availability"]["missing"], ["entry", "reader"])
        self.assertEqual(inspect["configuration"][1]["options"], ["--backend-root"])
        self.touch(self.toolkit / inspect["route"]["entry"])
        self.assertEqual(self.describe("odol-inspect")["availability"]["missing"], ["reader"])
        self.assertTrue(self.describe("odol-diff")["availability"]["available"])
        reader = self.root / "reader"
        reader.mkdir()
        os.environ["DAYZ_ODOL_BACKEND_ROOT"] = str(reader)
        self.assertTrue(self.describe("odol-inspect")["availability"]["available"])

    def test_missing_or_invalid_knowledge_config_is_safe(self):
        settings = self.root / "settings.json"
        with patch.object(dell_cli.knowledge, "settings_file", return_value=settings):
            self.assertTrue(self.describe("knowledge")["availability"]["available"])
            self.touch(settings, json.dumps({"knowledge_root": {"private": "SECRET_TOKEN"}}))
            result = self.describe("knowledge")
            self.assertTrue(result["availability"]["available"])
            self.assertFalse(result["configuration"][0]["required"])
            self.assertNotIn("SECRET_TOKEN", json.dumps(result))
            (self.root / "pack/knowledge").mkdir(parents=True)
            os.environ["DAYZ_KNOWLEDGE_PACK_HOME"] = str(self.root / "pack")
            self.assertTrue(self.describe("knowledge")["availability"]["available"])

    def test_probe_failures_never_print_exception_details(self):
        with patch.object(dell_cli, "external_entry", side_effect=OSError("SECRET_TOKEN")):
            result = self.describe("map-convert")
        self.assertEqual(result["availability"]["missing"], ["entry"])
        self.assertNotIn("SECRET_TOKEN", json.dumps(result))

    def test_workflow_report_contract_distinguishes_exit_from_evidence(self):
        validation = self.describe("validate")["report"]
        self.assertEqual(validation["exit_codes"], {"0": "PASS", "1": "FAIL", "2": "WARN"})
        self.assertEqual(validation["evidence"], "static_analysis_only")
        pbo = self.describe("pbo-diff")["report"]
        self.assertEqual(pbo["output_option"], "--out")
        self.assertTrue(pbo["requires_new_file"])
        self.assertEqual(pbo["exit_codes"]["0"], "report_written_not_necessarily_equal")
        log = self.describe("log-check")["report"]
        self.assertIn("compile_claim_allowed", log["fields"])
        self.assertEqual(log["exit_codes"]["0"], "clean_warnings_or_unproven")


if __name__ == "__main__":
    unittest.main()
