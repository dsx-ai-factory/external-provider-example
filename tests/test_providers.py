# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Check provider artifacts without installing or checking out the suite.

These are local integrity and representative stub smoke checks, not suite
schema validation or an end-to-end demo. Never execute the cluster scripts.
"""

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = (ROOT / "example", ROOT / "showcase")

# Explicit fixtures keep smoke checks independent of the suite's templates,
# schemas, capability selection, and shared scripts. All values are synthetic.
SMOKE_CASES = (
    ("iam/create_user.py", []),
    ("control-plane/check_api.py", ["--region", "demo-region"]),
    ("vm/launch_instance.py", ["--region", "demo-region", "--instance-type", "demo-gpu"]),
    ("bare_metal/launch_instance.py", ["--region", "demo-region", "--instance-type", "demo-gpu"]),
    ("image-registry/upload_image.py", ["--region", "demo-region", "--image-url", "https://example.invalid/demo.raw"]),
    ("network/subnet_test.py", ["--region", "demo-region", "--cidr", "192.0.2.0/24"]),
    ("network/five_tuple_filtering_test.py", ["--region", "demo-region", "--cidr", "192.0.2.0/24"]),
    ("network/allow_rule_approval_test.py", []),
    ("observability/nvlink_telemetry_test.py", ["--aspect", "gpu_nvlink_telemetry"]),
    ("security/api_endpoint_test.py", ["--region", "demo-region"]),
    ("storage/create_volume.py", []),
    ("capacity/reservation_grouping.py", ["--account-id", "demo", "--reservation-id", "demo", "--resource-count", "2"]),
    ("breakfix/query_repair_history.py", []),
)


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
                        ["bash", "-n", str(script)], capture_output=True, text=True, timeout=10
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_yaml_and_local_references(self):
        for provider in PROVIDERS:
            self.assertTrue((provider / ".scaffold-meta").is_file())
            configs = list((provider / "config").rglob("*.yaml"))
            self.assertTrue(configs, f"No configs in {provider}")
            for config in configs:
                with self.subTest(config=config.relative_to(ROOT)):
                    data = yaml.safe_load(config.read_text())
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

    def test_stub_success_requires_demo_mode(self):
        # Run in an empty directory with no inherited cloud/cluster credentials.
        # This also catches accidental dependence on the suite's working directory.
        with tempfile.TemporaryDirectory() as workdir:
            env = {
                "PATH": os.defpath,
                "HOME": workdir,
                "PYTHONIOENCODING": "utf-8",
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            for provider in PROVIDERS:
                for script, args in SMOKE_CASES:
                    for demo in (False, True):
                        with self.subTest(provider=provider.name, script=script, demo=demo):
                            result = subprocess.run(
                                [sys.executable, str(provider / "scripts" / script), *args],
                                cwd=workdir,
                                env={**env, **({"ISVCTL_DEMO_MODE": "1"} if demo else {})},
                                capture_output=True,
                                text=True,
                                timeout=10,
                            )
                            self.assertEqual(result.returncode, 0 if demo else 1, result.stderr or result.stdout)
                            payload = json.loads(result.stdout)
                            self.assertIs(payload["success"], demo)
                            if not demo:
                                self.assertIn("Not implemented", payload["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
