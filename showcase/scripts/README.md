# showcase scaffold

Copy-and-fill-in scripts for adding your own platform to the validation suite.

Each script ships with a TODO block and two behaviors:

- **Default run** - exits with `"Not implemented - ..."`, making it obvious where to fill in your platform's API calls.
- **Demo mode** (`ISVCTL_DEMO_MODE=1`) - returns dummy-success JSON for demo integration runs with a compatible suite checkout. The suite's `make demo-test` runs its built-in provider.

## The three pieces that make this work

```text
suites/*.yaml                    <- contract   (what to validate; platform-agnostic)
                  │
                  ▼ imported by
providers/showcase/config/*.yaml   <- wiring     (which scripts implement each step)
                  │
                  ▼ invokes
providers/showcase/scripts/<domain>/*.py  <- scaffold   (generated for you; fill in TODO blocks)
```

The `suites/` layer is the validation contract - you never modify it, you
`import:` it from your provider config. Generate a provider scaffold from this
template, then fill in the TODOs.

## Domains

| Domain | Scripts | Contract | Provider YAML | AWS reference |
|--------|---------|----------|---------------|---------------|
| `iam/` | 3 | [`suites/iam.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/iam.yaml) | [`config/iam.yaml`](../config/iam.yaml) | [`providers/aws/scripts/iam/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/iam/) |
| `control-plane/` | 11 | [`suites/control-plane.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/control-plane.yaml) | [`config/control-plane.yaml`](../config/control-plane.yaml) | [`providers/aws/scripts/control-plane/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/control-plane/) |
| `vm/` | 12 | [`suites/vm.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/vm.yaml) | [`config/vm.yaml`](../config/vm.yaml) | [`providers/aws/scripts/vm/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/vm/) |
| `bare_metal/` | 14 | [`suites/bare_metal.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/bare_metal.yaml) | [`config/bare_metal.yaml`](../config/bare_metal.yaml) | [`providers/aws/scripts/bare_metal/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/bare_metal/) |
| `storage/` | 21 | [`suites/storage.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/storage.yaml) | [`config/storage.yaml`](../config/storage.yaml) | [`providers/aws/scripts/storage/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/storage/) |
| `network/` | 24 | [`suites/network.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/network.yaml) | [`config/network.yaml`](../config/network.yaml) | [`providers/aws/scripts/network/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/network/) |
| `observability/` | 5 | [`suites/observability.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/observability.yaml) | [`config/observability.yaml`](../config/observability.yaml) | [`providers/aws/scripts/observability/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/observability/) |
| `image-registry/` | 7 | [`suites/image-registry.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/image-registry.yaml) | [`config/image-registry.yaml`](../config/image-registry.yaml) | [`providers/aws/scripts/image-registry/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/image-registry/) |
| `security/` | 17 | [`suites/security.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/security.yaml) | [`config/security.yaml`](../config/security.yaml) | [`providers/aws/scripts/security/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/security/), [`providers/aws/scripts/capacity/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/capacity/) |
| `k8s/` | 9 shell | [`suites/k8s.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/k8s.yaml) | [`config/k8s.yaml`](../config/k8s.yaml) | [`providers/aws/scripts/eks/`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/providers/aws/scripts/eks/) |
| `slurm/` | 2 shell | [`suites/slurm.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/slurm.yaml) | [`config/slurm.yaml`](../config/slurm.yaml) | - |
| `breakfix/` | 14 | [`suites/bare_metal.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/bare_metal.yaml), [`suites/k8s.yaml`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/k8s.yaml) | [`config/bare_metal.yaml`](../config/bare_metal.yaml), [`config/k8s.yaml`](../config/k8s.yaml) | - |

The `k8s/` and `slurm/` examples drive a **real** cluster (validations shell out
to `kubectl` / `sinfo`), so they are not part of `make demo-test` — a
dummy-success stub has nothing to return for them.

> The `storage/` domain is the first to use the Storage
> Provider Shim (the [`StorageApi`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvtest/src/isvtest/core/storage_provider/api.py)
> ABC) instead of
> per-test-case scripts: one [`api.py`](storage/api.py) per backend
> subclasses `StorageApi` and a [provider manifest](../config/overlays/storage-provider-manifest.yaml)
> declares which `api.py` to load. See [`storage/README.md`](storage/README.md)
> for the authoring guide.

See [`suites/README.md`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/README.md) for the per-step / per-field breakdown.

## Usage

**1. Check this repository without a suite checkout:**

From the repository root:

```bash
uv run --no-project --python 3.12 --with-requirements tests/requirements.txt python tests/test_providers.py
```

For end-to-end demo runs of these external providers, follow the
[repository README](../../README.md#reproducing-the-results). The commands below
run from a compatible validation suite checkout.

**2. Generate the scaffold and wiring under your provider name:**

```bash
uv run isvctl provider scaffold acme
```

It is created in `isvctl/configs/providers-external/acme/` (git-ignored; see
[Private provider repositories](#private-provider-repositories)). Use `--dry-run`
to preview the destination and next commands, or `--output-dir` to generate it
elsewhere, including `isvctl/configs/providers/acme` for a provider contributed
to this repository.

**3. Implement each script** - each has a `TODO:` block with pseudocode and a link to the AWS reference implementation.

**4. Run for real (no demo flag):**

```bash
# A platform suite - the obligation attached to declaring that capability
uv run isvctl test run --provider acme --suite vm

# A plain suite: core checks by default, capability-gated checks when you name one
uv run isvctl test run --provider acme --suite storage
uv run isvctl test run --provider acme --suite storage --capability vm

# Or point at the config file directly - the same capability rule applies
uv run isvctl test run -f isvctl/configs/providers-external/acme/config/vm.yaml
```

Add `--dry-run` to any of these to list what would run and what would be
skipped, without executing a thing.

### Which checks run

Checks in a plain suite declare what they presuppose. `requires: []` (core) runs
in every context; `requires: [kubernetes]` runs only under
`--capability kubernetes`; `requires: [vm, bare_metal]` is any-match — either
context satisfies it. A plain suite with no `--capability` runs its core checks.

The same applies to your steps: if a step builds or destroys a fixture only some
contexts need, gate it so a core run neither provisions nor leaks it. Both halves
of a fixture take the same gate — see `config/storage.yaml`, where
`setup_cluster` and `teardown_cluster` are both `requires: [kubernetes]`.

Nothing is mandatory. A check is in scope only if you declared the suite holding
it, so 100% is always relative to what you declared.

## Private provider repositories

You do not need to contribute your provider scripts back to this repository.
This repository supplies the CLI, validation suites, and validation code; your
own repository supplies the provider `config/` and `scripts/` files.

By default the scaffold is created in `isvctl/configs/providers-external/<name>/`,
which git ignores here, and `--provider <name>` runs it like an in-tree provider:

```bash
git clone <ai-cloud-validation>
cd ai-cloud-validation
uv sync

uv run isvctl provider scaffold acme
ISVCTL_DEMO_MODE=1 uv run isvctl test run --provider acme --suite vm
```

Make that directory your provider's own Git repository and implement the
scripts there. Once it is a repository, `isvctl provider scaffold --overwrite`
refuses to replace it.

```bash
cd isvctl/configs/providers-external/acme
git init
git remote add origin git@github.com:acme/external-provider-acme.git
# implement scripts/*
```

`isvctl provider fetch` refuses to replace a directory it did not create.
`isvctl provider remove` also preserves that directory unless you pass `--force`,
which deletes it, including any local work and Git history. To keep the repository elsewhere, pass
`--output-dir` and run its configs by path from this checkout, e.g.
`uv run isvctl test run -f ../external-provider-acme/config/vm.yaml`.

To let others find and fetch your provider at a pinned commit, fill in the
registry entry the scaffold wrote to `isvctl/configs/providers-registry/acme.yaml`
(isvctl skips it with a warning until then) and register it in the
[Provider Registry](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/docs/guides/provider-registry.md).

## Anatomy of a script

Every Python script in this tree follows the same shape - this is what you're
copying:

```python
DEMO_MODE = os.environ.get("ISVCTL_DEMO_MODE") == "1"

def main() -> int:
    args = parser.parse_args()
    result = {"success": False, "platform": "<domain>", ...}

    # ╔═══════════════════════════════════════════════════════╗
    # ║  TODO: Replace with your platform's API calls         ║
    # ║  Example (pseudocode):                                ║
    # ║    client = MyCloudClient(region=args.region)         ║
    # ║    ...                                                ║
    # ╚═══════════════════════════════════════════════════════╝

    if DEMO_MODE:
        # dummy-success values so make demo-test passes
        result["success"] = True
        result[...] = ...
    else:
        result["error"] = "Not implemented - replace with your platform's ... logic"

    print(json.dumps(result, indent=2))
    return 0 if result["success"] else 1
```

Keep the output field names in the documented contract - the validations
read specific keys (`instance_id`, `state`, `public_ip`, etc.). The AWS
reference implementation is the source of truth for what "correct" output
looks like.

For bare-metal serial console validation, the scaffold must also prove that
historical console logs are queryable for the required retention window. Emit
`console_log_queryable`, `retention_days_configured`,
`oldest_queryable_log_age_days`, `query_result_count`, and `retention_evidence`
from a real serial console log archive or retention policy query.

## See also

- [`config/`](../config/) - the YAML wiring that invokes these scripts
- [`suites/README.md`](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/isvctl/configs/suites/README.md) - per-step breakdown and JSON field reference
- [AWS reference](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/docs/references/aws.md) - working implementation of every script in this tree
- [External Validation Guide](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/docs/guides/external-validation-guide.md) - writing scripts, JSON output format
