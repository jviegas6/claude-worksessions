# claude-worksessions — Low-Level Design

| | |
|---|---|
| System | claude-worksessions |
| Version | 4.0.0 |
| Companion documents | [High-Level Design](hld.md) · [User guide](user-guide.md) |

This document describes the implementation as it is. Function names refer to the file named
in each section's title.

- [1. Repository layout and conventions](#1-repository-layout-and-conventions)
- [2. Configuration](#2-configuration)
- [3. Installation](#3-installation)
- [4. claude-new](#4-claude-new-shellworksessionszsh)
- [5. Data formats](#5-data-formats)
- [6. claude-audit](#6-claude-audit)
- [7. claude-sessions](#7-claude-sessions)
- [8. claude-search](#8-claude-search)
- [9. claude-project](#9-claude-project)
- [10. claude-retro](#10-claude-retro)
- [11. App adapters](#11-app-adapters)
- [12. Output utilities](#12-output-utilities)
- [13. Skills](#13-skills)
- [14. Known limitations](#14-known-limitations)
- [15. CI, release and tests](#15-ci-release-and-tests)

---

## 1. Repository layout and conventions

| Path | Contents |
|---|---|
| `bin/` | the commands. Python 3 (standard library only). Symlinked into `~/.local/bin` |
| `shell/worksessions.zsh` | zsh functions, sourced from a managed block in `~/.zshrc` |
| `install.sh`, `uninstall.sh` | zsh; set up and remove everything outside the repo |
| `config/*.example.*` | seeds for `<work root>/_config/` |
| `templates/CLAUDE.md.tmpl`, `templates/md-email.css` | the work root's `CLAUDE.md`; `claude-md-email`'s styles |
| `config/apps/<app>.md` | the app's rules for the agent, rendered into `CLAUDE.md` as `{{APP_RULES}}` |
| `tests/` | pytest suite |
| `docs/` | this document, the HLD, user guide, command reference, configuration, folder layout, releasing |
| `VERSION`, `CHANGELOG.md` | release metadata (§15) |

**Module loading.** Python commands don't `import` each other. A loader function
(`load_audit`, `load_sessions`) uses `importlib.machinery.SourceFileLoader` on the sibling script
next to `realpath(__file__)`, falling back to `~/.local/bin/<name>`:

- `claude-sessions`, `claude-search`, `claude-project`, `claude-area`, `claude-t3-sync`,
  `claude-paseo` → `claude-audit` (as `CA`), the core: config, app templates (`app_cmd`, `fill`,
  `run_template`), the model command (`llm`), the project registry (`load_projects`,
  `project_index`, `project_of`), `kickoff_prompt`, transcripts, `.session.json`, the ledger
- `claude-retro` → `claude-sessions` (as `CS`), and `CS.CA`

Importing `claude-audit` runs `load_config()` and fixes every path (`DEFAULT_ROOT`, `LEDGER_PATH`,
…) at import time, which is why the tests re-import scripts per test.

**Conventions.** Atomic writes use `<file>.tmp` + `os.replace`. Timestamps written by the shell
are UTC ISO-8601 with `Z`; folder names and audit days use local time. Stable ids are
`prefix + sha1(parts joined by \x1f)[:10]`.

---

## 2. Configuration

### 2.1 Location

`<work root>/_config/config.env`, linked from `~/.config/claude-worksessions/config.env`.
`$CWS_CONFIG` overrides the path for every reader.

### 2.2 Readers

| Reader | Accepts | Values | Precedence |
|---|---|---|---|
| zsh `_cws_load_config` (`shell/worksessions.zsh` L10–30) | `^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$`, any variable name | quoted: up to the first closing quote; bare: ` # comment` and trailing blanks removed; `$HOME`/`${HOME}` expanded | **the file overwrites** an environment variable of the same name (`typeset -g`) |
| Python `load_config` (`claude-audit`) | `^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$` (an `export KEY=` line doesn't match) | same rules | **`CWS_*` environment variables override** the file |

A missing file leaves the defaults.

### 2.3 Keys

[Configuration](configuration.md#configenv) lists every key with its default. The ones that change
behaviour in code:

| Key | Consumers |
|---|---|
| `CWS_WORK_ROOT` (fallback `CLAUDE_WORK_ROOT`) | all |
| `CWS_CLAUDE_HOMES` (default `~/.claude`) | transcript discovery (Python and shell), installer (retention, old hooks out) |
| `CWS_APP` (`CWS_OPEN` before 3.1) | `APP_PRESETS` in `claude-audit`, `_cws_open_cmd` in the shell, the installer (`config/apps/<app>.md`) |
| `CWS_OPEN_CMD`, `CWS_PLACE_CMD`, `CWS_RESUME_CMD` | `claude-new`; `claude-project set`/`pick`; `claude-search` |
| `CWS_LLM_CMD` | `CA.llm`: `claude-project pick`, `claude-search --ai`, `claude-retro` |
| `CWS_PROJECTS_MAX`, `CWS_PICK_TIMEOUT` | `claude-project` |
| `CWS_PROJECTS`, `CWS_TYPES` | `claude-project init` only |
| `CWS_T3_*`, `CWS_AREAS_DIR` | `claude-t3-sync`, `claude-area` |
| `CWS_PASEO_BIN`, `CWS_PASEO_PROVIDER`, `CWS_PASEO_DIR` | `claude-paseo` |

Environment-only: `CWS_CONFIG`, `CWS_PYTHON` (interpreter for shell JSON helpers), `CWS_OS`
(OS override), `CWS_CACHE_DIR`, `XDG_CACHE_HOME`, `CLAUDE_WORK_ROOT`, `CLAUDE_CONFIG_DIR`.

### 2.4 Other `_config/` files

| File | Seeded from | Read by |
|---|---|---|
| `context.md` | `config/context.example.md` | `install.sh` → inlined into `<work root>/CLAUDE.md` as `{{CONTEXT}}` |
| `review-rules.md` | `config/review-rules.example.md` | weekly-review skill |
| `projects.json` | `claude-project init` | every command, through `CA.load_projects` |
| `app.md` (optional) | — | `install.sh` → `{{APP_RULES}}`, instead of `config/apps/<app>.md` |

Seeds are copied only when the file is missing.

---

## 3. Installation

### 3.1 `install.sh` flags

| Flag | Effect |
|---|---|
| `--config FILE` | use this config |
| `--dry-run` | print `[dry-run] …` instead of changing anything |
| `--no-brew` | skip package and curl installs |
| `--no-bootstrap` | install nothing; report what's missing |
| `--reconfigure` | ask the basic settings again |
| `--update [vX.Y.Z]` | move the checkout to a release, then install |
| `--edge` | follow `main` |
| `--yes` / `-y` | never prompt |

Requires zsh (exits 1 otherwise). Backups are `<file>.bak-YYYYmmdd-HHMMSS`; symlinks are never
backed up.

### 3.2 Steps, in order

0. **Sanity.** The repo must contain `shell/worksessions.zsh`, `templates/CLAUDE.md.tmpl`,
   `bin/claude-audit` and `config/config.example.env`.
1. **Update** (with `--update`/`--edge`), `update_repo`: needs a clean checkout
   (`git status --porcelain` empty); `fetch --tags`; target = the given tag, `main`, or the newest
   `v*` tag (`sort -V`); checkout (`pull --ff-only` for main); prints the CHANGELOG sections gained.
2. **Configuration.** Resolves the config (existing link, `--config`, or asks for the work root).
   On first run copies the example with `CWS_WORK_ROOT` set, then (unless `--yes`/`--dry-run`)
   `configure_basics` (org, role, time zone, Windows zone name, example ticket, Atlassian cloud
   id, `CWS_CLAUDE_HOMES`).
   It then links `~/.config/claude-worksessions/config.env`, sources the shell file, takes the
   Claude config dirs from `CWS_CLAUDE_HOMES` (`~` expanded), and exports the render variables (`HOME`, `CWS_WORK_ROOT`, `CWS_ORG`,
   `CWS_USER_ROLE`, `CWS_TIMEZONE`, `CWS_TIMEZONE_WINDOWS`, `CWS_TICKET_EXAMPLE`, `CWS_JIRA_CLOUD_ID`).
3. **Prerequisites.** Wants `pandoc` (+ `curl` off macOS),
   Command Line Tools and Homebrew on macOS, and Claude Code. One confirmation, then:
   `xcode-select --install` (polls up to 30 min), Homebrew's installer (adds `brew shellenv` to
   `~/.zprofile`), `curl -fsSL https://claude.ai/install.sh | bash`, and packages via `brew` or
   `apt-get`/`dnf`/`pacman`/`zypper` (sudo when not root). Python is re-resolved and installed if
   missing.
4. **Work root.** Creates the root, `_audit`, `_config`, `_daily`; seeds `_config/*.md`; renders
   `CLAUDE.md` with `CONTEXT=$(<_config/context.md)` and `APP_RULES` (`_config/app.md`, else
   `config/apps/<CWS_APP>.md`, else empty).
5. **Claude config dirs** (§3.3): for each, **retention**, and the hooks releases before 4.0
   wrote (`claude-hook-*`, `claude-guard`) are taken out; the user's own stay. Nothing is linked
   between them and nobody is signed in: logins are the app's (T3 Code's providers, an IDE).
6. **Commands.** Symlinks `claude-audit claude-search claude-sessions claude-md-email
   claude-retro claude-project claude-t3-sync claude-area claude-paseo` into `~/.local/bin`;
   removes links into the checkout to commands that are gone (`claude-plan`, `claude-vscode`,
   `claude-delete`, `claude-hook-notfound`, `claude-hook-vague`, `claude-guard`).
7. **VS Code.** Removes `claudeCode.claudeProcessWrapper` when it still names the old
   `claude-vscode`. The sidebar extension and the yazi extras are no longer installed; what an older
   release installed is left in place.
8. **`~/.zshrc`.** A block between `# >>> claude-worksessions >>>` and `# <<< claude-worksessions <<<`
    with `PATH=$HOME/.local/bin:$PATH` and `source <repo>/shell/worksessions.zsh`. Identical →
    "block up to date"; different → replaced; absent → appended. Warns about legacy lines.
9. **Done.** Once a day, fetches tags and prints a notice when a newer release exists; says to run
    `claude-project init` when there's no `projects.json`; warns if the login shell isn't zsh.

**Rendering** (`render SRC DST`): replaces `{{KEY}}` (`[A-Z_]+`) from the environment. A missing
key aborts that file and leaves the target untouched. Identical output → "unchanged"; otherwise
back up and write.

### 3.3 Claude config dirs

Each dir in `CWS_CLAUDE_HOMES` is created if missing and otherwise left as it is: links between
them made by releases before 3.1 (shared `projects`, `history.jsonl`, …) and `~/.claude` stay.

**Retention:** `cleanupPeriodDays` is set to 3650 where absent; a shorter explicit value is left
and warned about.

### 3.4 `uninstall.sh`

Removes: the `~/.local/bin` links that point into the repo (old `claude-plan`/`claude-vscode`
ones too); the `~/.zshrc` block (after a backup); the VS Code wrapper setting where it equals the
old `claude-vscode` path; the extension; our hook commands from `~/.claude/settings.json` and
every `~/.claude-*/settings.json` (dropping empty groups, events and `hooks`); a `worksessions`
plugin left by 2.35–2.38 and its marketplace, from every config dir; the config link. Keeps: the
work root, `_config/`, the Claude config dirs and history, links between them, retention, yazi
config, packages.

---

## 4. claude-new (`shell/worksessions.zsh`)

On sourcing: loads the config (§2.2); sets `CWS_PYTHON` (`/usr/bin/python3`, else `python3`),
`CWS_CONFIG`, `CLAUDE_WORK_ROOT` (`CWS_WORK_ROOT` → `CLAUDE_WORK_ROOT` → `~/work_sessions`),
`CWS_CLAUDE_HOMES` (default `~/.claude`) and `CWS_TICKET_EXAMPLE`. It doesn't touch
`CLAUDE_CONFIG_DIR`. `claude-new` is the only command it defines.

**Options** (parsed while the argument starts with `-`):

| Option | Effect |
|---|---|
| `-t/--ticket T` | ticket |
| `-A/--project P` | project slug, passed to `claude-project pick --project` |
| `-T/--type T` | records `task_type` (never asked) |
| `-g/--goal G`, `--done TEXT` | goal (default: the name) and done-when |
| `--path DIR` (repeatable) | a folder outside the request that is part of the work; must exist; stored absolute in `paths` |
| `-n/--no-audit`, `-a/--audit` | audit off; on (the default) |
| `--prompt TEXT` | `{prompt}` in `CWS_OPEN_CMD` |
| `--new` | no offer to continue in a recent folder on the ticket |
| `-l/--list` | 15 newest request folders with `ticket type no-audit` |
| `-F/--front T` | type, passed to `claude-project pick --type` |

A first word shaped like a ticket (`^[A-Z][A-Z0-9]+-[0-9]+$`) is the ticket when `-t` is absent.
The rest is the name (asked when empty). On a terminal with no ticket it asks once; blank is
`Other`; `_claude_new_ticket` normalises it (uppercased, spaces removed; `OTHER`/`NONE`/`-` →
`Other`; else it must match the ticket regex, or `claude-new` fails).

**Folder:** `$CLAUDE_WORK_ROOT/$(date +%Y/%m/%d/%H-%M-%S)_<slug>`. Slug: lowercase, non-`[a-z0-9]`
→ `-`, runs collapsed, trimmed, cut to 60, `session` if empty. An existing name gets `-2`, `-3`, …

**After writing `.session.json`** (§5.1): prints `→ <ticket> [<type>] <relpath>`, `cd`s in, runs
`claude-project pick --dir <folder> [--project P] [--type T]` when `claude-project` is on PATH (failure
ignored), reads the project it wrote, then runs `CWS_OPEN_CMD` (`_cws_open_cmd`: the config's,
else the `CWS_APP` preset; empty → prints the folder path). `_cws_run_template` replaces
`{dir} {title} {prompt} {project}` with `${(q)…}`-quoted values and `eval`s the result, so each
value is one word and an empty one is `''`. Continuing in a recent folder runs `CWS_OPEN_CMD`
only. `ended_at` is never written: nothing waits for the app.

---

## 5. Data formats

### 5.1 `.session.json`

| Field | Set by | Notes |
|---|---|---|
| `name`, `slug` | `claude-new` | |
| `profile` | `claude-new` before 3.1 | ignored since 3.1 (the app picks the login) |
| `ticket` | `claude-new` | `PREFIX-123` or `Other` |
| `project` | `claude-project` | a project slug, resolved through aliases (`CA.project_of`) |
| `front` | `claude-type` (`claude-area` before 4.0) | the type's slug, resolved through aliases (`CA.type_of`) |
| `task_type`, `session_types` | `claude-new -T`; `claude-type` before 4.0 | the audit's `task_type` column; `session_types` wins |
| `goal`, `done_when` | `claude-new` | the kickoff prompt |
| `paths` | `claude-new --path` | folders outside the request that are part of the work |
| `waiting`, `goal_history` | `claude-wait`, `claude-goal` before 4.0 | no longer read |
| `audit` | `claude-new` | only literal `false` excludes |
| `started_at`, `ended_at` | `claude-new` | UTC; `ended_at` stays `null` for `-c` |
| `host`, `path` | `claude-new` | |

### 5.2 `_audit/` files

| File | Shape |
|---|---|
| `moved-folders.json` | `{old path: new path}`; exact match first, else the first `old + "/"` prefix |
| `session-folders.json` | `{session id: request folder}`; used when a session's cwd carries no metadata |
| `no-audit.txt` | one session id per line; `#` comments |
| `activity/YYYY-MM-DD.json` | `[events]` or `{"events": [...], "subjects": {session id: subject}}`; event: `source` (`meeting` `email` `chat` `personal` `leave` `notice`), `start` (required, local ISO), `end`, `title`, `counterparties`, `detail`, `ref`, `subject`. `claude-audit --schema` prints the contract |
| `review/ledger.json` | §6.6 |
| `review/jira.json` | `[{key, summary, status, updated, mine}]` |
| `review/proposals_<monday>.json`, `review/decisions_<monday>.json` | §6.7 |
| `claude-audit_<label>_<view>.csv` (+ `_breakdown.csv`) | §6.2 |
| `quality/<from>_<to>_retro.md`, `quality/history.json`, `quality/judged.json` | §10 |
| `projects/merge-*.jsonl`, `projects/backfill-*.jsonl` | one line per changed request: `{folder, project, front}` before the change, for `claude-project undo` |

### 5.3 Transcript fields used

From Claude Code's `<id>.jsonl` (one JSON object per line): `timestamp`, `promptId`, `type`
(`user`, `assistant`, `ai-title` → `aiTitle`, `last-prompt` → `lastPrompt`, `cost-state` →
`totalCostUSD`, `totalLinesAdded`, `totalLinesRemoved`, `modelUsage`), `cwd`, `gitBranch`,
`version`, `isSidechain`, `isMeta`, `message.content` (text blocks, `tool_use` inputs,
`tool_result`). Files named `agent-*` (sub-agent logs) are skipped.

---

## 6. claude-audit

### 6.1 CLI

**Period** (`resolve_period`; default the current Monday–Sunday week):
`--day [DATE]`, `--week [DATE]`, `--month [YYYY-MM]` (summary uses the weeks that start in the
month), `--from DATE [--to DATE]` (`--to` defaults to today). Dates: `YYYY-MM-DD` or `today`.
Conflicting or malformed periods exit 1.

**Views**, first match wins: `--propose` > `--by-type` > `--sessions` > `--reconcile` > `--detail` >
summary. `--detail` with `--reconcile` is rejected.

**Output:** `--copy` (TSV to the clipboard: summary uses the tracker's columns with no header;
other views include a header), `--csv [FILE]` (default
`<root>/_audit/claude-audit_<label>_<view>.csv`; `-` = stdout with messages on stderr; the summary
also writes `<name>_breakdown.csv`).

**Advanced** (`--help-all`): `--apply FILE`, `--ledger PATH`, `--activity PATH`, `--schema`,
`--busy-cap MIN` (5), `--read-cap MIN` (2), `--round-to MIN` (30), `--min-subject MIN` (10),
`--util-step PCT` (10), `--with-type`, `--no-type`.

Every run lists weekdays up to today with no activity file.

### 6.2 Output columns

| View | Columns |
|---|---|
| summary | the tracker's 14 headers (`REVIEW_COLUMNS`, including its own spelling "Refernce Architectures"), first header `Day` or `Week`, + `Task Type` unless `--no-type` |
| breakdown | row_id, week, task, ticket, utilization, hours (rounded up to 0.5 h), hours_exact, sessions, meetings, emails, chats, confirmed, declared, auto_mapped, inferred, standalone, flags_from, jira_status, flag_evidence, comments_from, task_types, subject_ids, subjects |
| `--detail` | date, weekday, start, end, source, task, ticket, task_type, title, subject, duration, duration_exact, worked, scheduled, counterparties, detail, cost_usd, event_id, subject_id, session_id, row_id |
| `--sessions` | date, weekday, start, end, worked_h, worked_exact, elapsed, ticket, task_type, title, folder, git_branch, turns, cost_usd, lines_added, lines_removed, models, last_prompt, session_id, cli_version |
| `--by-type` | task_type, sessions, hours, hours_exact, share, tickets, titles |
| `--reconcile` | side, status, ticket, task, summary, jira_status, updated, hours, activities, note |

### 6.3 Transcripts → session rows (`gather`)

1. `transcript_files()` — `*.jsonl` under each `CLAUDE_HOMES` dir's `projects` (links followed,
   `agent-*` skipped; a projects dir reached twice is walked once, a real path read once, and a
   session id already found in an earlier home skipped). Ids in `no-audit.txt` are skipped.
2. `read_session` — timestamps (tz-aware, sorted), turn starts (earliest timestamp per
   `promptId`), last `cost-state`, `aiTitle`, `lastPrompt`, the opening prompt and up to 40 prompts
   × 400 chars (for matching), first `cwd`/`gitBranch`/`version`; `cwd` through `moved_path`.
3. `session_meta(cwd)` — skips `audit: false`. `meta_for` falls back to `session-folders.json` when
   the cwd has no metadata.
4. `split_by_day` — local calendar days; cost booked to the last day. `build_row` per day; kept when
   its start is in the period.
5. Activity events are loaded and kept when they overlap the period.
6. `prepare_items` (§6.5) and an IDF table over item tokens.

**Worked time** (`worked_seconds`): within a turn, each gap counts up to `busy_cap` (300 s); from a
turn's last event to the next turn's start, up to `read_cap` (120 s); the last turn gets no reading
credit; fewer than two events = 0. `worked_h` is rounded up to `--round-to`.

**Attribution:** ticket and type only from `.session.json`; `task_type` =
`session_types[id]` else the folder's; a declared `Other` ticket = none; declared tickets in
`ignore_tickets` are dropped.

### 6.4 Subject time (`subject_seconds`)

Session worked time counts in full. A meeting adds its booked time only if no same-subject
session's start–end overlaps it. A subject made only of emails and chats counts each item's span
plus gaps capped at `read_cap`; otherwise emails and chats add nothing. `leave`, `personal` and
`notice` are excluded.

### 6.5 Subjects and tracker rows

**Subject assignment** (`prepare_items`): `_lkey` = session id, or `stable_id("evt_", source, start,
title)`. Precedence: ledger `assign[_lkey]` (confirmed) → the event's `subject` or the activity
file's `subjects` map (inferred) → `clean_title` (standalone; strips Re:/Fw:/Accepted: prefixes).
Jira keys (`[A-Z][A-Z0-9]{1,9}-\d{1,6}`, minus `JIRA_DENY`, restricted to `jira_prefixes` when set)
come from titles, text and folders.

**Rows** (`build_review`, per week):

1. Group items by subject. Mapping = `ledger.subjects[sub_id]`; else a single declared ticket of a
   registered task (`declared`). A subject under `--min-subject` and unmapped is *minor*.
2. `auto_map_small` maps minor subjects to the best `candidate_tasks` match (≥ 0.3) or
   `default_task` (`auto`).
3. Group by `(task, ticket)`; `(ignore)` dropped; unmapped → `(unmapped)`; ticket `Other` → the
   task's `default_ticket`.
4. Leave: workdays 09:00–17:00 covered, rounded to half days; a week override wins;
   `leave_pct` = leave/workdays × 100, rounded to the step.
5. Utilisation: overrides kept; `100 − leave − fixed` split by largest remainder (`allocate`),
   every row with time gets at least one step; step halves (10→5→2→1) when rows ≥ steps.
6. Flags: substring hints (`FLAG_HINTS`) on titles, folders and details, rituals skipped, lines
   added > 0 → Development; overrides merged. Comments: week override → task `comments[ticket]` →
   subject names by time (160 chars). Meetings & Interactions = Yes when any meeting/mail/chat.
7. `(unmapped)` appears in the breakdown, never pasted; a Leave row when `leave_pct` > 0.
8. Row task type = the heaviest type by worked seconds.

**Detail** (`activity_view`) re-derives per bucket (by start); `duration` on each subject's first
row. `reconcile()` sums `duration_exact` per `row_id` against the breakdown's `hours_exact`
(tolerance 1 s).

**Reconcile** (`reconcile_view`): activities → tickets (`ok`, or `x` when unmapped); tickets → Jira
issues that are `mine`, not ignored and updated in the window: `ok` (booked), `?` (a look-alike by
token overlap ≥ 0.3, key mention, or shared words while active ±15 min), `x` (nothing).

### 6.6 Ledger (`_audit/review/ledger.json`)

```
{version:1, leave_task:"Leave", default_task:"", jira_prefixes:[], ignore_tickets:[],
 tasks:[{task, tickets[], default_ticket?, keywords[]?, paths[]?, comments{ticket:text}?, flags?}],
 assign:{item_key:{subject, status, at}}, reject:[[k1,k2]],
 subjects:{sub_<sha>:{subject, task, ticket, status, at}},
 weeks:{monday:{leave_days?, rows:{"task|ticket":{comments?, flags?, utilization?, meetings?}}}}}
```

Saved atomically with sorted keys. A corrupt ledger exits 1 (it's loaded by every view).

### 6.7 Propose and apply

**`--propose`** (one week) writes `proposals_<monday>.json`: `links[]` (session ↔ meeting/mail/chat
within 36 h, sessions with ≥ 120 s worked; `score_link`: shared Jira key +0.6, same inferred subject
+0.35, 0.5 × weighted word overlap, meeting timing +0.25/+0.2/+0.15, mail ±15 min +0.15 or ±60 min
+0.1, chat ±10 min +0.15, capped at 1; tiers *likely* ≥ 0.6, *possible* ≥ 0.3) and `tasks[]`
(`candidate_tasks`: ticket in task +0.7, Jira summary +0.5 × similarity, folder path +0.35,
keywords up to +0.5; top 3). `weighted_overlap` uses IDF = log(1 + n/df) and ignores tokens in more
than 25 % of items.

**`--apply FILE`** merges: `assign` (confirmed), `reject` pairs, `remove_tasks`, `ignore_tickets`,
`tasks` (lists unioned, dicts updated, null deletes, scalars replaced), `subjects` (creates tasks,
adds tickets), `weeks` (rows merged per key; null clears), `jira_prefixes`, `leave_task`,
`default_task`. With no other view flag it stops after the merge.

### 6.8 Constants

busy cap 5 min · read cap 2 min · round-to 30 min · min-subject 10 min · util step 10 % · link
tiers 0.6/0.3 · link window 36 h · breakdown hours always rounded to 30 min · 40 prompts × 400
chars kept · comment 160 chars (48 on screen) · local time zone throughout.

---

## 7. claude-sessions

**CLI:** `claude-sessions [N]` (default 30), `-a/--all`, `--json`. Text: one line per session
(`YYYY-MM-DD HH:MM  <id>  <cwd>  <first prompt>`) and a resume hint.

**Rows** (`sessions()`): one per session id, most recent transcript copy wins; `cwd` from the head
through `moved_path` (else the project folder name); sorted newest first.

**Request folder** (`request_dir`): nearest `.session.json` above cwd within the root → the
`YYYY/MM/DD/<name>` folder containing cwd → `session-folders.json` → none.

**JSON** (`as_json`), consumed by `claude-retro`:

```
{ work_root,
  sessions: [{ id, mtime, cwd, config_dir, in_work_root, title, last_prompt, first_prompt|null,
               started|null, request: null | {path, name, started, ticket, task_type} }] }
```

`title`/`last_prompt` come from the transcript's tail (last 512 KiB; the whole file if either is
missing); `started` from the first timestamp in the first 200 lines.

---

## 8. claude-search

**CLI:** `claude-search QUERY… [--from DATE] [--to DATE] [--limit N (10)] [--all] [--ai]
[--no-pick] [--csv [FILE]]`.

**Index** (`build_index`), `~/.claude-session/cache/search-index.json`, version 2: per transcript
`{stamp: [mtime, size], doc}`; re-extracted only when the stamp changes. `doc`: `session_id`, `cwd`,
`title`, `start`, `end`, `worked` (300/120 caps), `tf` (per-field stem counts), `keys` (per-field
ticket keys), `snip` (prompts ≤ 20 000, assistant ≤ 30 000 chars). Fields: title (`ai-title` or the
opening prompt), prompts, assistant, tools (`tool_use` inputs and `tool_result`s, 1 500 chars each,
200 000 total), folder (last two path parts), linked (activity assigned to the same subject).

**Terms:** lowercase alphanumerics, numbers dropped, `SYNONYMS`, stop words and short words
removed (except `KEEP_SHORT`), stemmed with `claude-audit`'s `_stem`. **Ticket keys:**
`\b([A-Za-z][A-Za-z0-9]{1,9})-(\d{1,6})\b`, uppercased, minus `JIRA_DENY`.

**Ranking** (`search`):

1. Each word → a concept: its stem (1.0) plus `EXPAND` words (0.5); a ticket key's Jira summary
   adds its stems at 0.35.
2. BM25 per field (k1 1.2, b 0.75), field weights title 6, prompts 3, linked 2, folder 2,
   assistant 1, tools 0.5; expansion words ignored in tools.
3. Phrase in title or prompts +6.
4. Ticket evidence: declared +12, booked in the ledger +10, mentioned in title/prompts/folder +8
   (tier 2), else in assistant/tools/linked +2 (tier 1).
5. Order: tier (ticket searches), score, start. Levels: ticket searches *on ticket* / *mentioned* /
   *related*; word searches *strong* (≥ 0.5 × top), *likely* (≥ 0.2), *possible*.
6. Without `--all`, *possible* is dropped; ticket searches show every *on ticket*, up to 3
   *mentioned* and 3 *related*.

**`--ai`** (`ai_rank`): the top 20 as JSON lines → `claude -p --no-session-persistence --model
haiku` (stdin, cwd temp dir, 240 s); keeps Claude's picks with its reason; on failure keeps the
local ranking.

**Output:** header, per result rank/level/time span/worked/task·ticket/title/why/snippet (220 chars)
and `cd <folder> && [CLAUDE_CONFIG_DIR=<home>] claude --resume <id>`: the home its transcript is in
(`home_of`), named only when it isn't what a bare `claude` uses (`resume_config_dir`). On a
terminal (no `--no-pick`) it offers to resume one (`os.execvp("claude", …)` with that
`CLAUDE_CONFIG_DIR`), or, when `CWS_OPEN_CMD` opens in T3 (or rank, level, score, session_id, start, end, worked, task, ticket, title, folder, why, snippet,
resume.

---

## 9. claude-project

**Registry** (`CA.load_projects`): `_config/projects.json`, `{version, fallback, type_fallback,
projects: [{slug, title, aliases, active, section, merged_into?}], types: [{slug, title, aliases,
active, merged_into?}]}`; a missing or malformed file (or list) reads as empty.
`CA.project_index(reg, kind)` maps every slug and alias (lower-cased) of `projects` or `types` to
its entry, retired entries first so a merged slug resolves to the one it went into.
`CA.project_of(meta)` resolves `project`, `CA.type_of(meta)` resolves `front`. One script serves
both lists: `claude-type` runs `claude-project`'s `main` with `kind=TYPE` (the list key, fallback
key, `.session.json` field, cap and command name). `lookup` also accepts a title in its `normal`
form.

**Checks on `add`**: `TITLE_RE` = `^[A-Za-z][A-Za-z0-9 &/\-]{2,39}$`; `slugify` (the "ad hoc"
spellings → `adhoc`, non-alphanumerics → `-`, cut to 40) must not be in the index; `near`
compares `normal` forms (lower-case, "ad hoc" → `adhoc`, non-alphanumerics dropped, a trailing `s`
dropped when longer than 3) of every title, slug and alias: equal, or `SequenceMatcher` ratio
≥ 0.85 when longer than 4, stops unless `--force`; active count < `CWS_PROJECTS_MAX`.

**set** writes `project` (or `front`), records the ticket's `{project, type}` in
`~/.local/share/claude-worksessions/ticket-projects.json` (local: reading every `.session.json`
through a synced folder is slow; an older plain-slug entry reads as the project), and runs
`CWS_PLACE_CMD` with `{dir} {project} {type} {title}` when the request has a project; a non-zero
exit is reported on stderr.

**ask** (`claude-project ask`, `claude-type ask`; `claude-new` runs both when stdin is a terminal,
each unless `-A` / `-F` gave it): prints the active entries numbered and `+`; reads a number or a
name (`lookup`); Enter = the ticket's last one when there is one; `+` reads a title and runs `add`
(a refusal is printed and it asks again); anything else asks again; end of input = none. Writes
`project` or `front` only.

**pick**: no project list → nothing. The project: the hint, else `project` already in
`.session.json` (asked), else the ticket's last active one, else `from_model` (one `CA.llm` call
with the active projects, fallback excluded, as `slug: title` lines and the request's name, goal
and ticket; the first word that is an active slug wins; any failure is no answer), else the
fallback with a hint to `add`. The type: the hint, else `front` already in `.session.json`, else
none with a hint to `claude-type set`. Never raises.

**merge / backfill** go through `apply_moves`, which logs each folder's old `project` and `front` to
`_audit/projects/` before writing; `undo` writes them back. `merge` also turns FROM inactive with
`merged_into`, moves its slug and aliases to INTO's aliases, and moves the fallback when FROM was it.

---

## 10. claude-retro

**CLI:** `--days N` (7) | `--week [DATE]` (last week), `--no-judge`, `--model` (sonnet), `--out`.

**Collection:** sessions from `claude-sessions` whose start or mtime falls in the period and that
have a real prompt (not `<…`, `[Request interrupted`, `Caveat:`).

**Signals** (`scan`, sidechain/meta records skipped), each tied to the prompt before it:

| Signal | Rule |
|---|---|
| clarifying question | an `AskUserQuestion` call, or the last assistant text before the next prompt ends in a question that matches `ASKS` and not `OFFER` |
| rejected tool call | a tool result containing "doesn't want to proceed" |
| missing data or resource | `MISSING` in the first 3 000 chars of an error or short result |
| interrupted | text starting "[Request interrupted" |
| correction | prompt starting no/nope/that's not/wrong/i meant/not what i/actually i/you misunderstood/that isn't |
| reversal | undo/revert/roll back/revoke/abandon/scrap that/forget it in the first 200 chars (not a correction) |

`collapse` merges per (signal, prompt).

**Judging:** sessions with episodes and no cached verdict, 5 in parallel, `claude -p --model <model>
--no-session-persistence`, prompt on stdin (episodes ≤ 24 000 chars), 600 s, 2 attempts. Verdicts:
`prompt_caused`, confidence, cause (`assumed-exists`, `ambiguous-target`, `conflicting-instructions`,
`missing-acceptance`, `scope-change`, `claude-error`, `normal`), a better prompt. Cached in
`judged.json` by a hash of the session's episodes; errors are retried next run.

**Report** `<root>/_audit/quality/<from>_<to>_retro.md`: summary, signal table, causes, habits to
keep (top 8), worst episodes (top 6), failures, trend (last 8 periods). `history.json` keeps one
entry per period (replaced on re-run; only when judged). Only high- and medium-confidence
prompt-caused verdicts count; `per_100_prompts` = caused / prompts × 100.

---

## 11. App adapters

**T3 Code** (`claude-t3-sync`, `claude-area`). `claude-t3-sync` is unchanged apart from the kickoff
(now `CA.kickoff_prompt`) and titles (`CA.thread_title`: `TICKET · name`). `claude-area --dir D
SLUG [TYPE]`: `group_of(project, type)` is `<project>/<type>` (`ad-hoc/<type>` is the pre-4.0
heading, the same git dir), or `sessions/<project>` without a type; `ensure_gitdir` makes `<CWS_AREAS_DIR>/<group with / →
-->.git` (bare-initialised, `core.bare false`, remote `https://sessions.invalid/<group>.git`, an
`info/exclude` of noisy files); `ensure_anchor` adds an empty project under
`<CWS_AREAS_DIR>/anchors/` to T3 once, titled `Project / Type`, so the heading shows with a single
request; the request's `.git` becomes `gitdir: <that dir>` (written atomically). A real `.git`
directory or a pointer elsewhere is refused. It never writes `.session.json`.

**Paseo** (`claude-paseo`). Every call is `<paseo> … --json`; an `error` object, a non-zero exit or
unparsable output stops it (`DAEMON_NOT_RUNNING` says how to start it). `ensure_project`: the id
remembered in `<CWS_PASEO_DIR|~/.local/share/claude-worksessions>/paseo/paseo.json`, else a
project whose path is the anchor folder `paseo/<slug>`, else `project create` on it; renamed to
the title when it differs. `open_request`: the workspace whose `cwd` is the folder's real path,
else `workspace create --isolation local --path D --title T [--project ID]` (project: the
request's, else the fallback, else none); then `run --no-wait --workspace W --title T --provider
<CWS_PASEO_PROVIDER|claude> <prompt or kickoff>` when a prompt is given or the workspace is new;
then `open -a Paseo` on macOS. `place` only reports a workspace under another project.
`resume`: `import ID --provider P --cwd D`.

---

## 12. Output utilities

### 12.1 `claude-md-email`

`claude-md-email FILE [--open | --html OUT]`. `pandoc FILE -f gfm -t html5` (a fragment); the CSS
at `<repo>/templates/md-email.css` is parsed (simple tag selectors only) and inlined onto every element
(Outlook drops `<style>` on paste), wrapped in a `<div>` with the body rule minus margin and
max-width. Clipboard: macOS via JXA (`NSPasteboardTypeHTML` + the Markdown as plain text); WSL via
`powershell.exe Set-Clipboard -AsHtml`; Linux via `wl-copy --type text/html` or `xclip -t text/html`.
`--open` writes a full page to `<tmp>/md-email/<stem>.html` and opens it; `--html -` writes the
fragment to stdout.

Stylesheet: Calibri/Arial 11pt black; h1–h3 16/14/12pt; tables collapsed, 1px #999 borders, header
background #e8eef7; code Consolas 10pt on #f3f3f3.

---

## 13. Skills

None ship with this package since 3.0.0; install them separately (e.g. with Skillshare). Their
contract with the commands:

- **Day files**: `_audit/activity/YYYY-MM-DD.json` in the schema `claude-audit --schema` prints,
  times already local, events carrying `subject`, calendar entries classed `leave` / `personal` /
  `notice`. A skill writes them from Microsoft 365; the commands never call the connectors (D7).
- **Review**: `claude-audit --week D --propose`, `--apply` on a decisions file, `--reconcile`, and
  `--report` for the weekly email; the ledger changes only through `--apply`.
- **Settings**: skills read `~/.config/claude-worksessions/config.env` at run time.

---

## 14. Known limitations

From reading the code; each is a candidate for an issue.

**Configuration and shell**

1. The zsh loader lets the config file overwrite environment variables, while the Python loader
   lets `CWS_*` environment variables win; `docs/configuration.md` describes only the latter.
2. A value containing `"` is written escaped by the installer (`cws_set`) but cut at the first quote
   by the loaders.
5. `ended_at` is never written: nothing waits for the app `CWS_OPEN_CMD` opens.
6. Stale references: `folder-layout.md` and `context.example.md` say `CLAUDE.md` imports
   `context.md` (it inlines it).
7. `--no-brew` doesn't stop the Command Line Tools, Homebrew or Claude Code installs; `--yes` on a
   first run leaves the example `CWS_CLAUDE_HOMES`.
8. Rendered files (`CLAUDE.md`) lag the repo until `install.sh` runs.

**claude-audit**

9. Which Claude login ran a session isn't recorded; resume lines take the home its transcript is in.
10. `audit: false` is checked on the cwd only, not on a folder assigned via `session-folders.json`.
11. `moved_path` takes the first matching prefix in file order, not the longest.
12. `(unmapped)` rows take a share of utilisation but aren't pasted, so pasted percentages can sum
    below 100 (a note says so).
13. Flag inference is plain substring matching ("fix" in "prefix").
14. A meeting is dropped when a same-subject session's span overlaps it, even if the session was
    idle.
15. No caching: every run re-reads every transcript. `--schema` text mentions a subjects CSV that
    isn't produced.

**Other commands**

17. `claude-search`: three `EXPAND` keys can never match (they're looked up by stem: "firewall" →
    "fw", "access" → "acces", "billing" → "bill"); snippets miss synonym-mapped words (an xfail
    test); a lowercase `word-123` in a query counts as a ticket; the index path ignores
    `CWS_CACHE_DIR`.
19. `claude-retro`: `ASKS` includes "or", so most trailing questions with "or" count.
20. `claude-md-email`: a self-closing tag with no CSS rule is rewritten with a doubled slash
    (`<br />` → `<br //>`); only simple tag selectors are supported.
21. `claude-new` runs `CWS_OPEN_CMD` with `eval`, and the Python commands run `CWS_PLACE_CMD`,
    `CWS_RESUME_CMD` and `CWS_LLM_CMD` through `/bin/sh` or `shlex`: the templates are your own
    config, trusted like a shell alias.
22. Only Claude Code transcripts are read: a session another provider's CLI records elsewhere is
    invisible to the audit and search until a reader for its format is added.
23. Paseo's CLI can't move a workspace, and `paseo run --title` didn't set a title in 0.18.1.

---

## 15. CI, release and tests

**`tests.yml`** (pull requests and pushes to `main`):

- `test`: Ubuntu and macOS, Python 3.12, zsh on Linux, `pytest`. `pyproject.toml` measures
  coverage of `bin/*` and fails under 95 %. Shell code is tested by running it (`zsh -fc`)
  against a temporary HOME with stubs; the adapters against stub `t3` and `paseo` commands.
- `install-linux`: a real `install.sh --yes` on a clean Ubuntu (Homebrew removed so apt is used),
  then in a login zsh: `claude-new -h` and `-l`, the Python commands' `--help`, `pandoc claude` on
  PATH, the `.zshrc` block and `CLAUDE.md` present; re-run must print
  "block up to date".

**`release.yml`** (push to `main` touching `VERSION`): reads `VERSION`; if the tag exists, stops;
extracts the `## [<version>]` section of `CHANGELOG.md` (fails if empty); creates an annotated tag
`v<version>` and a GitHub release marked Latest.

**Process** (`docs/releasing.md`): semver (major = the upgrade needs user action; minor = features;
patch = fixes); every change through a pull request; bump `VERSION` and add the changelog section on
the branch; merging releases.

**Tests** (≈ 395 pytest):

| File | Covers |
|---|---|
| `test_audit_core.py`, `test_audit_report.py` | config, app templates, the model command, transcripts, attribution, worked time, activity, ledger, subjects, links, tasks, every view, CSV, clipboard, propose/apply, reconcile, the weekly report |
| `test_project.py` | both lists, every check on `add`, rename, retire, set, pick (hint, ticket, model, fallback, for project and type), merge, backfill, undo, names by title |
| `test_area.py`, `test_t3_sync.py` | the T3 adapter: headings, pointers, anchors; the sync, open, threads, kickoff |
| `test_paseo.py` | the Paseo adapter against a fake `paseo` |
| `test_sessions.py` | rows, moves, tail reading, request folders, JSON |
| `test_search.py` | terms, keys, extraction, index cache, booking, ranking levels, ticket tiers, `--ai`, CSV, resume through the app |
| `test_quality.py` | `claude-retro` signals, judging, report, history |
| `test_md_email.py` | CSS parsing, inlining, rendering, clipboard per OS |
| `test_shell.py` | `claude-new` (ticket prompt, project pick, open templates, removed options), install and uninstall |
| `test_smoke.py` | the Python scripts load as modules |
