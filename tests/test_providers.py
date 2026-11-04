# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#     "Jinja2==3.1.6",
#     "MarkupSafe==3.0.4",  # Jinja2's transitive dependency
#     "PyYAML==6.0.3",
# ]
# ///

"""Exercise local provider wiring without installing the validation suite.

Execute the pure stubs in demo configs, using their YAML arguments and actual
upstream step outputs. Suite imports, schemas, capability selection, and live
cluster operations remain the suite's integration responsibility.
"""

import argparse
import ast
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from jinja2 import ChainableUndefined, Environment, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
# Every top-level directory with config/ and scripts/ is a provider, so copies
# of this repository with other provider names need no changes here.
PROVIDERS = tuple(sorted(path for path in ROOT.iterdir() if (path / "config").is_dir() and (path / "scripts").is_dir()))

# Exercise both VM and bare-metal local steps, including stubs marked skip in
# integration configs. This deliberately does not reproduce capability gating.
# A provider may omit any of these configs.
DEMO_CONFIGS = (
    "bare_metal",
    "control-plane",
    "iam",
    "vm",
    "image-registry",
    "network",
    "observability",
    "security",
    "storage",
)
# Inputs normally supplied by suite defaults or the operator. Provider settings
# override these, and step outputs are collected from the actual demo scripts.
DEMO_INPUTS = {
    "image_url": "https://example.invalid/demo.raw",
    "image_format": "raw",
    "teardown_flag": "",
}
DEMO_ENV = {
    "IAM_SKIP_TEARDOWN": "false",
    "VM_SKIP_TEARDOWN": "false",
    "BLOCK_STORAGE_SKIP_TEARDOWN": "false",
    "STORAGE_SKIP_TEARDOWN": "false",
}
# These modules need a real cluster or the suite API and must never be executed
# by this harness, even if their YAML skip/requires settings change.
DEFERRED_SCRIPTS = {
    "storage/api.py": "imports the suite storage API",
    "storage/csi_driver.py": "can install or delete cluster resources",
    "storage/setup_cluster.py": "cluster lifecycle",
    "storage/teardown_cluster.py": "cluster lifecycle",
}
DEFERRED_DOMAINS = {"k8s", "slurm", "common"}
CLUSTER_CONFIGS = {"k8s", "slurm"}
# Scaffold stubs report a string starting with this error, directly or through
# common/stub.py's helper, when demo mode is off. Scripts with neither are
# treated as implemented and never run with demo mode off: that would run real
# platform code.
STUB_ERROR = "Not implemented"
STUB_HELPER = "emit_stub"
# Pure stubs not wired into the demo configs still get direct CLI coverage
# when they exist.
EXTRA_CASES = (
    (
        "vm/describe_instance.py",
        ["--instance-id", "dummy-vm-0001", "--region", "demo-region", "--key-file", "/tmp/dummy-key.pem"],
    ),
    ("breakfix/reset_gpus.py", ["--machine-id", "demo-machine-001"]),
)


class StrictChainableUndefined(ChainableUndefined, StrictUndefined):
    """Chain like the suite's ChainableUndefined but fail when rendered.

    `steps.a.b | default(x)` works as in the suite, while a missing value
    without a default fails instead of silently rendering as an empty string.
    """

    __slots__ = ()


# Mirror the filters the suite registers on its argument-rendering environment.
TEMPLATES = Environment(undefined=StrictChainableUndefined, autoescape=False)
TEMPLATES.filters["ternary"] = lambda condition, yes, no="": yes if condition else no
TEMPLATES.filters["tojson"] = json.dumps


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject duplicate YAML keys instead of silently overwriting wiring."""


def unique_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError(f"Duplicate YAML key {key!r} at line {key_node.start_mark.line + 1}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def read_config(path):
    return yaml.load(path.read_text(), Loader=UniqueKeyLoader)


def deferred(script):
    return script.parts[0] in DEFERRED_DOMAINS or script.as_posix() in DEFERRED_SCRIPTS


def parse_script(script):
    return ast.parse(script.read_bytes(), filename=str(script))


def is_stub(script):
    """Detect scaffold stub markers from syntax, independent of quoting style."""
    for node in ast.walk(parse_script(script)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith(STUB_ERROR):
            return True
        if isinstance(node, ast.Call):
            func = node.func
            if (func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)) == STUB_HELPER:
                return True
    return False


def is_entry_point(script):
    """Detect a top-level `if __name__ == "__main__":` guard in any quoting or spacing style."""
    for node in parse_script(script).body:
        if not (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)):
            continue
        if [type(op) for op in node.test.ops] != [ast.Eq]:
            continue
        sides = [node.test.left, *node.test.comparators]
        names = {side.id for side in sides if isinstance(side, ast.Name)}
        values = {side.value for side in sides if isinstance(side, ast.Constant)}
        if names == {"__name__"} and values == {"__main__"}:
            return True
    return False


def render_args(args, context):
    if not isinstance(args, list) or any(not isinstance(arg, str) for arg in args):
        raise TypeError("Command args must be a list of strings")
    rendered = []
    for arg in args:
        # Like the suite, only arguments containing a template are rendered.
        if "{{" not in arg or "}}" not in arg:
            rendered.append(arg)
            continue
        value = TEMPLATES.from_string(arg).render(context)
        if value.strip():
            rendered.append(value)
        # The suite drops empty optional flags, but an empty step output is an
        # error unless the argument explicitly opts in with default(...).
        elif "steps." in arg and "default(" not in arg:
            raise AssertionError(f"Empty upstream step output in argument: {arg}")
    return rendered


# Local behavioral assertions for important producers. This is not a copy of
# the suite's output schemas; downstream argument rendering checks other fields.
REQUIRED_STRINGS = {
    "iam/create_user.py": ("username", "user_id"),
    "control-plane/create_access_key.py": ("username", "access_key_id", "secret_access_key"),
    "control-plane/create_tenant.py": ("tenant_id", "tenant_name"),
    "vm/launch_instance.py": ("instance_id", "public_ip", "key_file", "vpc_id", "key_name"),
    "bare_metal/launch_instance.py": ("instance_id", "public_ip", "key_file", "vpc_id", "key_name"),
    "image-registry/upload_image.py": ("image_id", "storage_bucket"),
    "image-registry/launch_instance.py": ("instance_id", "public_ip"),
    "network/create_vpc.py": ("network_id", "security_group_id"),
    "storage/create_volume.py": ("volume_id", "mount_point", "sentinel_content"),
}


class ProviderChecks(unittest.TestCase):
    def test_script_syntax(self):
        for provider in PROVIDERS:
            scripts = list((provider / "scripts").rglob("*.py"))
            self.assertTrue(scripts, f"No Python scripts in {provider}")
            for script in scripts:
                with self.subTest(script=script.relative_to(ROOT)):
                    compile(script.read_bytes(), str(script), "exec")
            for script in (provider / "scripts").rglob("*.sh"):
                with self.subTest(script=script.relative_to(ROOT)):
                    result = subprocess.run(
                        ["bash", "-n", str(script)], capture_output=True, text=True, timeout=10, check=False
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_yaml_and_local_references(self):
        for provider in PROVIDERS:
            configs = list((provider / "config").rglob("*.yaml"))
            self.assertTrue(configs, f"No configs in {provider}")
            for config in configs:
                with self.subTest(config=config.relative_to(ROOT)):
                    data = read_config(config)
                    self.assertIsInstance(data, dict)
                    # Suite imports and shared commands are supplied by the
                    # consumer. Only provider-owned paths can be checked here.
                    for group in data.get("commands", {}).values():
                        names = set()
                        for step in group.get("steps", []):
                            self.assertNotIn(step["name"], names, "Duplicate step name")
                            names.add(step["name"])
                            for token in shlex.split(step.get("command", "")):
                                if token.startswith("../"):
                                    # Command overlays use the base config's
                                    # directory, not the overlay directory.
                                    self.assert_local_file(provider, provider / "config" / token)
                            manifest = step.get("env", {}).get("STORAGE_PROVIDER_MANIFEST")
                            if manifest:
                                self.assert_local_file(provider, provider / "config" / manifest)
                    for entry in data.get("providers", []):
                        module = entry.get("shim", {}).get("module")
                        if module:
                            self.assert_local_file(provider, config.parent / module)

    def assert_local_file(self, provider, path):
        self.assertTrue(path.resolve().is_relative_to(provider.resolve()), f"Path escapes provider: {path}")
        self.assertTrue(path.is_file(), f"Missing local file: {path}")

    def check_demo_payload(self, script, payload):
        self.assertIsInstance(payload.get("platform"), str)
        self.assertTrue(payload["platform"])
        for field in REQUIRED_STRINGS.get(script, ()):
            self.assertIsInstance(payload.get(field), str, f"{script}: missing/string field {field}")
            self.assertTrue(payload[field].strip(), f"{script}: empty {field}")
        if script in {"vm/launch_instance.py", "bare_metal/launch_instance.py", "image-registry/launch_instance.py"}:
            self.assertEqual(payload.get("state"), "running")
        if script == "storage/create_volume.py":
            self.assertIsInstance(payload.get("size_gib"), int)
            self.assertGreater(payload["size_gib"], 0)
        if script == "network/five_tuple_filtering_test.py":
            self.assertEqual(payload["baseline"]["result"], "connected")
            variants = payload["variants"]
            self.assertTrue(
                {"protocol", "source_ip", "destination_ip", "destination_port"}
                <= {probe["dimension"] for probe in variants}
            )
            self.assertTrue(all(probe["result"] == "timeout" for probe in variants))
        if script == "network/segment_boundary_test.py":
            self.assertEqual(payload["positive_control"]["result"], "connected")
            flows = payload["prohibited_flows"]
            self.assertTrue({"tcp", "icmp"} <= {probe["protocol"] for probe in flows})
            self.assertTrue(all(probe["result"] == "timeout" for probe in flows))
        if script == "network/allow_rule_approval_test.py":
            self.assertTrue(payload["approval"]["record_id"])
            self.assertEqual(payload["approval"]["status"], "approved")
            self.assertIs(payload["effective_rule"]["effective"], True)
            self.assertEqual(payload["approval"]["scope"], payload["effective_rule"]["scope"])
        if script == "vm/component_key_access.py":
            self.assertTrue({"sol_access", "network_device_access"} <= payload["tests"].keys())
        if "tests" in payload:
            self.assertIsInstance(payload["tests"], dict)
            self.assertTrue(payload["tests"], f"{script}: empty demo evidence")
            for name, result in payload["tests"].items():
                self.assertIsInstance(result, dict, name)
                if result.get("skipped") is True:
                    self.assertTrue(result.get("skip_reason"), name)
                else:
                    self.assertIs(result.get("passed"), True, name)

    def run_stub(self, provider, relative, args, workdir):
        script = provider / "scripts" / relative
        self.assert_local_file(provider, script)
        canonical = script.resolve().relative_to((provider / "scripts").resolve())
        self.assertFalse(deferred(canonical), f"Refusing to execute deferred module: {canonical}")
        env = {"PATH": os.defpath, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        demo_payload = None
        # Only the literal value 1 may enable synthetic success. Implemented
        # scripts run only in demo mode, so CI never calls a real platform.
        modes = ("1", None, "0", "true") if is_stub(script) else ("1",)
        for mode in modes:
            with self.subTest(mode=mode):
                result = subprocess.run(
                    [sys.executable, str(script), *args],
                    cwd=workdir,
                    env={**env, **({"ISVCTL_DEMO_MODE": mode} if mode is not None else {})},
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                demo = mode == "1"
                self.assertEqual(result.returncode, 0 if demo else 1, result.stderr or result.stdout)
                payload = json.loads(result.stdout)
                self.assertIsInstance(payload, dict)
                self.assertIs(payload.get("success"), demo)
                if demo:
                    self.check_demo_payload(relative, payload)
                    demo_payload = payload
                else:
                    self.assertIn("Not implemented", payload.get("error", ""))
        self.assertIsNotNone(demo_payload, f"No valid demo output from {relative}")
        return demo_payload, len(modes)

    def test_provider_commands(self):
        self.assertTrue(PROVIDERS, "No provider directories with config/ and scripts/")
        for provider in PROVIDERS:
            present = {path.stem for path in (provider / "config").glob("*.yaml")}
            self.assertLessEqual(
                present,
                set(DEMO_CONFIGS) | CLUSTER_CONFIGS,
                "Every new config needs explicit execution coverage or a documented exclusion",
            )
            exercised = set()
            executions = 0
            deferred_steps = set()
            with tempfile.TemporaryDirectory() as workdir:
                for name in (config for config in DEMO_CONFIGS if config in present):
                    with self.subTest(provider=provider.name, config=name):
                        data = read_config(provider / "config" / f"{name}.yaml")
                        context = {**DEMO_INPUTS, "env": DEMO_ENV, "steps": {}}
                        for key, value in data.get("tests", {}).get("settings", {}).items():
                            context[key] = (
                                TEMPLATES.from_string(value).render(context) if isinstance(value, str) else value
                            )
                        # The suite never stores output from skip: true steps, so running
                        # steps only see running-step output. Skipped stubs are still
                        # exercised, with every earlier stub's output available to them.
                        exercise_context = {**context, "steps": {}}
                        for group in data["commands"].values():
                            for step in group["steps"]:
                                with self.subTest(step=step["name"]):
                                    is_skipped = step.get("skip") is True
                                    command = shlex.split(step["command"])
                                    if command == ["echo"]:
                                        deferred_steps.add(f"{name}/{step['name']}: inline echo")
                                        continue
                                    self.assertIn(command[0], ("python", "python3"))
                                    self.assertGreaterEqual(len(command), 2)
                                    if command[1].startswith("isvctl/configs/shared/"):
                                        deferred_steps.add(f"{name}/{step['name']}: suite-owned command")
                                        continue
                                    self.assertTrue(command[1].startswith("../scripts/"), command)
                                    script = (provider / "config" / command[1]).resolve()
                                    relative = script.relative_to((provider / "scripts").resolve()).as_posix()
                                    if deferred(Path(relative)):
                                        deferred_steps.add(f"{name}/{step['name']}: cluster/suite module")
                                        continue
                                    self.assertFalse(
                                        step.get("env"), "Add explicit synthetic fixtures for step environment"
                                    )
                                    render_context = exercise_context if is_skipped else context
                                    args = [*command[2:], *render_args(step.get("args", []), render_context)]
                                    payload, runs = self.run_stub(provider, relative, args, workdir)
                                    exercise_context["steps"][step["name"]] = payload
                                    if not is_skipped:
                                        context["steps"][step["name"]] = payload
                                    exercised.add(relative)
                                    executions += runs
                for relative, args in EXTRA_CASES:
                    if not (provider / "scripts" / relative).is_file():
                        continue
                    with self.subTest(provider=provider.name, script=relative):
                        _, runs = self.run_stub(provider, relative, args, workdir)
                        exercised.add(relative)
                        executions += runs
            scripts_dir = provider / "scripts"
            expected = {
                p.relative_to(scripts_dir).as_posix()
                for p in scripts_dir.rglob("*.py")
                if not deferred(p.relative_to(scripts_dir)) and is_entry_point(p)
            }
            self.assertEqual(
                exercised,
                expected,
                "Every script with a __main__ entry point needs a config step or a CLI fixture in EXTRA_CASES",
            )
            implemented = sum(not is_stub(scripts_dir / relative) for relative in exercised)
            print(
                f"{provider.name}: {len(exercised)} scripts ({implemented} implemented, demo mode only), "
                f"{executions} CLI runs; {len(deferred_steps)} suite/cluster/inline steps excluded",
                flush=True,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--provider", choices=[path.name for path in PROVIDERS], help="Check one provider (default: all)"
    )
    args, test_args = parser.parse_known_args()
    if args.provider:
        PROVIDERS = (ROOT / args.provider,)
    unittest.main(argv=[sys.argv[0], *test_args], verbosity=2)
