# claude-worksessions — User guide

How to use claude-worksessions day to day, by task. Every flag of every command is in
[Commands](commands.md); how it works inside is in the [High-Level Design](hld.md) and the
[Low-Level Design](lld.md).

- [1. What it gives you](#1-what-it-gives-you)
- [2. Installing and first setup](#2-installing-and-first-setup)
- [3. Starting a piece of work](#3-starting-a-piece-of-work)
- [4. Projects and types](#4-projects-and-types)
- [5. Coming back to work](#5-coming-back-to-work)
- [6. Finding past work](#6-finding-past-work)
- [7. Where your time went: the audit](#7-where-your-time-went-the-audit)
- [8. Skills: the weekly review and others](#8-skills-the-weekly-review-and-others)
- [9. Improving how you prompt](#9-improving-how-you-prompt)
- [10. Sharing results by email](#10-sharing-results-by-email)
- [11. The app, the model and the login](#11-the-app-the-model-and-the-login)
- [12. Updating, moving computer, uninstalling](#12-updating-moving-computer-uninstalling)
- [13. Troubleshooting](#13-troubleshooting)

---

## 1. What it gives you

- **One folder per request**, `YYYY/MM/DD/HH-mm-ss_slug/`, with a `.session.json` holding its
  ticket, project and type. Everything the agent writes for the request goes there.
- **A project and a type**, each from a list you control: `claude-new` picks both, and T3 shows
  the request under the heading `project/type` (`contact360/data`, `ad-hoc/access`).
- **Search** across every past session, by ticket or by what was said.
- **An audit** of where your time went, per day, week and month, and the weekly review and
  report built on it.
- **A retrospective** on your prompts: where work stalled, and a better way to ask.
- **Any app and any model**: T3 Code and Paseo come preset; another app or another provider's
  CLI is a config line.

## 2. Installing and first setup

See the [README](../README.md#install). Then build your two lists:

```sh
claude-project init            # a first project list from your config: shows it, writes nothing
claude-project init --apply    # write it to _config/projects.json
claude-type init --apply       # the same for the types
```

Rename, merge or retire to taste (section 4). Pick your app in `_config/config.env`
(`CWS_APP="t3"` or `"paseo"`) and re-run `./install.sh` so `CLAUDE.md` gets the app's rules.

## 3. Starting a piece of work

```sh
claude-new "vnet peering issue"
```

It asks for the Jira ticket (Enter for none), the project and the type: each is a number from a
list, Enter takes the ticket's last one, and `+` adds a new one (with the checks below). Then it
creates the folder and opens it
in the app with a first message that states the goal. Nothing else is asked.

```sh
claude-new PROJ-123 cost pipeline            # a ticket-shaped first word is the ticket
claude-new -A contact360 "dedupe accounts"   # its project, instead of the pick
claude-new -A "Ad hoc" -F access "grant X"   # its project and type
claude-new -n "try the new CLI"              # keep it out of the audit and the review
claude-new --prompt /weekly-review weekly    # start straight into a skill
```

With a ticket that already has a request from the last two weeks, it offers to continue there.
A clearly separate piece of work gets its own `claude-new`: a clean folder keeps both findable.

## 4. Projects and types

```sh
claude-project                                # the project list
claude-project add "Ad hoc Data Issues" --section Issues
claude-project rename new-data-sources "Data Sources Onboarding"
claude-project merge bi-migration architecture --apply
claude-project retire bi-migration
claude-project set Contact360                 # this request's project

claude-type                                   # the type list
claude-type add "Job errors"
claude-type set networking                    # this request's type
```

A request sits in T3 under `project/type`; `set` on either moves it there (within 15 minutes, and
a running thread carries on). Names can be a slug, a title or an alias, in any case.

Both lists can grow, but only through `add`, which stops a title that is malformed, a near-copy
of an existing one (case, plurals, "ad hoc" spellings and close spellings count as the same), or
one too many (`CWS_PROJECTS_MAX`, 20; `CWS_TYPES_MAX`, 12). The agent never adds one. Only
without a terminal (a spin-off with no `-A`) does the model pick a project; when nothing fits it
goes to the fallback (`Ad hoc`). The model never picks a type.

A project's `section` (Projects, Issues, Support & requests) is where its work goes in the weekly
report. Requests from before 4.0 keep their values: an ad-hoc request of type `data` stays
under `ad-hoc/data`.

## 5. Coming back to work

| To… | Do |
|---|---|
| resume a session | in the app; or the line `claude-search` prints (`cd … && claude --resume <id>`) |
| see your latest sessions | `claude-sessions` (the last 30), `claude-sessions -a` for all |
| list recent requests with their tickets | `claude-new -l` |

## 6. Finding past work

```sh
claude-search PROJ-123
claude-search "vnet peering" --from 2026-09-01
claude-search "why did the nightly load fail" --ai     # the model judges relevance
```

Results are ranked across session titles, your prompts, the agent's replies, commands that were
run, and linked meetings and mail. Pick one and it opens in the app (`CWS_RESUME_CMD`); `--cli`
resumes it in the terminal. `--csv FILE` exports the list.

## 7. Where your time went: the audit

```sh
claude-audit                    # this week, one row per task and ticket
claude-audit --day              # today
claude-audit --month 2026-09    # a month
claude-audit --from 2026-09-01 --to 2026-09-15 --detail   # every activity behind the numbers
claude-audit --week --copy      # onto the clipboard, in your tracker's columns
claude-audit --week --csv       # a CSV in <work root>/_audit/
```

Time is measured from the transcripts: the time you actually worked, with long stalls capped.
Meetings, mail and chats your skills saved are merged in. A session's ticket and project come
from its `.session.json`, which is why work starts with `claude-new`. Sessions started with
`-n` (or listed in `_audit/no-audit.txt`) are left out; `claude-search` still finds them.

## 8. Skills: the weekly review and others

The package ships no skills. Keep yours where you manage them (e.g. a Skillshare source); they read
`~/.config/claude-worksessions/config.env`. Start one in its own request:

```sh
claude-new --prompt /weekly-review "weekly review"
```

A weekly-review skill writes day files (`claude-audit --schema`) and drives `claude-audit
--propose / --apply / --reconcile / --report`; its decisions live in the ledger. House rules go in
`_config/review-rules.md`.

## 9. Improving how you prompt

```sh
claude-retro                 # the last 7 days
claude-retro --week          # last week
claude-retro --no-judge      # just count the friction, no model calls
```

It finds where work stalled (something that didn't exist, a correction, an interruption, a rejected
call, a reversal, a clarifying question), ties each to the prompt before it, and has the model
judge whether the prompt caused it and write a better one. The report and a week-by-week trend go
to `<work root>/_audit/quality/`. Habits worth keeping belong in `_config/context.md`.

## 10. Sharing results by email

```sh
claude-md-email findings.md          # formatted onto the clipboard: paste into Outlook
claude-md-email findings.md --open   # open as a web page instead
```

## 11. The app, the model and the login

- **The app** is three templates, preset by `CWS_APP` ([Configuration](configuration.md#the-app)).
  T3 Code shows a request under its `project/type` heading through a `.git` pointer file; Paseo makes
  each project a Paseo project and each request a workspace. Anything else is a line, e.g.
  `CWS_OPEN_CMD="code {dir}"`.
- **The model** for every model call is `CWS_LLM_CMD` ([Configuration](configuration.md#the-model)).
- **The login** is the app's choice. `CWS_CLAUDE_HOMES` (default `~/.claude`) only says where the
  transcripts are.

## 12. Updating, moving computer, uninstalling

```sh
cd ~/Repos/claude-worksessions
./install.sh --update      # the newest release, then re-install
./install.sh --edge        # follow main instead of releases
./install.sh --dry-run     # show what would change
```

Your work root, `_config/`, Claude config dirs and history are never touched by an update. To move
to a new computer see [New computer](new-computer.md). `./uninstall.sh` removes the commands and
the shell block; the work root and Claude config dirs stay.

## 13. Troubleshooting

| Symptom | Fix |
|---|---|
| `claude-new: command not found` | open a new terminal, or `source ~/.zshrc` |
| A session is missing from the audit or has no ticket | it didn't start with `claude-new`, or ran outside a request folder |
| Time shows under the wrong ticket or project | fix the ticket in `.session.json`, or `claude-project set <name>`; the audit re-reads it every time |
| A request is under the wrong heading in T3 | `claude-project set <name>` or `claude-type set <name>` in its folder |
| A session is missing from search | its config dir isn't in `CWS_CLAUDE_HOMES` |
| A new request has no project | no `_config/projects.json` yet: `claude-project init --apply`, `claude-type init --apply` |
| `claude-paseo: the Paseo daemon isn't running` | `paseo daemon start`, from a clean login shell |
| Paseo lists `ad-hoc--*.git` projects | T3's `.git` pointer files: `claude-area --dir DIR none` takes one out |
| Old request folders are slow to read | the synced folder keeps them online-only: keep the work root on this device |
| `claude-md-email` fails | install `pandoc`; on Linux, `wl-copy` or `xclip` for the clipboard |
