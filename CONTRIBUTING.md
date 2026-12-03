# Contributing

Thanks for helping improve the project. Small, focused pull requests are easiest to review.

## Before you start

- Search existing issues and pull requests.
- Open an issue before a large feature or a change to the security model.
- Never include credentials, private keys, customer data, target data, or unauthorized-testing instructions.
- Keep the authorization and human-approval guardrails intact.

## Local checks

### Public website

```bash
python3 scripts/check_site.py
```

This validates local links, page metadata, image alt attributes, JSON-LD, stale branch links, and the sitemap.

### RatanSec OS and Super Agent

```bash
cd ratansec-os
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tests/smoke_test.py
python -m superagent.tests.test_smoke
python -m compileall -q app superagent
```

### Shell scripts

```bash
find . -name '*.sh' -type f -not -path './.git/*' -exec bash -n {} \;
```

ShellCheck is also run in CI. New scripts should use `set -Eeuo pipefail`, quote expansions, and avoid `eval`.

## Pull request checklist

- [ ] The change has a clear purpose and a concise description.
- [ ] Tests/checks pass locally.
- [ ] Documentation and examples are updated.
- [ ] New behavior is covered by a smoke test where practical.
- [ ] No secrets, generated images, build artifacts, or unrelated formatting changes are included.
- [ ] Security-sensitive changes explain their threat model and failure mode.

By contributing, you agree that your contribution is licensed under the repository's license and that you will follow the [Code of Conduct](CODE_OF_CONDUCT.md).