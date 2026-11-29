# Commands

The flag-by-flag reference. For how to use them together see the [user guide](user-guide.md); for how they work, the [HLD](hld.md) and [LLD](lld.md).

## claude-new

```
claude-new [-n] [-t TICKET] [-A PROJECT] [-T TYPE] [-g GOAL] [--done TEXT] [--path DIR]...
           [--prompt TEXT] [--new] [name]
claude-new -l
```

Creates `<work root>/YYYY/MM/DD/HH-mm-ss_slug/` with its `.session.json`, gives it a project, and
opens it in the app. Only the name is needed; on a terminal it asks for the ticket, and Enter means
none (`Other`). A ticket-shaped first word is the ticket: `claude-new PROJ-123 azure cost`.

| option | |
|---|---|
| `-t TICKET` | `PREFIX-123`, or `Other` |
| `-A PROJECT` | its project's slug; otherwise `claude-project pick` chooses one |
| `-n` | keep it out of `claude-audit` and the weekly review (`claude-search` still finds it) |
| `-T TYPE` | record a task type (never asked; the project has replaced it) |
| `-g GOAL`, `--done TEXT` | what it should deliver (default: the name), how you'll know |
| `--path DIR` | a folder or repo outside the request that is part of the work (repeatable) |
| `--prompt TEXT` | the first prompt, passed to the app as `{prompt}` |
| `--new` | always a new folder: no offer to continue in a recent one on the same ticket |
| `-l` | the 15 most recent request folders |

With a ticket that has a request folder from the last 14 days, it offers to continue there.
The app is `CWS_OPEN_CMD` or the `CWS_APP` preset ([configuration](configuration.md#the-app)).

## claude-project

```
claude-project                          the list
claude-project add "Title" [--section S] [--force]
claude-project rename SLUG "New title"
claude-project retire SLUG
claude-project merge FROM INTO [--apply]
claude-project init [--apply]
claude-project set NAME [--dir DIR]
claude-project pick [--dir DIR] [--project NAME] [--type NAME]
claude-project backfill CSV [--apply]
claude-project undo LOG
```

`claude-type` takes the same commands for the type list (`claude-type`, `claude-type add
"Title"`, `claude-type set NAME`, …), without sections and with `CWS_TYPES_MAX` (12). A request's
heading in T3 is `project/type`. NAME is a slug, a title or an alias, in any case.

The lists are in `_config/projects.json`; nothing else writes it. Each project has a `slug` (derived
from the title, never typed), a `title` (the heading in the app), `aliases` (old values that
still mean it), `active`, and an optional `section` (`Projects`, `Issues` or
`Support & requests`) that puts its work in that part of the weekly report.

`add` stops when the title:
- isn't 3–40 characters, starting with a letter, of letters, digits, spaces and `& - /`
- gives a slug that exists (even with `--force`)
- is a near-copy of a title, slug or alias: case, separators, a plural `s`, "ad hoc"/"adhoc"/
  "ad-hoc" and close spellings count as the same. It names the one it resembles; `--force`
  adds it anyway
- would make more than `CWS_PROJECTS_MAX` (20) active projects: retire or merge one first

`rename` changes only the title. `retire` stops offering a project; its requests keep it.
`merge` moves FROM's requests to INTO (a dry run without `--apply`), makes FROM's slug and aliases
INTO's aliases, and logs the moves for `undo`. `claude-project init` builds a first list from
`CWS_PROJECTS` plus `Ad hoc` (the fallback); `claude-type init` from `CWS_TYPES`, with no
fallback. Both keep the slugs requests already have, so nothing is rewritten.

`set` writes the request's project (`claude-type set`: its type) to `.session.json` and runs
`CWS_PLACE_CMD` to move it to its heading in the app; an app failure is reported, never fatal.
`ask --dir DIR` (`claude-project ask`, `claude-type ask`) is the question `claude-new` asks on a
terminal: the active entries numbered, a number or a name, Enter for the ticket's last one, `+` for
a new one (the checks of `add`; a refusal is shown and it asks again). `pick` (what `claude-new`
runs next) sets the project from `--project`, else the one asked, else the ticket's last one, else
the model's pick from the active list (`CWS_LLM_CMD`), else the fallback; and the type from
`--type`, else the one asked. The model never picks a type, and never adds a project or a type.

`backfill` sets the project (`claude-type`: the type) of older requests from a reviewed CSV
(columns `project` or `type`, and `folder`); `undo` puts back what a merge or backfill changed.

## claude-search

```
claude-search QUERY... [--from DATE] [--to DATE] [--ai] [--no-pick] [--cli] [--csv FILE]
```

Ranks past sessions by ticket or topic across titles, your prompts, Claude's replies,
commands run and linked meetings/mail. Prints the resume command for each — with the
`CLAUDE_CONFIG_DIR` of the login it ran on when that isn't `~/.claude` — and offers
to open one (`--no-pick` just lists). `--ai` asks the model (`CWS_LLM_CMD`) to judge relevance.
The session you pick opens through `CWS_RESUME_CMD`: in T3, the thread that ran it (or its
folder's project when there's none); in Paseo, imported as an agent. With no app, or with
`--cli`, it resumes in the terminal. The apps' own searches cover titles only, not what was
said, so this is how to find a session by its content.

## claude-audit

```
claude-audit [--day [DATE] | --week [DATE] | --month [YYYY-MM] | --from DATE --to DATE]
             [--detail | --reconcile | --sessions | --by-type] [--copy] [--csv [FILE]]
claude-audit --week DATE --propose        # weekly review: what needs deciding
claude-audit --apply decisions.json       # weekly review: record decisions in the ledger
claude-audit --schema                     # the activity-file format the skills write
claude-audit --report [DATE]              # the weekly report email, Wednesday to Tuesday
claude-audit --friday [DATE] [--csv]      # the two Friday emails, Monday to Friday
```

A decisions file can also move a session to another day, e.g. work done on a bank holiday
that should count in the week before: `{"book_on": [{"key": "<session id>", "date": "2026-10-04"}]}`.
Hours stay the same; the detail title keeps the real date.

`--friday [DATE]` writes two Markdown drafts under `_audit/weekly-email/` for Monday to Friday of
DATE's week (never overwriting): **outside projects** (each subject's classification is a guess
with its reason until the user's answer is recorded in the ledger's
`outside` map through `--apply` with `{"outside": [{"subject": "...", "outside": true}]}`) and
**architect gaps**: tracker phases (Ref Arch, Func Spec, HLD, LLD) with no evidence on an active
project in the last `CWS_ARCH_LOOKBACK_WEEKS` weeks, ADRs not yet accepted in `CWS_ADR_REGISTER`,
and your open design tickets with no activity that week. `--csv` writes the classification evidence.

`--by-type` groups the period's hours by task type, for sessions from before 4.0 (newer ones show
as `(no type)`; the detail and activity CSVs have a `project` column for those). The weekly summary table and CSV carry a **Task Type** column; `--copy`
leaves it out so the clipboard still matches the tracker's own columns.

| flag | Task Type in table & CSV | in `--copy` |
|---|---|---|
| (default) | yes | no |
| `--with-type` | yes | yes — for a tracker that has the column |
| `--no-type` | no | no |

Reads every transcript under `<home>/projects` for each `CWS_CLAUDE_HOMES` dir (a session once), measures time actually
worked (stalls capped), and merges the meetings, mail and chats the skills saved in
`_audit/activity/`. The summary is one row per task and ticket per week; `--detail` is
every activity behind it. `claude-audit --help` has the full list.

## claude-retro

```
claude-retro                  # the last 7 days
claude-retro --days 14        # the last 14 days
claude-retro --week [DATE]    # the Monday–Sunday week containing DATE (default: last week)
claude-retro --no-judge       # count the friction signals only, no Claude calls
```

A retrospective on how your prompts went. It finds **friction** in the transcripts — a
resource that turned out not to exist, a correction ("no, I meant …"), an interruption, a
rejected tool call, a reversal ("roll it back"), a clarifying question (asked with the
question tool or at the end of a reply) — and ties each to the prompt that came before.
Claude then judges each session's episodes: was the **prompt** the cause, and how —
assumed something existed, left the target ambiguous, clashed with an earlier
instruction, gave no clear outcome, changed scope — and writes a better prompt. Only
high- and medium-confidence verdicts count; Claude exploring on its own, or making its
own mistake, doesn't.

The report — signals, causes, habits to keep, the worst episodes with your words and a
rewrite, and the **trend** — goes to `<work root>/_audit/quality/<from>_<to>_retro.md`;
`history.json` there keeps one line per period. Verdicts are cached in `judged.json`, so
re-running a period doesn't call the model again. The judge is `CWS_LLM_CMD`; unset, it is
`claude -p --model sonnet` (`--model` to change) with the Claude login your shell is on.

Recurring habits are worth moving into `_config/context.md`, so Claude applies them
without being told.

## claude-sessions

```
claude-sessions [N]      # the N most recent sessions (default 30)
claude-sessions -a       # all of them
claude-sessions --json   # as JSON, as claude-retro reads it
```

One line per session, newest first: last activity, session id, the folder it ran in
and the first prompt. Folders moved since are shown where they are now
(`_audit/moved-folders.json`), and a session is listed once even when a move left a
copy of its transcript under the old folder.

`--json` adds each session's auto-title and latest prompt (Claude Code keeps both in the
transcript), when it started, its request folder with name, ticket and task type, and the
`config_dir` to resume it with. A session belongs to the nearest folder with a
`.session.json` above where it ran, else the `YYYY/MM/DD/slug` folder it is in, else
the one it was assigned to in `_audit/session-folders.json`.

## claude-md-email

```
claude-md-email FILE.md             # copy it, formatted, to the clipboard
claude-md-email FILE.md --open      # open it as a web page instead
claude-md-email FILE.md --html OUT  # write the HTML ('-' for stdout)
```

Renders Markdown with pandoc and styles it with `templates/md-email.css` — black on white,
Calibri 11pt, bordered tables with shaded headers — so it pastes into Outlook looking
like an email, whatever theme your editor uses. The styles are written onto every
element, because Outlook drops a `<style>` block on paste. The clipboard also gets the
Markdown as plain text.

Clipboard: macOS natively; WSL through Windows PowerShell (`Set-Clipboard -AsHtml`);
Linux with `wl-copy` (Wayland) or `xclip`.

## The app adapters

`CWS_APP="t3"` or `"paseo"` presets `CWS_OPEN_CMD`, `CWS_PLACE_CMD` and `CWS_RESUME_CMD`. You
don't run the adapters by hand.

### T3 Code: claude-t3-sync, claude-area

```
claude-t3-sync                 show what a sync would change
claude-t3-sync --apply         make the changes; an undo file goes to _audit/t3/
claude-t3-sync --undo FILE     put back what that run changed
claude-t3-sync --open DIR      add DIR to T3 Code under its title, or retitle it, and open it;
                               a request folder with no thread yet gets one, with a kickoff
               [--prompt TEXT]  start a thread with TEXT instead, and open it
claude-t3-sync --thread ID [--fallback DIR]
                               open the T3 thread that ran Claude session ID, in the T3 app
                [--days N] [--limit N]
```

[T3 Code](https://github.com/pingdotgg/t3code) makes one project per folder its sessions ran
in, so every request folder becomes a project named after the folder. A sync:

- **titles** each request folder's project `TICKET · YYYY-MM-DD · name`, from `.session.json`,
  so T3's search and sorting work by ticket and date;
- **removes** a project that has **no threads** and whose folder has been idle for `--days`
  (`CWS_T3_IDLE_DAYS`, 14) — no file changed and no session written. A project with threads stays: T3 can only
  remove it by deleting its threads. Turn on T3's *Settings → Labs → Boring sidebar (group by
  project)* and a project whose threads are all settled drops out of the sidebar by itself.

Projects outside the request folders (repos, the work root) are left alone. Without `--apply`
it only lists the changes; `--limit N` makes the first N (newest folders first), to try it on a
few. Every change goes through T3's own `t3` command (`CWS_T3_BIN`, else `t3` on PATH, else
`~/.t3/bin/t3`); each one made is written to `_audit/t3/sync-<time>.jsonl`, and `--undo` with
that file renames the projects back and re-adds the removed ones under their old titles. The
project list is read from T3's database, read-only, because `t3` has no command that lists
projects; after a T3 update that changes it, the sync stops with a message instead of guessing.

`--thread ID` finds the T3 thread that ran a Claude session — a thread T3 started records the
session it runs, one imported from Claude's history is named after it — and opens it in the T3
desktop app through its app link, `t3code://threads/<environment>/<thread>` (`t3 app` would only
open a new thread in the project). With no such thread (never run in T3, or deleted there),
`--fallback DIR` opens DIR's project instead.

`--open DIR --prompt TEXT` starts a thread in DIR's project with TEXT as its first message
(`t3 thread start`) and opens it. T3 runs it on its default Claude instance and model for the
project (*Settings > Providers*); `--profile` and `CWS_T3_MODEL` are gone since 3.1.0.

`claude-area --dir DIR PROJECT [TYPE]` puts a request under the heading `PROJECT/TYPE` in T3's
sidebar (`none` takes it out, `--anchors` makes every heading in use show, `--gc` compacts the
data). T3 groups folders that share a git remote and names the group after its last two parts,
so each heading is one git directory outside the work root, with the placeholder remote
`https://sessions.invalid/PROJECT/TYPE.git`, and the request's `.git` is a one-line pointer to it.
Only that file changes; T3 shows the change within 15 minutes. `ad-hoc/<type>` headings from
before 4.0 are the same git directories.

### Paseo: claude-paseo

```
claude-paseo --open DIR [--prompt TEXT]
claude-paseo --place DIR
claude-paseo --resume ID --dir DIR
```

A project is a Paseo project (an empty anchor folder per project under
`~/.local/share/claude-worksessions/paseo/`, its id kept in `paseo.json` there), a request folder
its workspace (anywhere: the folder doesn't move), a session an agent. `--open` makes the project
and workspace the first time, starts an agent with TEXT (a new workspace without TEXT gets the
kickoff prompt) on `CWS_PASEO_PROVIDER` (default `claude`), and opens the app. `--resume` brings a
past session in with `paseo import`. Paseo's CLI can't move a workspace to another project, so
after a project change `--place` says where the workspace stays.

Needs the Paseo daemon (`paseo daemon start`). Start it from a clean login shell: agents inherit
its environment.

