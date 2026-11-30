---
name: review-pull-request
description: Assess merge-readiness of a pull request, proposed merge or stacked change using read-only review and existing CI evidence.
---

# Review Pull Request

## Contract

- Review with ownership of code health, production risk and wider system impact, supporting the user's development towards L5 and beyond.
- Keep reviewed artefacts and external review state read-only; renaming the current chat as described below is permitted. Recommend a verdict in the response, but never post PR comments or submit a review or verdict.
- Review from the current checkout and its already checked-out branch. Do not create, enter, or hand off to another worktree, clone, branch, or checkout, and do not switch branches for the review.
- Lead with the risk rating, then material findings, not a change summary or praise.

## Workflow

1. Resolve the PR identity and rename the current chat using the convention below before inspecting the diff.
2. Establish objective, acceptance criteria, base/head, repository instructions, and changed-file inventory.
3. Read the PR description, linked context, existing CI evidence, and dependency changes.
4. Form a provisional risk rating using the [risk assessment](references/risk-assessment.md) and inspect the architectural main path before line-level details. Apply the relevant architecture, tech lead and engineering management lenses in the review playbook.
5. Review every changed line in scope plus enough callers, configuration, tests, and documentation to prove behavior.
6. Load specialist guidance only for the behaviours and risks present in the diff.
7. Disconfirm candidate findings by searching for guards, invariants, tests, and caller guarantees.
8. Confirm the risk rating against the evidence gathered, then report it with findings, verdict, evidence, coverage, and residual risk. Include leadership analysis and explain the judgement behind useful recommendations directly in the same response.

## Review Chat Name

Whenever this skill reviews a PR, apply the same naming convention in Codex, Claude Code, Pi and other agent runtimes. If the PR has an associated Linear issue, rename the current chat or session to exactly its identifier, for example `ENG-123`, with no prefix or suffix. If the PR has no associated Linear issue, use `Reviewing #<PR number>`, for example `Reviewing #456`. Unless the user explicitly requests another title, apply this convention even when the chat already has a title.

- Prefer the Linear issue explicitly supplied for this review. Otherwise identify the primary issue from the PR title, description, linked issue URL, or head branch. Match a complete identifier of the form `[A-Z][A-Z0-9]*-\d+`; do not use an incidental mention of an unrelated issue. Follow the Linear MCP rules below for any issue lookup; a failed lookup does not mean no issue exists.
- Read only the PR metadata needed to resolve the title before reviewing code. Do not invent an issue identifier or PR number. If neither is available, resolve the PR target first.
- **Codex:** use the native current-chat title tool, such as `mcp__codex_app__set_thread_title`, with the chosen `title`. Omit `threadId` when the tool defaults to the calling chat.
- **Claude Code:** use the built-in `/rename` command in print mode (requires v2.1.205 or later), targeting the current session ID supplied by the `${CLAUDE_SESSION_ID}` skill substitution. For example, replace the example title below with the chosen title:

  ```sh
  claude --bare --resume '${CLAUDE_SESSION_ID}' --print '/rename ENG-123' < /dev/null
  ```

  `--bare` avoids loading hooks and other customisations; redirecting stdin prevents extra input from being appended to the name. Use only the actual current session ID, never `--continue` or a guessed session. Do not run this command in Codex.
- **Other runtimes, including Pi:** discover and use the runtime's supported chat or session rename tool, command or API, targeting only the current conversation. Keep the chosen title identical across runtimes; do not assume the Codex tool or Claude Code command is available elsewhere.
- Check the rename result before claiming success. If the runtime lacks a supported rename capability, the session ID is unresolved, or renaming fails, report that briefly with the intended title and continue the authorised review. Provide the runtime's supported manual rename instruction when known, such as `/rename <chosen title>` where supported. Do not edit session databases or transcripts as a fallback.
- Rename once the review target is known, then retain that title throughout the review. Reapply the convention when the user starts reviewing a different PR in the same chat.

## Linked Linear Context

- When the user supplies a Linear issue URL, or the PR links one, retrieve the review-relevant issue context through the current harness's available Linear MCP tools. Discover or load those MCP tools when needed.
- Do not use browser, web, screenshot, or computer-use tools to access Linear, even when an authenticated browser session is available or MCP discovery takes longer.
- If Linear MCP is unavailable or fails, stop the Linear lookup, report the MCP problem and request explicit approval before any browser fallback. Continue unrelated review only when applicable instructions permit it; use `INCONCLUSIVE` when essential context is missing.
- Keep Linear access read-only and fetch only material context, such as the issue description, acceptance criteria, relevant comments, and linked or parent issues.

## CI And Local Evidence

- Inspect existing CI status and relevant logs.
- Never trigger, rerun, approve, cancel, or otherwise mutate cloud CI.
- Run a targeted local check only when it resolves a concrete concern or material evidence gap.
- Report every local command actually run and its result.
- When an important check was not run, state why and what uncertainty remains.
- Treat CI as evidence, not proof; review changed tests themselves.

## Evidence Threshold

A finding needs a violated expectation, reachable trigger, precise path, material consequence, and bounded remediation.

## Reference Routing

Select references by changed behaviour, not file extension alone. Read the
relevant sections and expand when a finding depends on neighbouring guidance.
These lenses replace loading separate general or language review skills.

- [Risk assessment](references/risk-assessment.md): every review; dimensions, calibration and report format for the Low, Medium or High rating.
- [Review playbook](references/review-playbook.md): leadership judgement and feedback for each review, plus risk, severity and finding calibration for nontrivial reviews.
- [Python](references/python.md): Python runtime, typing, packaging or async changes.
- [Rust](references/rust.md): ownership, features, unsafe/FFI or concurrency changes.
- [Kubernetes](references/kubernetes.md): workload, controller, Helm/Kustomize or cluster-policy changes.
- [Terraform](references/terraform.md): provisioning, provider, module, state or plan changes.
- [Security](references/security.md): trust boundaries, identity, permissions, untrusted input, secrets or supply-chain risk.
- [Source notes](references/source-notes.md): maintaining this skill or explaining a review control.

## Output

Use this report order:

1. Risk assessment: `🟢 Low`, `🟡 Medium` or `🔴 High`, with the reason, and the reviewer guidance its level requires.
2. Findings.
3. Recommended verdict and confidence.
4. Review coverage.
5. CI/local evidence.
6. Open questions.
7. Residual risks.
8. Leadership perspective: relevant architectural trade-offs, delivery and team impact, and the judgement behind the recommendations.

The risk rating and the verdict are independent. A High rating directs human attention; it is not a finding and does not by itself justify `REQUEST CHANGES`.

Use exactly one recommended verdict: `APPROVE`, `COMMENT`, `REQUEST CHANGES`, or `INCONCLUSIVE`. Use `INCONCLUSIVE` when missing, pending, or failed essential evidence prevents a responsible merge-readiness judgment; missing evidence itself is not an actionable finding. State `No findings.` when appropriate; never invent an issue to appear thorough.

Return the complete review directly in the current harness conversation, whether Codex, Claude Code or Pi. Integrate leadership guidance into this response; do not produce a separate set of comments intended for posting to the PR. Keep the leadership perspective proportional to the change, omit empty subsections and avoid repeating findings verbatim.

## Red Flags

- Green CI is not proof of correctness or adequate test coverage. Do not rate risk Low on the assumption that CI will catch failures; verify that tests exercise the changed behaviour.
- A dirty or inconvenient checkout is not permission to create an isolated worktree or change branches; report any resulting evidence limitation.
- A ready authenticated Linear browser tab or an extra MCP discovery step is not a reason to use computer-use for Linear.
- Do not publish review state or rerun, cancel, approve, or otherwise alter cloud checks.
- Do not claim coverage of files, paths, or artifacts that were not reviewed.
