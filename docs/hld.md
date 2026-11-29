# claude-worksessions — High-Level Design

| | |
|---|---|
| System | claude-worksessions |
| Version | 4.0.0 |
| Companion documents | [Low-Level Design](lld.md) · [User guide](user-guide.md) |

## 1. Purpose

claude-worksessions turns an AI coding agent from a tool you open anywhere into an accountable
way of working. Every piece of work gets its own folder with its ticket and project. Search,
the time audit and the weekly review are rebuilt from what the agent already records. Nothing
needs maintaining by hand, and nothing in it is tied to one app or one model provider.

## 2. Goals and non-goals

**Goals**

| # | Goal |
|---|---|
| G1 | One folder per request (`YYYY/MM/DD/HH-mm-ss_slug/`) with its ticket, project and type, so every piece of work is findable and attributable. |
| G2 | A project and a type per request, the T3 heading `project/type`, each from a list that can grow but only through checks that keep it free of near-copies and junk. |
| G3 | An audit of time worked per day, week and month, per ticket and project, derived from the transcripts, with no timers. |
| G4 | Search across every past session, opening the one you pick in the app you use. |
| G5 | Weekly tracker and report filled from sessions plus Teams, calendar, mail and Jira, with human decisions remembered in a ledger. |
| G6 | A retrospective on prompts: where work stalled and a better way to ask. |
| G7 | Any app (T3 Code, Paseo, an editor, a terminal) and any model provider, through config lines, not code. |
| G8 | One config file per user, in a synced work root, so the setup moves between machines. |

**Non-goals**

- Running or replacing the agent or the app. The system starts them and reads their files.
- Writing to Jira, Teams, mail or calendars. Skills read them; outputs are local files and the clipboard.
- A server or a shared database. Everything is local files plus a synced folder.
- Multi-user use. One person's work root and history.
- Guarding sessions while they run (removed in 4.0: unused).

## 3. Context

```mermaid
flowchart LR
  U[User] --> N[claude-new]
  N --> P[claude-project<br/>the project list]
  N -->|CWS_OPEN_CMD| APP[the app<br/>T3 Code · Paseo · …]
  P -->|CWS_PLACE_CMD| APP
  APP --> AG[the agent<br/>Claude Code, Codex, …]
  AG -->|transcripts .jsonl| T[(History<br/>CWS_CLAUDE_HOMES/*/projects)]
  N --> W[(Work root<br/>request folders + _config + _audit)]
  T --> PY[claude-audit · claude-search<br/>claude-sessions · claude-retro]
  W --> PY
  PY -->|CWS_RESUME_CMD| APP
  PY -->|CWS_LLM_CMD| LLM[any model CLI]
  P -->|CWS_LLM_CMD| LLM
  SK[Skills<br/>installed separately] --> PY
  SK --> W
```

## 4. Architecture

| Layer | Components | Responsibility |
|---|---|---|
| **Entry** | `claude-new` | create a request folder, give it a project, open it in the app |
| **Metadata** | `.session.json`, `claude-project`, `claude-type`, `_config/projects.json` | what a request is: ticket, project, type, goal, audit flag |
| **Core** | `claude-audit` (also the library) | config, app templates, the model command, the project registry, transcripts, the ledger |
| **Derived data** | `claude-audit`, `claude-search`, `claude-sessions`, `claude-retro` | read-only views over transcripts and folders |
| **Decisions** | weekly-review skill, `claude-audit --propose/--apply`, ledger | human decisions recorded once and reused |
| **App adapters** | `claude-t3-sync` + `claude-area` (T3 Code), `claude-paseo` (Paseo) | open, place and resume in one app; nothing else knows the app |
| **Output** | `claude-md-email`, CSV exports, reports | share results |

**Ports to the outside**, all in `config.env`:

| Port | What it is | Preset by `CWS_APP` |
|---|---|---|
| `CWS_OPEN_CMD` | open a new request | yes |
| `CWS_PLACE_CMD` | show it under its project in the app | yes |
| `CWS_RESUME_CMD` | open a past session | yes |
| `CWS_LLM_CMD` | ask a model: prompt on stdin, answer on stdout | no (default `claude -p`) |
| `CWS_CLAUDE_HOMES` | where transcripts are read | no (default `~/.claude`) |

## 5. Data

| Store | Location | Written by | Read by |
|---|---|---|---|
| Config | `<work root>/_config/config.env` (linked from `~/.config/claude-worksessions/`) | `install.sh`, the user | everything |
| Project list | `_config/projects.json` | `claude-project` only | everything |
| Standing context, app rules | `_config/context.md`, `config/apps/<app>.md` or `_config/app.md` → `<work root>/CLAUDE.md` | the user, `install.sh` | every agent session |
| Request folder | `YYYY/MM/DD/HH-mm-ss_slug/` | `claude-new`, the agent, the user | everything |
| Request metadata | `<request>/.session.json` | `claude-new`, `claude-project` | audit, search, sessions, adapters |
| Transcripts | `<config dir>/projects/<encoded cwd>/<id>.jsonl` | the agent | audit, search, sessions, retro |
| Activity, ledger, Jira cache | `_audit/activity/`, `_audit/review/` | skills; `claude-audit --apply` | audit, search |
| Adapter state | `~/.local/share/claude-worksessions/` (T3 headings' git dirs and anchors; Paseo anchors and ids; the ticket → project index) | the adapters, `claude-project` | the same |

**Principles.** Derive, don't record: time, sessions and search are rebuilt from transcripts on
every run; the only hand-kept data is the ticket, project and goal, the project list, and review
decisions. One writer per store. Old values keep working: a merged project's slug and a pre-4.0
`ad-hoc` + type both resolve through aliases, so no request folder is rewritten.

## 6. Key flows

### 6.1 Start a request

```mermaid
sequenceDiagram
  participant U as User
  participant N as claude-new
  participant P as claude-project
  participant A as the app
  U->>N: claude-new "topic" (ticket asked, Enter = none)
  N->>N: mkdir YYYY/MM/DD/HH-mm-ss_slug, write .session.json
  N->>P: pick --dir (hint: -A)
  P->>P: ticket's last project, else the model's pick from the active list, else the fallback
  P->>A: CWS_PLACE_CMD (T3 heading / Paseo project)
  N->>A: CWS_OPEN_CMD (first message: the goal; act if clear)
```

### 6.2 Audit and weekly review

```mermaid
sequenceDiagram
  participant S as weekly-review skill
  participant M as Microsoft 365 / Jira
  participant A as claude-audit
  participant L as ledger
  S->>M: calendar, chats, sent mail, OOO, Jira issues
  S->>A: write _audit/activity/*.json, _audit/review/jira.json
  S->>A: --week D --propose
  A-->>S: proposals: links (session ↔ meeting/mail/chat), task candidates
  S->>A: --apply decisions.json
  A->>L: merge decisions
  S->>A: --reconcile, summary, --report
```

## 7. Design decisions

| # | Decision | Alternatives | Rationale |
|---|---|---|---|
| D1 | A dated folder per request | one folder per ticket; free-form | transcripts record the folder a session ran in, and the audit attributes through it; most work has no ticket |
| D2 | Metadata in a small `.session.json` next to the work | a central database | travels with the folder, readable by every tool and by the agent |
| D3 | Time derived from transcript timestamps, gaps capped | timers | no discipline required |
| D4 | Two labels, project and type, from guarded lists; both are asked (numbered lists, Enter for the ticket's last, `+` to add through the checks); the model picks a project only without a terminal, and never adds | free text; project only (the first 4.0 build); asked at every start (before 4.0) | the questions created friction, not the labels; `project/type` is how the user reads the sidebar; closed lists with checks keep headings meaningful |
| D5 | No app or provider in the core: three app templates, one model command | code per app; Claude-only calls | switching T3 → Paseo, or Claude → another provider, is config |
| D6 | Adapters keep their own state outside the synced work root | in the work root | app state is per machine; the work root stays app-neutral |
| D7 | Standard-library Python, scripts loading scripts | a package with dependencies | install is a symlink; runs on the system Python |
| D8 | Human decisions in a ledger changed only by `--apply` | editing the tracker | decisions made once and replayed |
| D9 | Skills do the connector work; commands stay offline | commands calling APIs | no credentials in the tool |
| D10 | Remove what isn't used (guard, hooks, delete, type/goal/wait, VS Code, yazi) | keep them switched off | measured: almost no use in 60 days; less to maintain and explain |

## 8. Constraints and risks

| Risk | Mitigation |
|---|---|
| The agent changes its transcript format | parsing is defensive; tests pin the fields used |
| Another provider's sessions aren't Claude Code transcripts | not read yet (LLD §14): a reader per format is the next step once such sessions exist |
| T3 or Paseo change their CLI or behaviour | the adapter is the only code that knows; its tests stub the CLI |
| Transcripts deleted by retention | installer sets `cleanupPeriodDays` to 3650 |
| A synced folder keeps old requests online-only, so reads stall | keep the work root on the device (user guide §13) |
| The project list drifts into near-duplicates | `add` checks, `merge` with aliases, a cap |
