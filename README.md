# Agent Oasis

[![Tests](https://github.com/DevBhodia7/agent-oasis/actions/workflows/tests.yml/badge.svg)](https://github.com/DevBhodia7/agent-oasis/actions/workflows/tests.yml)

A multi-agent workspace that lives in one folder on your own computer. You talk to one orchestrator, and it hands the work to a small team of Claude agents. Notes, contacts, projects and files go into a local SQLite database you can browse in a simple web page.

![The viewer, showing sample projects](docs/viewer.png)

## The team

| Agent | Job |
|---|---|
| **Atlas** | Orchestrator. Delegates and never does specialist work itself |
| **Sage** | Researches questions and writes briefs for new roles |
| **Mira** | Hires: turns a brief into a new agent |
| **Quill** | Librarian: files documents and indexes them |
| **Iris** | Builds and adjusts the viewer |

Each agent is a plain text file in `.claude/agents/`, so you can read and edit it. When a job fits nobody, Sage researches the role and Mira adds a new agent to the team.

```mermaid
flowchart LR
  You --> Atlas
  Atlas --> Sage & Mira & Quill & Iris
  Sage -- role brief --> Mira
  TI[team-inbox] --> Quill --> DB[(oasis.db)]
  DB --> V[Viewer]
```

## Start it

You need Python 3.12 or later and [Claude Code](https://docs.claude.com/en/docs/claude-code/overview).

    git clone https://github.com/DevBhodia7/agent-oasis
    cd agent-oasis
    python oasis.py init
    claude

Then talk to Atlas, for example: "I dropped some documents in the team inbox. File them."

To see your data, run `python oasis.py view` and open `oasis.html`, or run `python oasis.py serve` for a local page at http://127.0.0.1:8787.

## How it is built

- **Two inboxes.** You put files in `team-inbox/`. Finished work comes back in `owners-inbox/`.
- **Checked writes.** Agents are told to save through `oasis.py`, which accepts only known tables and fields and never overwrites a document.
- **Roster check.** `python oasis.py check` finds agents that are missing from the roster or badly formed.
- **Private by default.** The database, inboxes and library are ignored by git. The web page is read-only and answers only on your own machine.
- **No dependencies.** The code uses only the Python standard library.

Run the tests with `python -m unittest discover tests`.

## Limits

- The agents follow written rules. The rules guide them but do not enforce anything, so review their work.
- Scans without text need OCR, which is not included.
- The agents run through Claude Code, so what they read is sent to Claude. The database and files stay on your computer.

## Credits

The one-folder pattern (an orchestrator, a hiring agent, two inboxes and a SQLite database) follows [this walkthrough by ICOR with Tom](https://www.youtube.com/watch?v=geIKyDaXwGg). The agents, command line tool, viewer and tests here were written for this project with help from Claude.

By [Dev Bhodia](https://devbhodia.com)
