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
`isvctl provider scaffold`. This repository does not pin or require a particular
suite release.

## Standalone checks

Run from this repository with Python 3.12, Bash, and `uv`:

```bash
uv run --script tests/test_providers.py
```

The checks cover script syntax, YAML and local paths, and every pure provider
stub, run through its configured arguments and earlier steps' demo outputs.
Cluster scripts and suite-owned behavior are excluded; see
[test coverage](tests/README.md) for details and dependency updates. The
[validation workflow](.github/workflows/validate.yml) runs the same command for
each provider without installing `ai-cloud-validation`; see
[CONTRIBUTING](CONTRIBUTING.md#development-and-validation) for how CI is triggered.
Copies of this repository run it on GitHub-hosted runners instead; see
[Using this repository as a template](#using-this-repository-as-a-template).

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

To test this repository from the suite checkout you are preparing to release,
clone it alongside that checkout and pass the config path from the suite root.
Here demo mode must be set by hand, and `--no-upload` keeps the dummy results out
of the ISV Lab Service:

```bash
cd /path/to/ai-cloud-validation
uv sync
git clone https://github.com/dsx-ai-factory/external-provider-example.git ../external-provider-example

ISVCTL_DEMO_MODE=1 uv run isvctl test run --no-upload -f ../external-provider-example/example/config/vm.yaml
```

Some suites need a capability, mirroring the suite's `make demo-test`:

| Suite | Extra flags |
| --- | --- |
| `bare_metal`, `control-plane`, `iam`, `vm` | none |
| `network`, `observability`, `security`, `storage` | `--capability vm` |
| `image-registry` | once with `--capability vm`, once with `--capability bare_metal` |

Use this matrix for both providers during suite integration testing, including
`storage --capability vm`. The suite's `make demo-test` exercises its built-in
provider; use the external config paths above to test this repository. Kubernetes
and Slurm require real clusters and stay out of these demo runs.

## Layout

Each provider directory (`example/`, `showcase/`) contains:

- `config/` - YAML wiring: each file imports a suite and points its steps at `scripts/`.
- `scripts/` - the scaffold scripts, one directory per domain. See
  [`example/scripts/README.md`](example/scripts/README.md) for the script contract.

## Using this repository as a template

Partner repositories can start from a copy of this one. The checks and CI work
without changes:

- The [GitHub-hosted workflow](.github/workflows/validate-github-hosted.yml) runs
  the checks on pull requests and pushes to `main` in any repository outside
  `dsx-ai-factory`.
- The checks find every top-level directory with `config/` and `scripts/` and
  accept any subset of the demo configs.
- Scripts run only in demo mode, so CI never calls your platform; see the
  [default-failure check](tests/README.md#default-failure-check).

Then:

1. Replace `example/` and `showcase/` with your providers, generated with
   `isvctl provider scaffold <name>` and copied here.
2. Replace this README, including the disclaimer at the top. The
   [provider registry guide](https://github.com/dsx-ai-factory/ai-cloud-validation/blob/main/docs/guides/provider-registry.md)
   lists what it must contain.
3. Update `.github/CODEOWNERS` and the contacts in `SECURITY.md`,
   `CODE_OF_CONDUCT.md`, and `.github/ISSUE_TEMPLATE/`.
4. Delete `.github/copy-pr-bot.yaml`, `.github/ci/`,
   `.github/workflows/validate.yml`, and `.github/workflows/security-suite.yml`;
   they never run outside `dsx-ai-factory`.
5. Keep the license and copyright notices in files you copy, as Apache-2.0
   requires.
6. Register each provider by following the registry guide.

## Community and security

- [Contributing](CONTRIBUTING.md) - development, validation, pull requests, and DCO sign-off.
- [Code of Conduct](CODE_OF_CONDUCT.md) - community standards and reporting conduct issues.
- [Security](SECURITY.md) - private vulnerability reporting and execution assumptions.

This repository is `dsx-ai-factory/external-provider-example`.

## License

[Apache-2.0](LICENSE)
