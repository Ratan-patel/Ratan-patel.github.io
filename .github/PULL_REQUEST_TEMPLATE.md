## What changed?

<!-- Describe the user-facing or security impact. -->

## Why?

<!-- Link the issue or explain the problem. -->

## Verification

- [ ] `python3 scripts/check_site.py`
- [ ] RatanSec OS smoke tests
- [ ] Super Agent smoke tests
- [ ] Shell syntax / ShellCheck
- [ ] Documentation updated

## Security checklist

- [ ] No secrets, tokens, private target data, or personal data added
- [ ] Authorization, scope, and approval guardrails are unchanged or strengthened
- [ ] New external input is validated and failure modes are safe
- [ ] Generated images/build artifacts are not committed