# Risk Assessment

The risk rating tells a human reviewer where to spend attention. It does not
claim the PR is safe, and it is independent of the verdict: a high-risk PR can
still be `APPROVE`.

## Dimensions

Rate each dimension from evidence gathered during the review. The highest
dimension sets the overall rating.

| Dimension | 🟢 Low | 🟡 Medium | 🔴 High |
| --- | --- | --- | --- |
| **CI coverage** | Tests in the reviewed CI run exercise the changed behaviour and would fail without the change. | Tests cover the main path; edge cases, error paths or integration points rely on review. | No test exercises the changed path, or CI cannot detect the failure mode, such as performance, concurrency, real infrastructure, deployment or external services. |
| **Reversibility** | Reverting the code removes every effect. | Recovery needs a redeploy, cache flush, feature-flag change or similar routine step. | Effects survive a revert: migrations, deleted or rewritten data, sent messages, external side effects, published contracts or released artefacts. |
| **Blast radius** | One module with internal callers that were inspected. | Several components or a bounded set of known consumers. | Shared libraries, public APIs, shared infrastructure or consumers outside the diff that were not inspected. |
| **Trust boundaries** | No change to authentication, authorisation, secrets, tenancy or untrusted input. | Touches code near a boundary without changing its rules. | Changes who can do what, how input is trusted, how secrets are handled or how tenants are isolated. |
| **Uncertainty** | The relevant code, callers and configuration were read. | Minor gaps that do not affect the main behaviour. | Generated or oversized diffs, missing context, unknown consumers or unreviewed surface. |

## Calibration

- Verify CI coverage; do not assume it. Read the tests and the CI run before
  rating coverage Low. Green CI on unrelated tests is not coverage.
- An unknown dimension rates High. If the review cannot establish coverage,
  reversibility or reach, say so and rate High rather than guessing Low.
- Diff size, labels, version numbers and the author's own rating do not set the
  rating. A one-line permission change can be High; a large mechanical rename
  with strong tests can be Low.
- Do not inflate. Reserve High for changes where CI cannot catch the important
  failures or a revert cannot undo them. If every PR rates High, reviewers stop
  reading the rating.
- When the PR description states a risk level, rate independently,
  then report any disagreement and its reason. A reviewer rating higher than
  the author's is a useful signal.

## Reviewer action by level

| Label | What the human reviewer should do |
| --- | --- |
| **🟢 Low** | Confirm intent and scope. CI covers the change, so a quick read is enough. |
| **🟡 Medium** | Read the named decisions and edge cases. CI covers the main path; judgement is needed on design and behaviour that tests do not pin down. |
| **🔴 High** | Read the named areas line by line and check the rollout, rollback and recovery plan. CI cannot catch the important failures. |

## Report format

Place the rating at the top of the report, before findings. Keep the emoji
and level name together so the label survives copying and plain-text views:

```markdown
**Risk: 🔴 High** — Adds a backfill migration that rewrites `orders.status`; a
revert does not restore the old values.

- **Where to look:** `db/migrations/0042_backfill_status.py`,
  `orders/service.py` `transition_status`.
- **What CI does not cover:** The migration runs only against an empty test
  database; no test covers existing rows or a partial failure mid-backfill.
```

- **🟢 Low:** label and a one-sentence reason only.
- **🟡 Medium:** add **Where to look** with file and symbol references.
- **🔴 High:** add **Where to look** and **What CI does not cover**, listing each
  gap the human must check by hand.

Name the dimension that set the rating in the reason. Keep each list to the
places that matter; do not list every changed file.
