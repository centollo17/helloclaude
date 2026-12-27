# helloclaude: design

## What it is and why

`helloclaude` is a **skill** anyone can add to their Claude. When they ask to set it up,
Claude interviews them about their work, what they want and how they communicate, optionally
learns from their documents, and hands them a ready-to-use configuration.

Most people, especially non-technical ones, never adjust Claude because they do not know which
settings exist or what to write in them. This skill does that work for them.

**Success:** the user ends up with personal preferences, project instructions per work area and
recommendations, and notices that Claude answers *them* from the first conversation.

## Goals and non-goals

**Goals**
- A rich but light interview: adaptive, one question at a time, every question skippable.
- Optional learning from documents, with a clear privacy ladder.
- Works in chat, Cowork and Claude Code, adapting what it offers.
- Any language, in the conversation and the deliverables.
- Can be resumed later from a profile file.

**Non-goals**
- A web interface or external form.
- Changing claude.ai settings directly (a skill cannot).
- OCR of scanned PDFs.

**It would be a failure, even if it works, to**
- save document content in the setup (only exception: names the user accepts one by one);
- send data anywhere, including to the author;
- promise privacy that cannot be delivered;
- pressure the user to share documents;
- make up Claude menus, paths or settings.

## Constraints

- A skill is a set of instructions (`SKILL.md`) plus supporting files; it has no server.
- Everything Claude reads goes through Anthropic. Only code running on the user's own computer
  can read files without sending them.
- claude.ai chat, Cowork and Claude Code on the web run on Anthropic's servers
  ([Cowork help page](https://support.claude.com/en/articles/13345190-getting-started-with-cowork)).
  Only Claude Code running locally counts as local.
- The analyzer must not require installing anything: Python 3.8+ and the standard library.

## Approaches considered

| Approach | Pros | Cons |
|---|---|---|
| **One skill that adapts to the environment** (chosen) | One install, one thing to maintain | Slightly more complex `SKILL.md` |
| Two skills (chat / Cowork and Code) | Each one simpler | Duplicated content; confusion over which to install |
| Skill plus a web form | Nicer interface | A website to maintain; a third party receiving data |

## Privacy ladder

| Level | What happens | Who runs it |
|---|---|---|
| 0 | Interview only | – |
| 1 | The user writes a made-up sample | – |
| 2 | The analyzer reads a folder and writes aggregate traits to a local file the user reviews | Claude, only in Claude Code running locally; the user, everywhere else |
| 3 | Claude reads the chosen files, after a clear warning | Claude |

In level 2 **Claude sees nothing before the user does**. Anything a script prints enters Claude's
context, so the analyzer prints only the report path and file counts; the traits go to
`style-traits.md`, which the user edits before Claude reads it.

Names of clients, projects and internal terms are saved only if accepted one by one, in their own
section. Names of patients, minors or people linked to health data are never offered.

## Local analyzer

- `scripts/analyze_style.py <folder> [--output PATH] [--lang es|en|pt] [--max-files N]`
- Reads `.txt`, `.md`, `.docx` and `.eml` (plain text or HTML). PDFs only if `pypdf` or `pdftotext`
  is already installed.
- Drops quotes, forwards and earlier messages in email threads, in the most common formats.
- Writes figures, categories and up to 30 frequent terms. Never sentences or fragments. Tokens that
  look like identifiers or passwords are left out, but the user must still review the list.
- Style markers for Spanish, English and Portuguese; other languages get general figures only.
- No network access. Unexpected errors print a fixed message with no details.

## Repository layout

```
.claude-plugin/         makes the repository installable as a plugin
skills/helloclaude/     the skill
  SKILL.md              the flow and the rules
  references/           question bank, privacy texts, templates, recommendation criteria
  scripts/              the local analyzer
tools/package.py        builds dist/helloclaude.zip
tests/                  automated tests with fictional documents
docs/design.md          this document
```
