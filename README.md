# external-provider-example

> **Example only - not a real provider.** The provider stubs return dummy
> success under `ISVCTL_DEMO_MODE=1` and fail otherwise. Kubernetes and Slurm
> scripts query real clusters and are not part of the demo checks.
> A passing demo run says nothing about any platform.
> This repository is not an NVIDIA-supported product.

A living example of externally maintained providers for the
[NVIDIA AI Cloud Validation Suite](https://github.com/dsx-ai-factory/ai-cloud-validation).
It shows the shape a partner repository takes: the providers' `config/` and
`scripts/` live here, while the validation suite supplies the CLI, the suites,
and the validation code.

It holds two providers, `example` and `showcase`, one per directory, to show
that one repository can hold several (for example one per product or version),
each with its own registry entry. Both were generated with
`isvctl provider scaffold`, and pass against release 1.0.0.

## Standalone checks

Run from this repository with Python 3.12, Bash, and `uv`:

```bash
uv run --python 3.12 --with pyyaml python tests/test_providers.py
```

The [validation workflow](.github/workflows/validate.yml) runs the same checks:
Python and shell syntax, YAML parsing, local script paths, and
representative stubs from both providers in demo and default failure modes.
CI uses NVIDIA's reserved `linux-amd64-cpu4` runners and the same pinned
`dsx-cds-tools` container as the suite's CI. It runs on pushes to `main` and
`pull-request/<number>` branches populated by `copy-pr-bot` after vetting.
It does not clone or install `ai-cloud-validation`. Cluster scripts are checked
for syntax only; suite schemas, shared commands, and the storage shim API are
validated by the consuming suite.

## Suite integration and releases

The dependency points from the suite to this repository. When preparing a suite
release, select a merged commit here and update `commit:` in the suite's
`isvctl/configs/providers-registry/example.yaml` and `showcase.yaml`. Use
`repo_url: https://github.com/dsx-ai-factory/external-provider-example` and set
`tested_with:` to the suite version being validated. Run the suite's integration
checks against that commit before releasing. No suite bump or tag is needed to
merge changes here.

A green standalone check does not establish compatibility with every suite
version. New scaffold output may refer to contracts absent from older suites;
compatibility belongs to the suite's selected provider SHA and release checks.

## Reproducing the results

The demo suites exercise unimplemented provider stubs with
`ISVCTL_DEMO_MODE=1`; without it those stubs fail with "Not implemented".

From an ai-cloud-validation checkout with the provider registry
(`isvctl provider fetch`), fetch one by name and run it like any provider. Their
registry entries have `status: demo`, so isvctl turns demo mode on and never
uploads the dummy results:

```bash
uv run isvctl provider fetch example
uv run isvctl test run --provider example --suite vm
```

`showcase` works the same way.

Release 1.0.0 includes the registry. To run from a checkout of that tag by
config path, clone this repository next to the checkout and pass the config
path instead, from the checkout root. Here demo mode must be set by hand, and
`--no-upload` keeps the dummy results out of the ISV Lab Service:

```bash
git clone https://github.com/dsx-ai-factory/ai-cloud-validation.git
cd ai-cloud-validation
git checkout v1.0.0
uv sync
git clone https://github.com/abegnoche/external-provider-example.git ../external-provider-example

ISVCTL_DEMO_MODE=1 uv run isvctl test run --no-upload -f ../external-provider-example/example/config/vm.yaml
```

Some suites need a capability, mirroring the suite's `make demo-test`:

| Suite | Extra flags |
| --- | --- |
| `bare_metal`, `control-plane`, `iam`, `vm` | none |
| `network`, `observability`, `security` | `--capability vm` |
| `image-registry` | once with `--capability vm`, once with `--capability bare_metal` |

This matrix is for optional integration testing from a compatible suite checkout;
it is separate from the standalone CI checks above. Kubernetes and Slurm require
real clusters. Storage requires `config/storage-provider-manifest.yaml`, which
neither example ships, so these three suites are excluded from the demo matrix.

## Layout

Each provider directory (`example/`, `showcase/`) contains:

- `config/` - YAML wiring: each file imports a suite and points its steps at `scripts/`.
- `scripts/` - the scaffold scripts, one directory per domain. See
  [`example/scripts/README.md`](example/scripts/README.md) for the script contract.

## Community and security

- [Contributing](CONTRIBUTING.md) - development, validation, pull requests, and DCO sign-off.
- [Code of Conduct](CODE_OF_CONDUCT.md) - community standards and reporting conduct issues.
- [Security](SECURITY.md) - private vulnerability reporting and execution assumptions.

This repository is currently hosted under `abegnoche`; a transfer to the NVIDIA
organization is planned. The clone URL above reflects its current location.

## License

[Apache-2.0](LICENSE)
