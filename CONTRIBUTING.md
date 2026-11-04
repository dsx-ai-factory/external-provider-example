<!--
SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
SPDX-License-Identifier: Apache-2.0
-->

# Contributing

Contributions to `external-provider-example` are welcome. Read the [README](README.md)
and follow our [Code of Conduct](CODE_OF_CONDUCT.md). Report suspected
vulnerabilities privately using the [security policy](SECURITY.md).

## What belongs here

This repository demonstrates externally maintained providers for the
[AI Cloud Validation Suite](https://github.com/dsx-ai-factory/ai-cloud-validation).
It contains the `example` and `showcase` provider configurations and scripts,
plus standalone CI that checks their local integrity and stub behavior.

Improvements to these examples, their documentation, and compatibility checks
belong here. Changes to the CLI, validation contracts, or provider registry belong
in `ai-cloud-validation`. Keep real provider implementations in their own
repositories; these examples must remain usable without cloud credentials for
the demo suites.

## Issues and questions

Use this repository's **Issues** tab for bugs, documentation requests, and
suggestions. Search existing issues first. Include the provider name, this
repository's commit, the AI Cloud Validation Suite version or commit, the command
you ran, and the expected and actual results. Remove credentials and sensitive
infrastructure details from logs before sharing them.

For general suite questions, use the
[upstream discussions](https://github.com/dsx-ai-factory/ai-cloud-validation/discussions).

## Development and validation

Fork this repository and create a branch from `main`. Run the standalone checks
from this repository; no validation suite checkout is needed:

```bash
uv run --script tests/test_providers.py
```

Use `--provider example` or `--provider showcase` to run one provider. See
[test coverage](tests/README.md) for what is checked, what is excluded, and how
to update the check dependencies. For integration testing, follow the [README](README.md#reproducing-the-results)
and run commands from the **validation checkout root** with its dependencies
installed using `uv sync`.

For example, check changes to the VM wiring with:

```bash
ISVCTL_DEMO_MODE=1 uv run isvctl test run --no-upload \
  -f ../external-provider-example/example/config/vm.yaml
ISVCTL_DEMO_MODE=1 uv run isvctl test run --no-upload \
  -f ../external-provider-example/showcase/config/vm.yaml
```

Use the local config paths above when testing edits; fetching a registry entry
tests its pinned revision instead of your working tree. For other suites, use
the capability flags listed in the [README](README.md#reproducing-the-results).

The [validation workflow](.github/workflows/validate.yml) runs standalone checks
on NVIDIA's reserved `linux-amd64-cpu4` runners in the pinned `dsx-cds-tools`
container, with one job per provider, plus TruffleHog secret and CodeQL scans
configured as in `infra-controller`. Its `Pipeline Status` job fails if any of
them fails and is the check required to merge. The separate
[Security Suite](.github/workflows/security-suite.yml) runs NVIDIA's central
Pulse secret scan and CodeQL analysis, reports to the Security tab, and is not
required to merge. Both workflows run for pushes to `main` and vetted
`pull-request/<number>` branches created by `copy-pr-bot`. Maintainers can also
run either workflow from **Actions** on `main`; manual runs on other refs are
skipped. Neither depends on a suite tag, branch, or commit.
The suite release process selects and pins this repository's commit in its
provider registry and tests compatibility there. The GitHub-hosted workflow is
for [copies of this repository](README.md#using-this-repository-as-a-template)
and is skipped here.
Kubernetes and Slurm need real clusters and are excluded from demo integration
runs; storage with `--capability vm` is included. Do not use real credentials for
demo checks.

The bot must be installed for this repository, and its
[configuration](.github/copy-pr-bot.yaml) must be on the default branch to take
effect. Branch rules must allow the bot to create and update its copied branches;
give the app an always-allow bypass on the branch-creation ruleset. PRs requiring
manual vetting need an authorized NVIDIA employee to review the changes and
comment `/ok to test <full-head-SHA>`. See the
[copy-pr-bot guide](https://docs.gha-runners.nvidia.com/platform/apps/copy-pr-bot/).

When editing scripts or configurations:

- Preserve the suite's JSON field names, step names, and capability gates.
- Keep demo data clearly synthetic and preserve the default failure for
  unimplemented provider operations.
- Check both providers when changing a shared pattern, including the default
  failure and demo success paths of affected stubs.
- Keep NVIDIA copyright and Apache-2.0 SPDX headers on source files.
- Update the relevant documentation when behavior or usage changes.

A passing demo checks wiring and output contracts; it does not validate a real
platform or demonstrate that a security control works.

## Pull requests

1. Keep the change focused and explain the problem and resulting behavior.
2. Run the affected checks and include commands, versions, and results. Say what
   you could not test; documentation-only changes can state that no runtime tests
   were needed.
3. Sign off every commit as described below.
4. Open a pull request against this repository's `main` branch and respond to
   review feedback. Applicable CI checks must pass before merging.

Maintainers review contributions on a best-effort basis.

### AI-assisted contributions

AI-assisted contributions are welcome when a person chooses the problem, reviews
the changes, and can explain them. State which tool you used and how much of the
change it produced. Autonomous agents should not open issues or pull requests.
Report what was actually tested, including whether any real cluster was used.

## Developer Certificate of Origin (DCO)

All contributions require sign-off under the
[Developer Certificate of Origin 1.1](https://developercertificate.org/).
Signing off certifies that you have the right to submit the contribution under
the project's license and that you understand the contribution and sign-off
become part of the public record.

Use `git commit -s` to add a `Signed-off-by: Your Name <your@email.com>` line to
each commit. Sign-off is separate from cryptographic commit signing. Maintainers
check sign-offs during review.

## License

By contributing, you agree that your contributions are licensed under the
[Apache License 2.0](LICENSE).
