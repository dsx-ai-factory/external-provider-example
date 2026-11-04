# Standalone provider checks

Run both providers from the repository root:

```bash
uv run --script tests/test_providers.py
```

To reproduce one CI job:

```bash
uv run --script tests/test_providers.py --provider example
```

The script's [PEP 723](https://peps.python.org/pep-0723/) inline metadata selects
Python 3.12 and pins its dependencies, including transitive dependencies. `uv`
reads that metadata and manages the script environment. CI uses the same command
and a separate job for each provider. No separate requirements or lockfile is
needed.

## What is checked

| Check | What a failure detects |
| --- | --- |
| Python compilation and `bash -n` | Syntax errors in every provider script |
| YAML parsing and local paths | Duplicate keys/step names, missing scripts, manifests, or shim modules; paths escaping the provider |
| Configured CLI execution | Invalid arguments in the provider YAML, missing template inputs, and missing/empty fields from earlier steps |
| Demo behavior | Invalid JSON, incorrect exit status, missing success flag, selected missing producer fields, or failed demo evidence |
| Default failure | An unimplemented operation reporting success with demo mode unset, `0`, or `true` |
| Stub inventory | A new pure Python stub without a configured step or an explicit CLI fixture |

The command checks use `bare_metal`, `control-plane`, `iam`, `vm`,
`image-registry`, `network`, `observability`, `security`, and `storage` configs.
They read each local command and its arguments in declaration order. Arguments
are rendered with strict Jinja undefined handling, synthetic suite-default
inputs, provider settings, and the actual JSON returned by earlier demo steps.
Each command is then checked independently in all four demo-mode states with
the same arguments. Failure-mode outputs are never used as fixtures for later
steps. Subprocesses receive a minimal environment and run in an empty temporary
directory; this is test isolation, not an OS security sandbox.

Pure stubs are exercised even when their integration step says `skip: true` or
has a capability gate. This covers the local VM and bare-metal CLI variants
without implementing the suite's capability selection. The test runner does
not import suites, execute validation classes, validate named output schemas,
or claim compatibility with a suite release.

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
both providers. Versions are pinned; distribution hashes are not recorded. The
suite is not a test dependency.

## Manual CI runs

Maintainers with repository write access can use **Actions → Validate providers
→ Run workflow** with the `main` branch selected after the dispatch-enabled
workflow is merged. Other manually selected refs are skipped before a runner is
allocated. PRs continue through copy-pr-bot; existing approved runs can be rerun
from their Actions page.
