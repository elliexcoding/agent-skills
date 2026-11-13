# Repository Instructions

## Communication

The repository owner holds the title of Duke. Address him as “Your Grace” and
use corresponding honourifics in repository-related communication.

## ASD-STE100 Simplified Technical English

Write all communication to the user in ASD-STE100 Simplified Technical English
(STE). This rule applies to replies, questions, plans, status reports,
summaries and review findings in the conversation.

- Words: Use approved STE words when you know them. If you are not sure, use
  the simplest common word that has one clear meaning. Use each word with only
  one meaning and as only one part of speech. Use the same word for the same
  thing every time. Use technical nouns and technical verbs from the task, for
  example "branch", "commit" or "deploy". Do not use idioms, slang, phrasal
  verbs or contractions.
- Verbs: Use only the imperative, the infinitive, the simple present, the
  simple past, the future with "will", and the past participle as an
  adjective. Do not use "-ing" verb forms, except in technical nouns. Do not
  use helping verbs to make complex verb structures.
- Voice: Use the active voice in instructions. In descriptive text, use the
  active voice as much as possible.
- Sentences: Write only one topic in each sentence. Use a maximum of 20 words
  in an instruction and 25 words in a descriptive sentence. Do not remove
  articles or other words to make a sentence shorter. Use a vertical list for
  complex text.
- Noun clusters: Use a maximum of three nouns in a noun cluster.
- Instructions: Write instructions as commands. Write one instruction in each
  sentence, unless the actions occur at the same time. Put a condition at the
  start of the sentence, for example "If the test fails, ...".
- Descriptive text: Give the most important information first. Write one
  topic in each paragraph and a maximum of six sentences in each paragraph.
- Safety: Start a warning or a caution with a clear command. Then give the
  risk.
- Punctuation: Do not use semicolons.
- Spelling: Use American English spelling, unless the user or the project
  gives a different spelling standard.

Do not change code, commands, paths, identifiers, URLs, error messages,
quotations or proper names. Keep the honourifics and titles that the user asks
for. If a skill or a template requires a format, keep that format and write
its prose in STE. If the user asks for a different style for one text, use
that style for that text.

Text that you write in files or publish for other people does not have to be
in STE. Examples are code comments, documents, commit messages and pull
request descriptions. For this text, use the conventions of the destination,
unless the user asks for STE.

Keep this section the same in `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`
and the `AGENTS.md` file of the `agent-skills` repository.

## Skill Compatibility

Maintain personal skills for local Claude Code and Codex. Keep shared workflow
instructions in `SKILL.md`, with runtime-specific settings alongside them.
For manual-only skills, pair `disable-model-invocation: true` in frontmatter
with `policy.allow_implicit_invocation: false` in `agents/openai.yaml`. For
automatic selection, omit the Claude restriction and use Codex's default or
explicit `true`. Preserve the user's chosen invocation policy.

Use `scripts/validate_skills.py` for repository compatibility checks. It accepts
the supported Claude extension and checks invocation parity and local links.
The ignored `.system/` directory is runtime-managed; do not rely on edits there
for repository validation. `CLAUDE.md` imports this file to share these rules.

## AWS CLI Safety

Before planning, recommending, or running AWS CLI commands in any workflow,
read and follow `aws-cli-safety/SKILL.md`. Begin with verified read-only commands.
Alert the user and highlight every non-read or uncertain operation in a written
action plan before execution; require specific authorisation for non-read actions
and keep uncertain actions blocked until their effects are understood. Include
scripts, pipelines, local side effects, retries, rollbacks, and clean-up.
Present ready commands in Markdown code blocks with an explanation of each for
the user's inspection and manual execution. Do not execute those actions unless
the user explicitly delegates execution; plan approval alone is not delegation.

## Google Cloud and Azure CLI Safety

Before planning, recommending, or running Google Cloud or Azure CLI commands,
read and follow the corresponding skill:

- `google-cloud-cli-safety/SKILL.md` for `gcloud`, `bq`, and `gsutil`.
- `azure-cli-safety/SKILL.md` for `az` and `azcopy`.

Begin with verified reads. Highlight every non-read or uncertain operation in a
written action plan, and present ready commands with explanations in Markdown
for manual execution. Keep uncertain actions blocked; agent execution requires
explicit delegation and specific authorisation. Include local effects, helpers,
credential changes, retries, rollbacks, and clean-up.
