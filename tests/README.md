# Standalone provider checks

Run every provider from the repository root. Any top-level directory with
`config/` and `scripts/` is a provider, so copies with other provider names work
unchanged:

```bash
uv run --script tests/test_providers.py
```

To check one provider:

```bash
uv run --script tests/test_providers.py --provider example
```

The script's [PEP 723](https://peps.python.org/pep-0723/) inline metadata selects
Python 3.12 and pins its dependencies; `uv` manages the environment. Both CI
workflows run this command.

## What is checked

| Check | What a failure detects |
| --- | --- |
| Python compilation and `bash -n` | Syntax errors in every provider script |
| YAML parsing and local paths | Duplicate keys/step names, missing scripts, manifests, or shim modules; paths escaping the provider |
| Configured CLI execution | Invalid arguments in the provider YAML, missing template inputs, and missing/empty fields from earlier steps |
| Skipped-step references | A running step that needs output from a `skip: true` step without a `default(...)` fallback |
| Demo behavior | Invalid JSON, incorrect exit status, missing success flag, selected missing producer fields, or failed demo evidence |
| Default failure | An unimplemented stub reporting success with demo mode unset, `0`, or `true` |
| Script inventory | A script with a `__main__` entry point that has neither a config step nor a CLI fixture in `EXTRA_CASES` |

The command checks use whichever of the `bare_metal`, `control-plane`, `iam`,
`vm`, `image-registry`, `network`, `observability`, `security`, and `storage`
configs a provider has; any other config name except `k8s` and `slurm` fails.
They read each local command and its arguments in declaration order. Arguments
are rendered with the suite's `ternary` and `tojson` filters, synthetic
suite-default inputs, provider settings, and the actual JSON returned by earlier
demo steps. Unlike the suite, a missing value fails unless the template uses
`default(...)`; the suite silently drops some of these arguments.
Each unimplemented stub is then checked independently in all four demo-mode
states with the same arguments. Failure-mode outputs are never used as fixtures for later
steps. Subprocesses receive a minimal environment and run in an empty temporary
directory; this is test isolation, not an OS security sandbox.

Pure stubs are exercised even when their integration step says `skip: true` or
has a capability gate. This covers the local VM and bare-metal CLI variants
without implementing the suite's capability selection. The test runner does
not import suites, execute validation classes, validate named output schemas,
or claim compatibility with a suite release.

## Implemented scripts

A script counts as an unimplemented stub while its code contains a string
starting with `Not implemented` or calls `emit_stub` from `common/stub.py`. Both
markers and `__main__` entry points are detected from Python syntax, so quoting
and spacing style do not matter. Once a script has neither marker, it runs only
with `ISVCTL_DEMO_MODE=1`, so CI never executes real platform code. Keep the demo
branch that returns synthetic output: it is what these checks exercise. The
report lists how many scripts are implemented.

## Execution exclusions

- `k8s/` and `slurm/`: cluster-oriented scripts; syntax checks only.
- `storage/csi_driver.py`, `storage/setup_cluster.py`, and
  `storage/teardown_cluster.py`: cluster lifecycle; never executed by the harness.
- `storage/api.py`: requires the suite's storage API; checked for syntax and
  referenced by the manifest path checks.
- `common/`: helper modules, exercised through the stubs that import them.
- Commands under `isvctl/configs/shared/`: belong to the consuming suite.
- The security config's inline `echo` preflight: not a provider Python stub.

Exclusions are based on canonical script paths rather than `skip` or `requires`
flags, so changing a gate cannot accidentally enable cluster execution. Each
provider's report lists the number of scripts and CLI runs covered and the
number of excluded config steps. Full schema, capability, storage-shim, and
integration coverage belongs in the suite that pins this repository's SHA.

## Dependency updates

Edit the exact versions in the inline metadata in `tests/test_providers.py`,
including any changed or new transitive dependencies, and rerun the checks for
all providers. Versions are pinned; distribution hashes are not recorded. Do
not add `ai-cloud-validation` as a dependency: that would recreate the circular
pin with the suite's provider registry.
