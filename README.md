<h1 align="center">
  <img src="assets/helloclaude.png" alt="helloclaude" width="640">
</h1>

A skill that sets up Claude around you. It interviews you about your work and how you
like to communicate and, if you want, learns from how you write. Then it hands you a
configuration that is ready to use.

It speaks your language: everything here is in English, but the interview and the
results come in whatever language you write in.

## Install

Copy this and paste it into Claude:

> Install this skill in my Claude: https://github.com/centollo17/helloclaude

Claude installs it, or gives you a file to save it to your account. Then type
**"set up my Claude"**, in any language.

In Claude Code you can also install it yourself:

```
/plugin marketplace add centollo17/helloclaude
/plugin install helloclaude@helloclaude
```

### Manual install

If your Claude cannot do it for you (for example, because it cannot reach GitHub):

1. On this page, click **Code > Download ZIP** and unzip it.
2. Open the `skills` folder and zip the `helloclaude` folder inside it (the one that
   contains `SKILL.md`).
3. In claude.ai or the desktop app, upload that zip under **Customize > Skills > Add >
   Upload skill** (the menu may change). Code execution has to be turned on.

### Instructions for Claude

If someone gave you this link to install the skill, this repository is a plugin
(`.claude-plugin/plugin.json`) with one skill (`skills/helloclaude/`). Use the first
option that is available to you:

1. **Claude Code running locally:** run
   `claude plugin marketplace add centollo17/helloclaude` and
   `claude plugin install helloclaude@helloclaude`.
2. **Claude Code in the cloud, or anywhere you can send a file with a "Save plugin"
   button:** download the repository, run `python3 tools/package.py`, send
   `dist/helloclaude.plugin` and ask the person to press **Save plugin** on its card.
3. **Anywhere else:** the same command also creates `dist/helloclaude.zip`. Send it with the
   steps to upload it.
4. If you cannot download the repository, say so and point to "Manual install".

In cases 2 and 3, do not say it is installed: the person has to finish that part.

Once it is installed, tell them to type "set up my Claude"; if it is not recognised, they
should open a new session.

## What it does

1. Interviews you (quick mode, 15–20 minutes, or in depth, 45 or more) about your work,
   what you want from Claude and how you communicate.
2. Offers, once, to learn from your documents.
3. Shows you what it understood about you so you can correct and approve it.
4. Delivers personal preferences ready to paste, project instructions per work area,
   connector and skill recommendations, and a profile file to update your setup later.
   In Claude Code it can also write `CLAUDE.md`, if you confirm.

To update your setup, attach the profile file it gave you (`my-claude-profile.md`).

## Privacy

You choose how much to share. Level 0 is just as valid as the rest.

| Level | What it does | Where it is available | What reaches Anthropic |
|---|---|---|---|
| 0. Nothing | Interview only | Everywhere | Only your answers |
| 1. Made-up sample | You write a fictional text in your own style (e.g. an email to a client) | Everywhere | Your answers and that fictional text |
| 2. Local analysis | A program in the skill reads a folder on your computer and extracts aggregate traits only | Everywhere, with a computer that has Python. In Claude Code running locally, Claude runs it; anywhere else, you do | The traits you approve and your answers; if Claude runs it, also the folder path and how many files it read |
| 3. Full reading | Claude reads the files you choose | Everywhere | The content of those files (you are warned first) |

- In the chat, in Cowork and in cloud sessions, Claude works on Anthropic's servers. That
  is why you run level 2 on your own computer there, and paste only the result you have
  reviewed.
- In level 2, the program writes the traits to `style-traits.md`, by default inside the
  analysed folder. If that folder is synced or shared (iCloud, OneDrive, Dropbox, a shared
  drive), save it somewhere else with `--output`. You open it, delete whatever you do not
  want to share, and only then does Claude read it. The list of terms may include names or
  even a repeated password: check it.
- Everything you write in the conversation and everything Claude reads goes through
  Anthropic. The skill has no server, makes no network calls and sends nothing to its
  author.
- Names of clients, projects or internal terms are saved only if you accept them one by
  one.

Level 2 needs Python 3.8 or later on your computer. It reads `.txt`, `.md`, `.docx` and
`.eml`; PDFs only if you have `pypdf` or `pdftotext`. It recognises writing style in
English, Spanish and Portuguese; for other languages it gives general figures only.

## Development

```
pip install pytest
pytest                     # run the tests
python3 tools/package.py   # build the .zip and the .plugin in dist/
```

The design is explained in [docs/design.md](docs/design.md).

**Do not commit personal data.** This repository is public. `.gitignore` leaves out the
style report and the usual profile file names, but not your documents or profiles in other
languages: check `git status` before every commit.

## License

Free to use, including at work, and to modify and share, as long as you keep the license
notice. You may not sell it, or charge for a product or service whose value comes mainly
from it. Full terms: [MIT with the Commons Clause](LICENSE).

---

Independent project, not affiliated with Anthropic. Claude is a trademark of Anthropic.
