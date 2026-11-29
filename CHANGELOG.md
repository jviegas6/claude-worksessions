# Changelog

## [4.0.0] — 2026-11-28

**Upgrading needs action**: run `claude-project init` and `claude-type init` (they show a first
project list from your `CWS_PROJECTS` and a first type list from your `CWS_TYPES`), then each
with `--apply`; replace `CWS_PROFILES`
with `CWS_CLAUDE_HOMES`; drop `CWS_AFTER_NEW_CMD`. `CWS_OPEN="t3"` keeps working as `CWS_APP="t3"`.

- **A project and a type per request, from two lists you control.** T3 shows a request under
  the heading `project/type` (`contact360/data`, `ad-hoc/access`). `claude-project` and
  `claude-type` keep the lists in `_config/projects.json` and are the only things that write it.
  `add` checks every new title: 3–40 characters, letters/digits/spaces/`& - /`, not a near-copy
  of an existing one (case, plurals, "ad hoc" spellings, close spellings), and at most
  `CWS_PROJECTS_MAX` (20) active projects or `CWS_TYPES_MAX` (12) active types. Also `rename`,
  `retire`, `merge` (the old slug becomes an alias), `init` (a first list from `CWS_PROJECTS`,
  plus `Ad hoc`, or from `CWS_TYPES`), `set`, `backfill` and `undo`; a name can be a slug, a
  title or an alias, in any case. `claude-new` asks for the project and then the type after the
  ticket, each from a numbered list: Enter takes the ticket's last one, `+` adds a new one
  through the same checks as `add`. `-A` and `-F` give them without asking. Without a terminal
  (a spin-off), a missing project is the ticket's last one, else the model's pick from the active
  list, else the fallback `Ad hoc`; the model never picks a type, and there is no fallback type. Requests from before keep their
  values (`project`, and the type in `front`), and `ad-hoc/<type>` headings keep their git data.
  The `[type]` thread-title prefix is gone. A project's optional `section` decides its part of
  the weekly report; the detail and activity CSVs gain a `project` column.
- **No app in the core.** `CWS_APP` (`t3`, `paseo`) presets three templates: `CWS_OPEN_CMD`
  (open a new request), `CWS_PLACE_CMD` (put it under its project's heading) and
  `CWS_RESUME_CMD` (open a past session from `claude-search`). `CWS_AFTER_NEW_CMD` and
  `claude-search --t3` are gone; `--cli` resumes in the terminal. `claude-area` is the T3 adapter
  only: one heading per project and type. The app's rules for
  Claude (T3's thread states, Paseo's workspaces) come from `config/apps/<app>.md` or
  `_config/app.md` into `CLAUDE.md`.
- **Paseo adapter, `claude-paseo`.** A project is a Paseo project (an empty anchor folder per
  project), a request folder its workspace, a session an agent: `--open` makes them once and
  starts the agent (`CWS_PASEO_PROVIDER`, default claude), `--resume` imports a past session.
  Paseo's CLI can't move a workspace, so `--place` says so instead.
- **Any model.** Every model call (project pick, `claude-search --ai`, `claude-retro`) runs
  `CWS_LLM_CMD`, prompt on stdin, answer on stdout; unset, it is `claude -p`.
- **Codex and GitHub Copilot get the same rules.** `install.sh` writes the work root's rules to
  `AGENTS.md` too, and, since those tools stop at a request folder's git root, a personal
  instructions file for each: `~/.codex/AGENTS.md` (a pointer) and
  `~/.copilot/copilot-instructions.md` (the rules), both limited to the work root and never
  overwriting a file of yours.
- **One Claude config dir by default.** `CWS_PROFILES` is gone; `CWS_CLAUDE_HOMES` (default
  `~/.claude`) lists where transcripts are read.

- **Removed what wasn't used.** Gone: `claude-delete`, `claude-guard` and the two prompt-quality
  hooks (`claude-hook-vague`, `claude-hook-notfound`), the task-type `claude-type` (the name now
  belongs to the type list), `claude-goal`,
  `claude-wait`, `claude-resume`, `ws`, `y`, the VS Code sidebar and the yazi extras. Use over the
  60 days before 2026-11-27 decided it: these had no or almost no calls outside the repo itself,
  and the guard and hooks were switched off. `install.sh` takes out their links and any hooks an
  older release wrote into a Claude config dir's `settings.json`; what an older release put in
  VS Code or `~/.config/yazi` is left in place.
- **`claude-new` asks only for the ticket**, and Enter means none (`Other`). No task type, goal
  or "count it in the review?" question: `-T`, `-g`, `--done` and `-n` still set them.
- **No `waiting` or `thread.md`.** `claude-audit` no longer reads `claude-wait` flags or
  `thread.md` notes for the weekly report (the `last_note` column and the Friday "Replies I owe"
  section are gone), and `claude-t3-sync` no longer keeps an idle project because of an old flag.
- **`claude-sessions` is a plain list again** (and the library `claude-retro` reads): no written
  files, folder listing, sizes or deletability in `--json`.
- `claude-md-email`'s stylesheet moved to `templates/md-email.css`.

## [3.1.2] — 2026-11-17

- **A new request starts working instead of waiting.** The opening prompt `claude-t3-sync`
  gives a request's thread no longer ends "then wait for my instructions": when the goal is
  clear enough to act on, Claude states it in one line and starts; otherwise it says what is
  unclear and waits. The `CLAUDE.md` template suggests a spin-off in a `Next, if you want:`
  line instead of offering it as a question.

## [3.1.1] — 2026-11-12

- **`claude-new` opens a request in T3 again.** `claude-t3-sync --open` started the request's
  thread without `--provider`/`--model`, assuming T3 falls back to a default; a project `t3` has
  just added has no default model, so T3 refused every new request ("Pass modelSelection: the
  project has no default model"). A project with no default model now gets `CWS_T3_PROVIDER` and
  `CWS_T3_MODEL` when both are set, else the provider instance and model of the thread you used
  last in T3 (on an instance still enabled); a project with its own default keeps it.
  `CWS_T3_MODEL`, dropped in 3.1.0, is back alongside `CWS_T3_PROVIDER`.

## [3.1.0] — 2026-11-11

- **No profiles.** The app that runs Claude picks the login: T3 Code's providers (one config dir
  each), or the IDE. Gone: `claude-new -p` / `-L` and its profile menu, `claude-resume -p`,
  `CWS_PROFILES`, `CWS_DEFAULT_PROFILE`, `CWS_SHARED_PROFILE`, `CWS_PROFILE_<name>_DESC` /
  `_BASE_URL`, the export of `CLAUDE_CONFIG_DIR` in the shell, `install.sh --profiles`, its
  gateway-token and sign-in steps, the `~/.claude` link and the links between `~/.claude-*` dirs
  (existing ones are left as they are), and `claude-t3-sync --profile` / `CWS_T3_MODEL` (T3 uses
  its default instance and model). `.session.json` no longer gets `profile`; older files keep it
  and it is ignored, as is the `profile` column of `claude-audit --sessions`, now gone.
- **Opening a request is one config line.** `CWS_OPEN_CMD` is the command `claude-new` runs once the
  folder exists, with `{dir}`, `{title}`, `{prompt}`, `{project}` and `{type}` filled in,
  shell-quoted; the default is T3 Code (`claude-t3-sync --open {dir} --prompt {prompt}`), and
  `code {dir}` or any other app is a config change, not code. Empty: `claude-new` prints the
  folder's path. `CWS_AFTER_NEW_CMD` runs first (the default places the request in T3's sidebar
  with `claude-area`); empty runs nothing. Replaces `CWS_OPEN` and `claude-new -c` / `--cli` /
  `--t3`; with `CWS_OPEN="t3"` and no `CWS_OPEN_CMD` line, the T3 default applies, and with no
  `CWS_AFTER_NEW_CMD` line `claude-area` runs when installed, as before.
- **`CWS_CLAUDE_HOMES`** lists the Claude config dirs whose transcripts `claude-audit`,
  `claude-search`, `claude-sessions`, `claude-delete` and the sidebar read, and where `install.sh`
  sets transcript retention and the hooks. Without it: `~/.claude-<name>` for each name in an old
  `CWS_PROFILES`, else `~/.claude`. A projects dir two of them share through a link is read once,
  and a session id already found in an earlier dir is not counted again.
- **No `claude-vscode`.** `install.sh` takes `claudeCode.claudeProcessWrapper` out of VS Code's
  settings when it still names the wrapper, and removes its link. The sidebar resumes a session on
  the login it ran on (`config_dir` in `claude-sessions --json`), and `claude-search` prints
  `CLAUDE_CONFIG_DIR=<dir> claude --resume <id>` when that isn't `~/.claude`.
- `CWS_GUARD_PROFILE` is now `CWS_GUARD_CONFIG_DIR`, a path (the old name still works); the
  judge journal records `judge_home` instead of `profile`.

## [3.0.0] — 2026-11-11

- **No plugin, no skills.** The `worksessions` Claude Code plugin (`.claude-plugin/`) and its
  `plan`, `pending` and `workday-recap` skills are gone; the repository is the commands only.
  Skills are installed separately (e.g. from a Skillshare source). `weekly-review` lives there
  and gathers the day files itself (`_audit/activity/`, in the schema `claude-audit --schema`
  prints); `claude-audit` keeps every option it drives.
- **No `claude-plan`.** The plan editor (`plan/editor.html`), its server and the sidebar's
  **Open plan** are removed, with `CWS_PLAN_PORT` and `CWS_CLAUDE_BIN`. Existing `plan.json` files
  are left in their folders as history. `install.sh` removes a `~/.local/bin/claude-plan` link
  into the checkout.
- **No `claude-pending`**, and no **What's pending?** in the sidebar: the `/pending` skill it ran is gone.
- `CWS_PLUGIN_SOURCE` is gone: `install.sh` no longer calls `claude plugin`, and no longer moves
  skills in the shared profile aside. **Run skill…** in VS Code lists only your profiles' skills.
- **Removing a leftover install** (2.35 to 2.38): `uninstall.sh` uninstalls the plugin and its
  marketplace from every profile; by hand, `claude plugin uninstall worksessions@claude-worksessions`
  per profile, or `skillshare plugin remove worksessions` if Skillshare installed it.

## [2.38.2] — 2026-11-11

- **`claude-search` showed no snippet for a word with a synonym.** A search for "firewall" found the
  session (both sides are normalised to `fw`) but looked for `fw` in the raw text, so the excerpt
  was empty. The snippet now looks for every word a synonym stands for. The test that recorded
  this as a known failure (`xfail`) now passes, and covers `kv` and `dbx` too.

## [2.38.1] — 2026-11-11

- **`claude-new -F TYPE` didn't place the request in T3.** zsh passed `--type TYPE` to `claude-area`
  as one argument, which it rejected, so neither the type nor the `-A` project was set. Both are now
  separate arguments. The test stub logs each argument on its own, so this can't pass unseen again.

## [2.38.0] — 2026-11-11

- **`weekly-review` is no longer part of the plugin.** The skill (the weekly tracker and the weekly
  report email) is installed separately, e.g. from a Skillshare source, as `/weekly-review`.
  `claude-audit` keeps every option it drives (`--propose`, `--apply`, `--reconcile`, `--report`),
  and the ledger, `_audit/` and `_config/review-rules.md` are unchanged. `install.sh` no longer
  touches a `skills/weekly-review` folder in the shared profile.

## [2.37.0] — 2026-11-11

- `CWS_PLUGIN_SOURCE` chooses where the `worksessions` plugin is installed from: `local` (this checkout,
  the default: an edited skill is live on the next session), `github` (the published repository,
  moved by `claude plugin update` or a plugin manager such as Skillshare) or `off` (a plugin manager
  installs it). `install.sh` replaces a marketplace registered from the other source.

## [2.36.0] — 2026-11-11

- **Hooks are opt-in.** The plugin no longer ships `hooks/hooks.json`. With `CWS_HOOKS="1"` in
  `config.env`, `install.sh` writes the prompt-quality hooks and `claude-guard` into every profile's
  `settings.json` as before 2.35; with it off (the default) it takes them out. No hook runs by default.
- **`claude-new` no longer asks for the goal and done-when.** The name is the goal; `-g` / `--done`
  still set them, `claude-goal` changes them, and `CWS_ASK_GOAL="1"` brings the two questions back.

## [2.35.0] — 2026-11-10

- The skills and hooks are a **Claude Code plugin**, `worksessions` (`.claude-plugin/`, `hooks/hooks.json`,
  `skills/`). `install.sh` adds this checkout as a local marketplace and installs the plugin in every
  profile, so an edit to a skill shows up on the next session; `/plugin install worksessions
  --marketplace jviegas6/claude-worksessions` installs it without the commands. A plugin manager
  such as Skillshare can manage it from the repository.
- The skills no longer carry rendered values: they read `~/.config/claude-worksessions/config.env`
  (org, role, time zone, Jira id, ticket example, work root) when they start. Changing one of those no
  longer needs `install.sh`.
- `install.sh` removes the hook entries that releases before 2.35 wrote into `settings.json`, so no
  hook runs twice, and moves a rendered `~/.claude-<shared>/skills/<name>` aside (`.bak-<stamp>`).
  `uninstall.sh` uninstalls the plugin and its marketplace from every profile.
- `pending`: `claude-wait` is disabled; the skill no longer prints its commands (carried over from
  the 2026-11-04 local change).
- VS Code **Run skill…** lists the plugin's skills as `/worksessions:<name>`.

## [2.34.1] — 2026-11-07

- "This is networking" changed the tracker's task type instead of the T3 request type. The
  instructions now tell the two apart, and `claude-type` refuses a value that isn't a task type
  already used or configured, pointing a request type to `claude-area --type`.

## [2.34.0] — 2026-11-07

- Requests are placed by **project and type** instead of an area. `CWS_PROJECTS` get one heading
  each, `sessions/PROJECT`, with `[type]` starting their thread titles; anything else is `ad-hoc`,
  with a heading per type. `CWS_AREAS` is replaced by `CWS_PROJECTS` and `CWS_TYPES`, and
  `claude-new -A`, now the project, gains `-F` for the type.
- Every heading stays in T3's sidebar with a single session: T3 shows a group's name only with two
  projects, so each heading has an empty anchor project, which T3 hides. `claude-area --anchors`
  adds them all.
- `claude-area --backfill` groups older requests from a reviewed list, and `--undo` takes it back.
- When an investigation finds work to do, Claude offers to spin it off as a new request.

## [2.33.0] — 2026-11-06

- **`claude-area`** groups requests in T3 Code's sidebar by area. T3 groups projects that share
  a git remote, so each area is a git directory outside the synced root, and a request's `.git`
  is a one-line file pointing at it. Folders stay at `YYYY/MM/DD/...`: moving one breaks a thread
  running in it. `claude-area AREA` changes the group on a live thread, which keeps its context;
  T3 shows it within 15 minutes. Off unless `CWS_AREAS` is set.
- `claude-new` picks the area before T3 sees the folder: the ticket's latest area, else a small
  model call on the name and goal, else `other` (ungrouped). `-A AREA` sets it directly, and the
  kickoff message names it.
- The work root's `CLAUDE.md` gets the thread states: working, pending (snoozed to a date) and
  done (settled). Agents never settle or snooze a thread unless the user says so.

## [2.32.1] — 2026-11-04

- The work root's `CLAUDE.md` no longer tells sessions to run `claude-wait`: who the ball is
  with is tracked in Todoist. `claude-wait` stays installed; flags already in `.session.json`
  are history. Sessions still read a folder's `thread.md` first.

## [2.32.0] — 2026-11-04

- `claude-new --t3` starts the request's first T3 thread itself, so T3 registers the session
  straight away: a thread opened in the app and never sent is lost, and the folder was left
  with no thread. `t3` can't create a thread without a message, so it starts with a short
  kickoff from `.session.json` (ticket, type, goal, done-when); Claude reads `thread.md` if
  there is one, confirms the goal in one line and waits. It runs on the profile's T3 Claude
  instance, or T3's default if the profile has none. A folder whose project already has a
  thread (continuing a request) just opens, and `claude-search`'s fallback to a folder never
  starts one.

## [2.31.3] — 2026-11-03

- Plans: saving in the editor works again. Every save of an existing `plan.json` was refused as
  "changed on disk", because the file's time (in nanoseconds) came back rounded from the browser
  and never matched; the server now sends it as text.

## [2.31.2] — 2026-11-01

- Plans: the deadline is a date (`YYYY-MM-DD`), picked with a date field like each step's date,
  and shown in red when it's missing or isn't a date.

## [2.31.1] — 2026-11-01

- `install.sh` only suggests `--update` when a newer release exists: on a branch ahead of the
  newest tag, it used to suggest it, and `--update` then went back to that older release.

## [2.31.0] — 2026-11-01

- **Plans as a DAG** (`claude-plan`, the `/plan` skill, **Open plan** on a request in the VS Code
  sidebar): the request's `plan.json` — goal, success, deadline and steps with who, date, what
  has to happen, what can go wrong, check, rollback, evidence and dependencies — edited in the
  browser. Dragging a step only sets its order (after, before, in parallel); the layout comes
  from the dependencies, and a change that makes a cycle is refused. Every save keeps the file
  it replaces as `plan.vN.json` and is refused if the file changed on disk since it was loaded;
  with nothing unsaved, the editor picks up Claude's changes by itself. ✨ asks Claude Code for
  a suggestion, read-only (`claude -p` with only Read, Grep and Glob, no MCP servers, no session
  kept), and puts the reply on the clipboard to accept or reject. Any browser; the same from VS
  Code, T3 Code or a terminal. A local server started on demand (`127.0.0.1`, `CWS_PLAN_PORT`,
  token in `~/.cache/claude-worksessions/plan-server.json`) serves only the work root.

## [2.30.0] — 2026-11-01

- **Friday drafts** (`claude-audit --friday [DATE]`): two Markdown drafts for Monday to Friday,
  for you to send yourself:
  - **outside projects**: ad-hoc requests by mail or Teams, support, questions, operational
    issues. Each subject is classified by a guess with its reason until your answer is in the
    ledger (`--apply` with `{"outside": [...]}`), so the next week starts from it;
  - **architect gaps**: tracker phases (Ref Arch, Func Spec, HLD, LLD) with no evidence on an
    active project in the last `CWS_ARCH_LOOKBACK_WEEKS` (4) weeks, ADRs not yet accepted in
    `CWS_ADR_REGISTER`, requests waiting on you, and your open design tickets with no activity
    that week.
  `--csv` writes the classification evidence. A skill of your own can review the guesses with
  you and turn the drafts into final wording.

## [2.29.0] — 2026-11-01

- **Weekly report email**: `claude-audit --report [DATE]` exports the same evidence as the
  tracker in the format the manager asked for on 2026-10-28: the seven days before the
  report day (`CWS_REPORT_DAY`, Wednesday; so Wednesday to Tuesday), subject `Weekly Report - <CWS_USER_NAME>`,
  bullets under Projects, Issues, Support & requests and Leave, one per unit of work, each
  with the days it was worked and its status (Jira status, the claude-wait flag). It writes
  a Markdown draft under `_audit/weekly-email/` (never overwritten: reruns add `-v2`);
  `--csv` adds the evidence per bullet, `--copy` copies it formatted through
  `claude-md-email`. Recurring meetings and items under 10 minutes are left out. The
  weekly-review skill's step 7 turns the draft into the final wording.
- Tests and the sidebar's search hint use a neutral ticket prefix.

## [2.28.0] — 2026-11-01

- **`claude-new --t3 --prompt TEXT`** starts the thread itself, on the right profile: the
  request folder is created as usual, then a T3 thread with TEXT as its first message runs on
  the T3 Claude instance whose config dir is the session's profile, and opens in the app. So a
  one-click `/weekly-review` (personal profile, with Microsoft 365) is a T3 project script.
  Before, `--prompt` was terminal-only and the profile had to be picked in each thread.
- `claude-t3-sync --open DIR --prompt TEXT --profile NAME` does it; the model is the one last
  used on that instance, else `CWS_T3_MODEL`.

## [2.27.2] — 2026-11-01

- **weekly-review and workday-recap no longer repeat each other or the script.** The rules
  for gathering a day's evidence (time zones, the user's own messages, chat bursts, the
  leave / personal / notice classes, rate limits) live only in `workday-recap`; `weekly-review`
  gathers a missing day by following it. Neither skill re-documents `claude-audit`'s options,
  durations or utilisation arithmetic any more: they point to `claude-audit --help-all`, and
  the arithmetic stays described once, in the LLD. 41 lines fewer, same behaviour.

## [2.27.1] — 2026-10-31

- `claude-t3-sync --thread` (and so `claude-search` with `CWS_OPEN=t3`) opens the thread in the
  T3 desktop app, through its `t3code://threads/<environment>/<thread>` link, instead of the
  local web page, which needed the browser paired with T3 first.

## [2.27.0] — 2026-10-31

- **`claude-search` opens the T3 thread itself** (#51). Picking a session with `CWS_OPEN=t3`
  opens the T3 Code thread that ran it, in the browser, through the new `claude-t3-sync --thread
  ID`; the session's folder's project when T3 has no thread for it. Before, it opened the
  project, and T3's `t3 app` starts a new empty thread there. T3's desktop app can't be sent to
  a given thread, so the thread opens on the local T3 server's web page.
- `claude-new`'s offer to continue in a recent folder counts its age in calendar days: a folder
  from 23:00 yesterday, seen after midnight, is "1d ago", not "today".

## [2.26.0] — 2026-10-31

- **claude-audit: book a session on another day** (`book_on`). Work done on a bank holiday
  can count in the week before: a decisions file passed to `--apply` takes
  `"book_on": [{"key": "<session id>", "date": "YYYY-MM-DD"}]`, and that session's rows move to
  that date with their hours unchanged. The detail title keeps the real date
  (`[worked Mon 05 Oct, booked on Sun 04 Oct]`). A malformed date is rejected before the
  ledger is written.

## [2.25.0] — 2026-10-31

- **`claude-search` opens the session you pick in T3 Code** when `CWS_OPEN` is `t3` (or with
  `--t3`): the session's folder opens as its T3 project, where the thread is listed. `--cli`
  resumes in the terminal as before. T3 Code's own search covers titles and project names,
  not what was said, so this is how to find a T3 session by its content. Opening the thread
  itself needs the session-to-thread mapping (#51).

## [2.24.0] — 2026-10-30

- **T3 Code as a place to work** (`claude-new --t3`, `CWS_OPEN`). [T3 Code](https://github.com/pingdotgg/t3code)
  runs Claude through the Agent SDK with the profile's config dir, so hooks, the guard, the
  audit, skills and MCP servers work there unchanged. `claude-new --t3` creates the request
  folder as usual, adds it to T3 Code as `TICKET · YYYY-MM-DD · name` and opens it in the app;
  `--cli` starts Claude in the terminal, `-c` VS Code, and `CWS_OPEN` (`cli`, `code`, `t3`)
  picks the default. Continuing in a recent folder opens the same way.
- **`claude-t3-sync`**: titles every request folder's T3 project by its ticket and date, and
  removes projects with no threads whose folder has been idle 14 days (`CWS_T3_IDLE_DAYS`) and
  that wait on nobody. Shows the changes unless `--apply`; every change made goes to
  `_audit/t3/`, and `--undo` puts it back. Changes go through T3's own `t3` command.

## [2.23.0] — 2026-10-18

- **Who is the ball with?** (#49). A request folder can carry a `waiting` flag in
  `.session.json` — who the ball is with (`me` | `other`), who the other party is, what for,
  since when, where (teams, mail, jira) and a link to the thread. `claude-sessions --json`
  carries it; **Set waiting…** in the sidebar (right-click a request or session, or the palette)
  sets it, and a flagged request's tooltip shows it. (An Open topics view listing the flagged
  topics was tried on this branch and dropped with the hourly scan: more panel than signal.)
- **`claude-wait`** sets or clears the flag from a session folder (`claude-wait them "Ana"
  "confirm the IP" --where teams --link URL --note "where things stand"`; `claude-wait me`;
  `claude-wait none`). Every change and its note go to the folder's `thread.md`, the context a
  later session starts from; the rendered `CLAUDE.md` asks Claude to read it first and to run
  `claude-wait` with a note when a session leaves the ball with someone.
- **`/pending` skill**: what in Teams and mail still needs a reply from you and what you are
  waiting on, checked against the open topics. Read only: nothing created, drafted or sent.
  `claude-pending` (and the sidebar's **What's pending?**) runs it in the work root with the
  session listed in `_audit/no-audit.txt` first, so the run stays out of the review.
  (An hourly scan that created a request folder per message was tried on this branch and
  dropped: 18 folders in four days, eight never opened.)
- **`claude-new` continues instead of creating**: with a ticket that has a request folder from
  the last two weeks, it offers to start the session there; `--new` skips the offer.
- **`claude-delete --empty-folders`** moves request folders with no session and no files, older
  than seven days, to the bin; the sidebar hides such folders by default.
- **Sidebar menus thinned**: the right-click menus keep open, new session here, reveal, pin, set
  waiting and delete; the view title keeps new request, search, filter, grouping, run skill and
  refresh. Everything else stays in the command palette.
- The rendered `CLAUDE.md` is a third of its former length: the rules that change behaviour,
  without the explanations.
- `claude-sessions --json`: each request carries its `waiting` flag (or `null`).

## [2.21.0] — 2026-10-03

- **claude-guard no longer judges tool calls against the prompt's targets** (#44, fixes #43).
  That per-call check string-matched every read, search and command against what the prompt
  named. It overlapped the judge and could contradict it: an on-goal search was denied
  ("Error: … out of scope") because its words weren't the target's exact text, and the deny
  only made Claude reword the query until it matched. Scope is now decided once, by the judge,
  on the prompt. Per call, only facts are checked: **loops** (denied in enforce) and work in
  **another request's folder** (a read gets one notice, never blocked; a write is denied in
  enforce), unless the prompt named that folder or the request declares it (`--path`).
  Learning repos from edits and from names in prompts is gone with it.
- **VS Code: files under Active sessions** (#45). In the **Active** group a session opens onto
  its request's **Files** (count, size, the same tree), so what a running session is producing
  is one click away.

## [2.20.1] — 2026-09-30

- **claude-guard: follow-ups to Claude's last answer are no longer pivots** (#40). The judge
  now also sees the end of Claude's last answer (kept by the Stop hook), and the rules say a
  prompt following up on what that answer did, proposed or asked is a continuation. The strict
  rule for a goal with no done-when no longer applies to what the last answer brought up. Add
  the changed lines to your `_config/guard-rules.md` (they are in
  `config/guard-rules.example.md`).
- A pivot notice or block in a session whose goal was set a week or more ago suggests
  `claude-goal` to re-anchor it.
- A prompt whose judge call failed (e.g. a timeout) no longer counts as one that stayed on the
  goal, and `claude-goal` now also clears the recent prompts.

## [2.20.0] — 2026-09-30

- **The guard's mode shows in the Sessions panel** too: in its subtitle
  (`By day · Last activity · guard: warn`) and as *Guard mode: warn…* in its `…` menu, which
  opens the picker. Nothing shows when `claude-guard` isn't installed.

## [2.19.0] — 2026-09-30

- **claude-guard's judge is anchored on the goal** (#35). It used to see "the current scope":
  the previous verdict's paraphrase of the previous prompt, which drifted a little each time,
  until an unrelated request read as more of the same. It now sees the goal and done-when, the
  request folder's file names, and the last three prompts that were not pivots, as typed. The
  default rules add: judge against the goal; new documents, plans, systems or people that
  appear nowhere in it are a pivot, with no invented link; with no done-when, be strict.
  `_config/guard-rules.md` is yours: add the same three lines there (they are in
  `config/guard-rules.example.md`).
- **A pivot warning is repeated at the end of the answer** (#36), next to the reply you read,
  not only at Claude's first tool call where it scrolled away.
- **Working in another request is said once** (#37). Reads in another request's folder give
  one notice naming that request, instead of one "reading … outside this request" line per
  file. Writes there are flagged too (and denied in enforce), unless the prompt named it.
- **`claude-guard mode [off|shadow|warn|enforce]`** (#38) shows or sets the mode in
  `config.env` (through the link into the work root). VS Code shows it in the status bar —
  **Guard: warn** — and a click, or *Guard mode…* in the panel's `…` menu, changes it.
- **VS Code: Active sessions** (#26). An **Active** group under Pinned lists the sessions a
  Claude process has open right now, wherever they run; their rows read *active* with a pulse
  icon. `claude-sessions --json` has `active` per session.
- **VS Code: sizes** (#27). **Files 4 · 21 KB**, each file's size on hover, and the size of
  what is listed when the search narrows it. `claude-sessions --json` has `size` per request.
- **VS Code: retrospectives** (#25). *Run retrospective…* (last week, the last 7 or N days, the
  week of a day) runs `claude-retro` in a tab; *Open latest retrospective report* opens the
  newest one in the Markdown preview.

## [2.18.1] — 2026-09-28

- **Warn notices arrive with the answer.** The judge runs in the background and takes 5–12 s,
  so a short answer used to finish first, and its notice waited for your next prompt. The end
  of the answer now waits up to 15 s for that prompt's verdict (only when one is still pending).
  The Stop hook's timeout is 20 s; `install.sh` updates it on existing installs.
- **Fewer "no next steps" notices.** Next steps are expected only after a real investigation (3
  or more reads, or a read outside the request), and never when the prompt asked for brevity
  ("just the SQL", "one line").

## [2.18.0] — 2026-09-27

- **claude-guard `warn` mode**, between shadow and enforce. It never blocks and adds no delay,
  but shows you a one-line notice wherever enforce would act: a new objective, a read outside
  the request, a loop, an answer without next steps. The judge still runs in the background, so
  its verdict on a prompt appears at Claude's next step, at the end of the answer, or with your
  next prompt. `CWS_GUARD_MODE=warn`.
- **Drift:** extensions of a session's goal add up. After `CWS_GUARD_MAX_EXTENSIONS` (default 2),
  the next one counts as a new objective. `claude-goal` resets the count.
- **The judge's rules:** a different product, platform or system is a new objective, not an
  extension. Before, "Databricks API" → Snowflake → SQL Server passed as three extensions.
- **Fix:** `claude-hook-vague` was committed without its executable bit, so it failed with
  "Permission denied" once a checkout rewrote it. A test now checks every command in `bin/` is
  executable.

## [2.17.0] — 2026-09-27

- **claude-guard knows where the work is.** A request's scope is its folder, plus:
  - a git repo Claude **edits** in the session, from the first edit;
  - a git repo **named** in the goal or a prompt;
  - folders **declared** with the new `claude-new --path DIR` / `claude-goal --path DIR`.

  Reads there are no longer flagged. Found in shadow mode, where most flags on a real session
  were reads of the very repo being worked on.
- **claude-guard catches what it missed:**
  - `../` and `./` paths in commands, and relative Glob/Grep paths, are resolved and checked;
  - a path outside the request is flagged even when the judge hasn't answered, or the prompt
    named nothing.
- **Fewer false alarms:**
  - the text of commit messages, PR bodies and heredocs isn't treated as something reached;
  - more Python module names are ignored as code;
  - questions about the assistant's previous answer are continuations, not new objectives;
  - sub-agents' calls are labelled in the log.
- The judge's timeout defaults to 25 s (was 15; the p90 on real sessions was 13.5 s).
- `install.sh` updates the matcher of an existing guard hook, which now also sees writes.

## [2.16.1] — 2026-09-27

- **Sidebar: request folders with no session now show** (#23), with their files: a request
  just created, closed before the first prompt, or only written to from another session.
  `claude-sessions --json` lists them under `requests`; they follow the search, filters,
  sort, grouping and pins like any other request.
- **Sidebar: the search no longer hides files silently** (#24). A request's Files narrow
  only by the words that matched nothing but file names, so a request found by its name,
  ticket or sessions keeps all its files; when the list is narrowed the count says so
  (`Files 1 of 4`).

## [2.16.0] — 2026-09-26

- **`claude-guard`**: keeps a session on the request it was given. Three hooks, registered
  in every profile: on each prompt a separate judge (`claude -p` on a small model, which
  sees only the goal, the current scope and the new prompt) tells a continuation or
  extension from a **pivot** to a new objective and records the request's literal scope
  and targets; before each read, web, Bash or MCP call, a check for reaching **outside
  those targets** and for **loops**; at the end of an investigation, a check that the
  answer **proposes the next level** instead of doing it. `CWS_GUARD_MODE=shadow` logs every
  decision to `.quality.jsonl` without blocking (the judge runs in the background);
  `enforce` blocks. `force:` overrides, "go deeper" widens, errors fail open. The judge's
  criteria are `_config/guard-rules.md`; `claude-guard report` summarises what it saw.
  Every judge decision is journaled in `_audit/guard/judge.jsonl` with what it saw and
  said; `claude-guard review` lists them and records your right/wrong marks, and the report
  shows agreement and the wrong cases. `CWS_GUARD_PROFILE` picks the judge's profile.
  Documented in `docs/guard/`: a user guide, a high-level and a low-level design.
- **Session goal**: `claude-new` records `goal` and `done_when` (`-g`, `--done`, or asked);
  **`claude-goal`** shows or re-anchors them when the objective changes on purpose.
- `claude-hook-notfound` no longer reacts to the output of a Bash command that succeeded —
  only its stderr — so a commit message or source file that says "does not exist" is ignored.

## [2.15.0] — 2026-09-24

- **`claude-retro`**: a retrospective on your prompts. Finds friction in the transcripts
  (missing resources, corrections, interruptions, rejected tool calls, reversals, clarifying
  questions — including ones asked in plain text), ties each to the prompt before it, and
  has Claude judge whether the prompt caused it and write a better one. Reports go to
  `_audit/quality/`, with a week-by-week trend; verdicts are cached.
- **A "does not exist" hook** (`claude-hook-notfound`), registered by `install.sh` in every
  profile: when a table, schema, group or Azure resource turns out not to exist, Claude is
  told to confirm with you before searching for alternatives. Existing hooks are kept;
  `uninstall.sh` removes it.
- **A "vague request" hook** (`claude-hook-vague`): on a session's first two prompts, a
  request that asks for an action but names no concrete target makes Claude ask one or two
  short questions first — unless the context already answers them.

## [2.14.0] — 2026-09-23

- **VS Code: filter the sessions** by **day** (today, yesterday, last 7 days, this or last
  week, this month, or a date), **ticket** (one or more, or no ticket) and **artifacts**
  (with or without). A session counts on every day it was active. The funnel button opens
  a menu of the three; filters combine with the search box and each other, are
  remembered, and are listed in the panel's subtitle. The Deleted group hides while
  filtering.

## [2.13.0] — 2026-09-23

- **Deleted sessions can be seen and restored.** `claude-delete` now moves a session into
  its own bin — `~/.local/share/claude-worksessions/trash`, one folder per session with a
  manifest of where each piece came from — instead of the macOS Trash, which Finder can't
  *Put Back* from (it only restores what it trashed itself) and which macOS won't let
  other programs list. New `--list`, `--restore ID`, `--purge ID` and `--empty`.
- **VS Code: a Deleted group** at the bottom of the panel lists what is in the bin, with
  **Restore** and **Delete for good…** on each and **Empty the bin…** on the group. The
  search box covers it too.
- `claude-delete` and **Delete session…** no longer offer a session that is open in a
  running Claude process but idle. Before, only "written in the last two minutes" held
  it back. Running sessions are read from Claude Code's own `sessions/<pid>.json` records
  and from the command lines of the Claude program itself (`claude --resume ID`) — not
  from other commands that mention a session id, such as `claude-delete ID` checking it.

## [2.12.0] — 2026-09-23

- **Transcripts are kept.** Claude Code deletes transcripts after 30 days unless
  `cleanupPeriodDays` says otherwise, and they are the audit trail: the audit, weekly
  review, recap, search and sidebar all read them. `install.sh` now sets
  `"cleanupPeriodDays": 3650` in each profile's `settings.json` when it isn't set
  (backing the file up, keeping its permissions), and warns when a shorter value is set.

## [2.11.0] — 2026-09-23

- **`claude-delete`**: move a session with no value to the Trash — one with no
  artifacts, or one kept out of the review (`-n` / `no-audit.txt`). Never one the weekly
  review booked or one active in the last two minutes. It says what deleting means before
  asking (conversation gone, time leaving the audit, files it produced staying, request
  folder going if left empty), and takes the transcript's copies and Claude Code's
  per-session data with it. `--check`, `--json`, `--yes`.
- **VS Code: Delete session…** on the sessions that qualify, with that summary in a
  confirmation dialog; closes the session's tab.
- `claude-sessions --json` adds `audited`, `artifacts` and `deletable` (with why / why not)
  to each session.

## [2.10.0] — 2026-09-23

- **VS Code: pin sessions and requests.** Right-click → **Pin**, or the pin icon on hover.
  Pinned items get a **Pinned** group at the top of the panel, whatever the grouping and
  sort, and keep their place below with a pin mark. A pinned request brings its sessions
  and files. The search box and sort apply to the group too.
- Pins are kept in `<work root>/_config/pinned.json`, so they sync with the work root; a
  change made on another machine shows up without a reload.

## [2.9.0] — 2026-09-23

- **VS Code: sort the sessions.** A Sort button in the Work sessions panel: **last
  activity** (as before — resuming a session moves it up), **started** (newest first, so
  resuming moves nothing) or **name**. Remembered, and shown next to the grouping.
- **By day** always lists days newest first, with the work root last; before, a day moved
  up whenever one of its sessions was resumed.
- `claude-sessions --json` adds `started` for each session (its first transcript
  timestamp) and each request (`started_at` from `.session.json`, else its folder name).

## [2.8.0] — 2026-09-23

- **Copy for email.** New `claude-md-email FILE.md` renders Markdown with pandoc and
  `md-email.css` and puts it on the clipboard ready to paste into Outlook — black on
  white, whatever the editor's theme (a dark VS Code preview used to paste white text).
  Styles are inlined, since Outlook drops `<style>` blocks. `--open` and `--html` for a
  page instead. In VS Code: **Copy for email** on Markdown files, their preview, the
  Explorer and the sidebar's Files.
- `pandoc` is now installed with the base prerequisites, not only with the yazi extras.

## [2.7.0] — 2026-09-23

- **VS Code: a request's files in the sidebar.** Each request has a **Files** entry with
  its folder's contents as a tree (hidden files, `.git`, `node_modules`, `__pycache__` and
  virtualenvs left out). Click to open — Markdown in the preview — or right-click to
  reveal in Finder or copy the path. The search box matches file names too, and narrows
  the Files to the matches. Hovering a session lists the files it wrote.
- `claude-sessions --json` adds each request's `files` and each session's `written` files,
  from its Write / Edit / MultiEdit / NotebookEdit tool calls. Transcripts are read
  incrementally, with the position cached in `~/.cache/claude-worksessions/written.json`.

## [2.6.0] — 2026-09-22

- **VS Code: the terminal commands and your skills in the Command Palette** (*Work
  sessions: …*): recent sessions, search (plain and `--ai`), audit, set task type, go to
  request, resume by id, and **Run skill…**, which starts any skill in `~/.claude-*/skills`
  as a new request. Right-click a session or request for the ones that apply to it.
- **VS Code: a search box above the sessions.** Typing filters the tree; Enter searches
  inside the conversations with `claude-search`.
- `claude-new --prompt TEXT` starts Claude with a first prompt (`--prompt /weekly-review`).

## [2.5.0] — 2026-09-22

- `claude-new` asks whether the session counts in the weekly review and daily recap
  (`[Y/n]`, Enter for yes) unless `-n` or the new `-a` / `--audit` answers it. Until now
  only `-n` could leave a session out, so a session started without it — such as from
  the VS Code sidebar's **+**, which runs plain `claude-new` — always counted.

## [2.4.0] — 2026-09-22

- **Work sessions sidebar for VS Code.** `install.sh` builds and installs a small
  extension (no npm; `vscode/package_vsix.py` packages it) when `code` is on the PATH.
  It lists your requests and their Claude sessions, grouped by day, by ticket, or as a
  flat recent list, and opens each session as a terminal tab in the editor area, in its
  own folder with its own profile. New request (`claude-new`) and new session in a request
  are one click; tabs are named `TICKET · title` and survive a window reload.
  See [docs/commands.md](docs/commands.md#vs-code-sidebar).
- `claude-sessions --json`: each session with its auto-title, latest prompt and request
  folder (name, ticket, task type, profile). The sidebar reads this.
- `uninstall.sh` removes the sidebar and the `claudeCode.claudeProcessWrapper` setting
  with `claude-vscode`, and no longer fails to clean `~/.zshrc` (it used `$PY` without
  setting it).
- The extension's logic has `node --test` tests, run by pytest when node is installed.

## [2.3.0] — 2026-09-22

- **VS Code.** The Claude extension now runs with the profile of the request folder it
  is opened on.
  - New `claude-vscode`, which `install.sh` sets as the extension's
    `claudeCode.claudeProcessWrapper`. It reads `profile` from the folder's
    `.session.json` (or the nearest one above) and sets `CLAUDE_CONFIG_DIR` to match;
    outside a request folder it changes nothing. The extension's own env setting is
    machine-wide, so it couldn't do this per folder.
  - `install.sh` writes that setting to VS Code's user settings (the remote machine
    settings on WSL), backing the file up first. If the file has comments or trailing
    commas it leaves it alone and prints the line to add.
  - `claude-new -c` / `--code` creates the folder and `.session.json` as usual, then
    opens the folder in a new VS Code window instead of starting Claude in the terminal.

## [2.2.0] — 2026-09-22

- New `claude-sessions` command, installed with the others: the most recent sessions
  across all profiles, one line each (`claude-sessions [N]`, `-a` for all). It replaces
  a stand-alone script of the same name in `~/.local/bin`, which `install.sh` backs up
  and links over. Unlike that script it:
  - lists each session once. Moving a folder leaves a copy of its transcripts under the
    old path's project dir, so moved sessions used to appear twice.
  - shows moved folders where they are now, through `_audit/moved-folders.json`, instead
    of the flat `YYYY-MM-DD_slug` path they ran in.
  - reads every profile in `CWS_PROFILES`, not just `~/.claude-personal`.

## [2.1.0] — 2026-09-22

- Runs on **Linux** and on **Windows through WSL**, as well as macOS.
  - `install.sh` detects the system. On Linux/WSL it installs packages with `apt`,
    `dnf`, `pacman` or `zypper` (or Homebrew, if present), one at a time, and says
    where to get `yazi` / `glow` when the distribution doesn't carry them. It warns
    when the login shell isn't zsh, and says to use zsh when run under bash.
  - On WSL the work root defaults to the Windows OneDrive folder, and the Outlook
    time-zone name is read from Windows.
  - `claude-audit --copy` uses `clip.exe` on WSL (as UTF-16, so accents survive), and
    `wl-copy`, `xclip` or `xsel` on Linux.
  - `ws -o` and the yazi *Open as HTML* opener use Explorer on WSL and `xdg-open` on Linux.
  - Scripts start with `#!/usr/bin/env zsh`, since zsh isn't always at `/bin/zsh`.
- CI runs the tests on Ubuntu and macOS, and does a real install on a clean Ubuntu.

## [2.0.1] — 2026-09-22

- `install.sh` printed stray `p=work` and `f=config/config.example.env` lines: two
  top-level loop variables were re-declared by a later `local`, which makes zsh print
  them. The loops now use their own names.

## [2.0.0] — 2026-09-22

- **Breaking:** `claude-new`'s `-w` / `--work`, `-p` / `--personal` and `-P` are gone.
  `-p NAME` / `--profile NAME` now takes any profile in `CWS_PROFILES`, so adding a
  profile needs no code change. Replace `claude-new -w ...` with `claude-new -p work ...`.
  An unknown or missing name is an error that lists the valid ones.
- **Breaking:** the per-profile aliases `claude-personal`, `claude-work`, … are gone.
  Use `claude-resume -p NAME [claude args]` — `claude-work --resume ID` becomes
  `claude-resume -p work --resume ID`. With no claude arguments it opens the resume
  picker. `claude-search` prints and runs resume commands this way, and now sets the
  config dir for every configured profile, not just `work` / `personal`.
- Profile names can no longer contain dashes. `CWS_PROFILE_my-work_DESC` / `_BASE_URL`
  are not valid variable names, so they were silently ignored — a gateway profile named
  `my-work` lost its URL and was set up as a subscription login. `install.sh --profiles`
  now asks for letters, digits and underscores, and `install.sh` stops if `CWS_PROFILES`
  holds a dashed name (rename it, e.g. `my_work`, and its `~/.claude-<name>` folder).
- `claude-new -L` / `--profiles` lists the configured profiles: default and shared
  markers, description, gateway URL, and a warning when `~/.claude-<name>` is missing.

## [1.9.2] — 2026-09-21

- Test suite (`tests/`, pytest) and a `tests` GitHub Actions workflow on every pull
  request. It fails if line coverage of `bin/` drops below 95%.
- Changes, releases included, now go through pull requests; `docs/releasing.md` updated.
- Merging a PR that bumps `VERSION` tags `vX.Y.Z` and publishes the release automatically
  (`release` workflow).

## [1.9.1] — 2026-09-21

- `claude-new`'s task-type menu showed only the first 8 types, so once 8 were in use the
  unused seeds from `CWS_TASK_TYPES` (e.g. `documentation`, `tickets`) never appeared.
  It now lists every type: used ones first, newest first, then the unused seeds.

## [1.9.0] — 2026-09-21

- Sessions that ran outside a request folder (in a repo, the work root or at home) can
  now be attributed to one: map session id → request folder in
  `_audit/session-folders.json`. `claude-audit` falls back to that map when the folder a
  session ran in has no `.session.json`, so ticket, profile and task type resolve for
  work done in a repo — without moving anything or touching the repo.

## [1.8.1] — 2026-09-21

- The "type the trigger, not the detours" wording that 1.8.0's notes promised: it only
  reached the changelog, not CLAUDE.md, the skills or the docs. Now in all four.

## [1.8.0] — 2026-09-21

- When nothing in the session name matches a known type, `claude-new` no longer falls
  back to your most recent type: it says so and asks you to pick from the list (or type
  your own, or `-` for none).

## [1.7.0] — 2026-09-21

The task type is now **per session**, not per request folder.

- `.session.json` keeps `task_type` as the folder's default and gains `session_types`,
  mapping a session id to its own type. A session's own type wins.
- `claude-type <type>` sets it for the running session (identified by its transcript);
  `claude-type --folder <type>` sets the folder default. With no argument it shows the
  current type and which of the two it came from.
- `claude-audit` resolves each session's type the same way, so resuming a folder for a
  different kind of work no longer mislabels it — or the folder's other sessions.
- Known limit: a resumed session keeps one id across days, so its type covers the whole
  session rather than a single day's part of it.

## [1.6.0] — 2026-09-20

- `claude-audit --with-type` includes the Task Type column in `--copy` as well, for a
  tracker that has gained the column; `--no-type` leaves it out of the table, the CSV
  and the clipboard. The default is unchanged: shown on screen and in the CSV, never
  pasted.

## [1.5.0] — 2026-09-20

Every session now records **what kind of work it is**.

- `.session.json` gains `task_type` (permissions, job errors, new features, security,
  …). `claude-new` guesses one from the session name, offers the types already in use,
  and takes anything you type; `-T type` skips the prompt.
- `claude-type` shows or changes it mid-session, from anywhere inside the session
  folder. CLAUDE.md tells Claude to change it — and say so — when the subject shifts.
- `claude-type --backfill` guesses types for older sessions; it only writes with
  `--apply`.
- `claude-audit`: `task_type` column in the sessions and detail CSVs, a `Task Type`
  column in the weekly table and CSV (never in `--copy`, which must match the
  tracker's columns), `task_types` in the breakdown, and a new `--by-type` view with
  hours per type.
- The daily recap reports where the time went by type; the weekly review uses type as
  supporting evidence and reports the week's split.

## [1.4.1] — 2026-09-20

- `docs/folder-layout.md`: when request folders move, **rename** the Claude history
  directory to the new path and leave the old name as the symlink — not the other way
  round. A symlinked project directory makes tools that write beside the transcripts
  fail: large MCP results are saved to `<project dir>/<session id>/tool-results/`, and
  that write is refused when the project dir is a link.

## [1.4.0] — 2026-09-20

- The standing context is now **copied into** the work root's `CLAUDE.md` instead of
  imported with `@_config/context.md`. Claude Code does not expand an `@import` in a
  parent `CLAUDE.md` for a session running in a sub-folder — and every session runs
  several folders down, so the context silently never loaded. Verified by running a
  throwaway session from a request folder and asking for facts only the context holds.
- Editing `_config/context.md` now needs `./install.sh` to regenerate `CLAUDE.md`.

## [1.3.2] — 2026-09-20

Fixes found while installing on a live machine.

- A render that fails (missing template, unset `{{KEY}}`) no longer replaces the
  target with an empty file — it warns and leaves the existing file alone.
- `install.sh` refuses to run if its own folder isn't a claude-worksessions
  checkout, and stops if the shell library can't be loaded, instead of carrying on
  with whatever `CLAUDE_WORK_ROOT` happened to be in the environment.

## [1.3.1] — 2026-09-20

- `--profiles` now backs up `config.env` before the answers overwrite it, so a
  reconfigure can be undone like everything else install.sh replaces.
- Rolling back to an older release says so instead of printing that release's
  changelog as if it were news.

## [1.3.0] — 2026-09-20

Updating in place.

- `install.sh --update` fetches, moves the checkout to the newest release and
  re-installs, so the skills and `CLAUDE.md` are re-rendered rather than drifting.
  `--update vX.Y.Z` pins or rolls back; `--edge` follows main.
- It stops rather than discarding anything if the checkout has local changes, and
  prints the changelog entries between the old and new version.
- A normal run notes when a newer release exists, fetching at most once a day.

## [1.2.0] — 2026-09-20

Setup asks instead of expecting a hand-edited config.

- First run is a wizard: work root, org, role, time zone (guessed from the Mac),
  Outlook's name for it, example ticket key, Atlassian cloud id, Markdown extras.
- Profiles are prompted for: any number, each a Claude subscription (sign-in offered)
  or an inference gateway (base URL + token, no login needed). It also asks which is
  the default and which owns the shared history.
- `install.sh --profiles` re-runs the profile questions; stale profile settings are
  dropped from the config, and a dropped profile's `~/.claude-<name>` is left in place.
- No more "edit the file and run it again" step.

## [1.1.0] — 2026-09-20

The installer no longer assumes anything is set up first.

- Bootstraps a clean Mac: lists what's missing (Xcode Command Line Tools, Homebrew,
  Claude Code, brew packages), asks once, installs it, and adds Homebrew to
  `~/.zprofile`. `--no-bootstrap` reports without installing.
- Offers to open each profile so you can sign in, and remembers it did. A profile on
  an API gateway is skipped — its token is enough.
- No longer needs `/usr/bin/python3`: the system Python is preferred, otherwise any
  `python3`, otherwise Homebrew's — so Command Line Tools are not a hard requirement.
- Docs say what stays outside the package: claude.ai connectors (they follow your
  login) and any local MCP servers.

## [1.0.0] — 2026-09-18

First packaged release of a setup that grew by hand.

- `claude-new`: request folders as `YYYY/MM/DD/HH-mm-ss_slug`, mandatory ticket,
  profile menu built from the config, `--no-audit`, `-l`.
- `claude-<profile>` aliases for any number of profiles; non-shared profiles share
  history, projects, skills, plugins and MCP with the shared one.
- `claude-audit` and `claude-search` read the config (work root, profiles, org) and
  resolve moved folders through `_audit/moved-folders.json`.
- `weekly-review` and `workday-recap` skills, rendered from templates; personal house
  rules moved out to `_config/review-rules.md`.
- Work-root `CLAUDE.md` generated from a template, importing `_config/context.md`.
- `ws` and `y` navigation; yazi with glow preview and Markdown → HTML for email.
- `install.sh` (idempotent, `--dry-run`, backups) and `uninstall.sh`.
