# Configuration

## Where the config is read from

1. `$CWS_CONFIG`, if set
2. `~/.config/claude-worksessions/config.env` — `install.sh` makes this a symlink to
   `<work root>/_config/config.env`

The zsh functions, `claude-audit`, `claude-search` and `install.sh` all read the same
file. Environment variables named `CWS_*` override it.

Format: `KEY="value"` lines, `#` comments, `$HOME` expanded. Nothing else is
interpreted — it is not executed as shell.

You don't have to write it by hand: the first `install.sh` asks for everything, and
`install.sh --reconfigure` asks again. Editing the file directly works
just as well — re-run `install.sh` afterwards so `CLAUDE.md` catches up.

## config.env

| key | default | used for |
|---|---|---|
| `CWS_WORK_ROOT` | `$HOME/work_sessions` | where request folders, `_audit/`, `_config/`, `_daily/` live |
| `CWS_ORG` | — | skills' wording; also ignored as a matching word in the audit |
| `CWS_USER_ROLE` | — | skills' wording ("a data/platform engineer at …") |
| `CWS_TIMEZONE` | `UTC` | IANA zone the recap normalises to |
| `CWS_TIMEZONE_WINDOWS` | `UTC` | the same zone as Outlook names it (e.g. `GMT Standard Time`) |
| `CWS_USER_NAME` | — | the weekly report's subject, `Weekly Report - <name>` |
| `CWS_REPORT_TO` | — | who the weekly report goes to, shown with the draft |
| `CWS_REPORT_DAY` | `Wed` | `claude-audit --report` covers the seven days before this weekday (Wed: Wednesday to Tuesday) |
| `CWS_REPORT_DUE` | — | the deadline shown with the draft (e.g. `18:00 CET`) |
| `CWS_ARCH_LOOKBACK_WEEKS` | `4` | `claude-audit --friday`: how far back a tracker phase counts as evidence for an active project |
| `CWS_ADR_REGISTER` | `_config/adr-register.md` | the Markdown table of ADRs (with a Status column) whose undecided rows are "decisions pending" |
| `CWS_TICKET_EXAMPLE` | `PROJ-123` | prompts and help text; any `PREFIX-123` or `Other` is accepted |
| `CWS_JIRA_CLOUD_ID` | — | the weekly review's Jira query (Atlassian MCP `getAccessibleAtlassianResources` gives it) |
| `CWS_CLAUDE_HOMES` | `~/.claude` | the Claude config dirs whose transcripts `claude-audit`, `claude-search`, `claude-sessions` and `claude-retro` read, space-separated; see [below](#claude-config-dirs) |
| `CWS_LLM_CMD` | `claude -p --model haiku --no-session-persistence` | every model call: prompt on stdin, answer on stdout; see [below](#the-model) |
| `CWS_PROJECTS_MAX` | `20` | `claude-project add` stops above this many active projects |
| `CWS_PICK_TIMEOUT` | `30` | seconds `claude-project pick` waits for the model; after that, the fallback project |
| `CWS_APP` | — | `t3` or `paseo`: presets the three templates below; see [below](#the-app) |
| `CWS_OPEN_CMD` | the app's | how `claude-new` opens a request |
| `CWS_PLACE_CMD` | the app's | how a request is put under its heading (project/type) in the app |
| `CWS_RESUME_CMD` | the app's | how `claude-search` opens a past session |
| `CWS_T3_BIN` | `t3` on PATH, else `~/.t3/bin/t3` | T3 Code's command, for `claude-t3-sync` and `claude-area` |
| `CWS_T3_PROVIDER`, `CWS_T3_MODEL` | the thread you used last in T3 | the provider instance id (T3's `providerInstances`, e.g. `claudeAgent`) and model of a thread `claude-t3-sync` starts in a project with no default model; T3 refuses one without them. Used only when both are set |
| `CWS_T3_IDLE_DAYS` | `14` | `claude-t3-sync` removes a request's T3 project after this many idle days, if it has no threads |
| `CWS_AREAS_DIR` | `~/.local/share/claude-worksessions/areas` | where the T3 headings' git data lives; keep it outside the synced work root |
| `CWS_PASEO_BIN` | `paseo` on PATH, else the one in `/Applications/Paseo.app` | Paseo's CLI, for `claude-paseo` |
| `CWS_PASEO_PROVIDER` | `claude` | the provider, or `provider/model`, of an agent `claude-paseo` starts |
| `CWS_PROJECTS`, `CWS_TYPES` | empty | read only by `claude-project init`, to seed a first list from a config before 4.0 |

Changing a value: edit the file, open a new terminal. Re-run `install.sh` when you
changed the work root or the Claude config dirs — the work root's `CLAUDE.md` is rendered from them. Org,
role, time zone, ticket example and Jira id are read by your skills at run time, so a new
session is enough.

## The app

Nothing in the commands knows an app. Three templates connect them to one:

| key | runs | placeholders |
|---|---|---|
| `CWS_OPEN_CMD` | `claude-new`, to open a new request | `{dir}` `{title}` `{prompt}` `{project}` |
| `CWS_PLACE_CMD` | `claude-project` / `claude-type` `set` and `pick`, to put it under its heading | `{dir}` `{project}` `{type}` `{title}` |
| `CWS_RESUME_CMD` | `claude-search`, to open a session you picked | `{session}` `{dir}` |

Each placeholder is replaced by its value, shell-quoted, so it stays one argument whatever it
holds. `CWS_APP` fills in whichever template isn't set:

| `CWS_APP` | `CWS_OPEN_CMD` | `CWS_PLACE_CMD` | `CWS_RESUME_CMD` |
|---|---|---|---|
| `t3` | `claude-t3-sync --open {dir} --prompt {prompt}` | `claude-area --dir {dir} {project}` | `claude-t3-sync --thread {session} --fallback {dir}` |
| `paseo` | `claude-paseo --open {dir} --prompt {prompt}` | `claude-paseo --place {dir}` | `claude-paseo --resume {session} --dir {dir}` |

A template set empty does nothing. With no app at all `claude-new` prints the folder's path and
`claude-search` resumes in the terminal. Another app is a line, not code:

```sh
CWS_OPEN_CMD="code {dir}"                  # VS Code
CWS_OPEN_CMD="open -a Terminal {dir}"      # a Terminal window (macOS)
```

`CWS_OPEN="t3"`, from a config before 3.1, means `CWS_APP="t3"`. The app's own rules for the agent
(T3's thread states, Paseo's workspaces) are `config/apps/<app>.md` in the repo; write
`_config/app.md` to use your own. `install.sh` puts them into the work root's `CLAUDE.md`.

Moving from T3 to Paseo: the `.git` pointer files `claude-area` wrote make Paseo list T3's heading
directories as projects. `claude-area --dir DIR none` takes one out.

## The model

Every model call (`claude-project pick`, `claude-search --ai`, `claude-retro`) runs
`CWS_LLM_CMD` with the prompt on stdin and reads the answer from stdout, so any provider's CLI
fits, e.g. `CWS_LLM_CMD="codex exec -"`. Unset, it is Claude Code in print mode with the model the
command asks for (haiku; `claude-retro --model`, sonnet by default), saving no session.

## Claude config dirs

Which Claude login a session uses — a subscription, a company gateway — is the app's choice:
T3 Code's or Paseo's providers, or the IDE. worksessions only
needs to know where their transcripts are: `CWS_CLAUDE_HOMES`, default `~/.claude`. A projects
dir that two of them share through a link is read once, and a session id found in an earlier dir
is not counted again. (`CWS_PROFILES`, from before 3.1, is no longer read.)

`install.sh` creates nothing between them and leaves links made by older releases alone.

## Transcript retention

Claude Code deletes transcripts it hasn't written to for `cleanupPeriodDays` days —
**30 by default**. Those transcripts are what `claude-audit`, the weekly review, the
daily recap and `claude-search` read, so `install.sh` sets
`"cleanupPeriodDays": 3650` (about ten years) in each `CWS_CLAUDE_HOMES` dir's `settings.json` where
it isn't set. A value you set yourself is kept; if it is shorter, `install.sh` warns
that the audit will lose older sessions.

## context.md — standing context

Copied into the work root's `CLAUDE.md` by `install.sh`, so every session in the work
root knows it without being told; the same text goes to `AGENTS.md` beside it. Codex and
GitHub Copilot read `AGENTS.md` only from a folder's git root down, and a request folder's `.git`
pointer makes it its own root, so `install.sh` also writes a personal instructions file for each
when the tool is installed: `~/.codex/AGENTS.md`, a pointer to the work root's `AGENTS.md`, and
`~/.copilot/copilot-instructions.md`, the rules themselves (Copilot asks before reading outside
the request folder). Both say they apply only inside the work root. A file there without the
`claude-worksessions` marker line is yours and is left alone. It is inlined rather than imported: Claude Code does
not expand an `@import` in a parent `CLAUDE.md` for a session running in a sub-folder,
and every session runs several folders down. Put the stable facts Claude would
otherwise rediscover: tenants, subscription ids, workspaces, storage accounts, repo
locations, naming quirks, hard-won rules of thumb, how you like answers. Ids and names
only — no secrets. After editing it, run `./install.sh` to copy it into `CLAUDE.md`.

## projects.json — the project list

Written only by [`claude-project`](commands.md#claude-project). See there for its fields and the
checks a new project passes.

## review-rules.md — weekly-review house rules

Read by the `weekly-review` skill before it proposes anything; where it's more
specific than the skill, it wins. Typical content: the default task for unticketed
work, epics that catch a programme's work, tickets to ignore. Week-by-week decisions
don't go here — they are recorded in `_audit/review/ledger.json` by
`claude-audit --apply`.
