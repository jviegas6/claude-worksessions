# claude-worksessions: shell side. Sourced from ~/.zshrc by install.sh.
#
#   claude-new            create a request folder and open it (CWS_OPEN_CMD)

# --- configuration ---------------------------------------------------------------
_cws_load_config() {
  local f="${CWS_CONFIG:-$HOME/.config/claude-worksessions/config.env}"
  [[ -r "$f" ]] || { print -u2 -- "claude-worksessions: no config at $f (run install.sh)"; return 1; }
  # KEY="value" lines only; anything else in the file is ignored
  setopt local_options no_extended_glob
  local line key val
  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ "$line" =~ '^[[:space:]]*([A-Za-z_][A-Za-z0-9_]*)=(.*)$' ]] || continue
    key="${match[1]}"; val="${match[2]}"
    if [[ "$val" == \"* ]]; then          # "quoted" -- up to the closing quote
      val="${val#\"}"; val="${val%%\"*}"
    elif [[ "$val" == \'* ]]; then
      val="${val#\'}"; val="${val%%\'*}"
    else                                   # bare -- drop " # comment" and trailing blanks
      val="${val%%[[:space:]]#*}"
      while [[ "$val" == *[[:space:]] ]]; do val="${val%?}"; done
    fi
    val="${val//\$\{HOME\}/$HOME}"; val="${val//\$HOME/$HOME}"
    typeset -g "$key=$val"
  done < "$f"
}
_cws_load_config

# Python for the small JSON helpers: the system one if it is there, else any python3
if [[ -z "${CWS_PYTHON:-}" || ! -x "${CWS_PYTHON:-}" ]]; then
  if [[ -x /usr/bin/python3 ]]; then export CWS_PYTHON=/usr/bin/python3
  else export CWS_PYTHON="$(command -v python3 2>/dev/null)"; fi
fi

export CWS_CONFIG="${CWS_CONFIG:-$HOME/.config/claude-worksessions/config.env}"
export CLAUDE_WORK_ROOT="${CWS_WORK_ROOT:-${CLAUDE_WORK_ROOT:-$HOME/work_sessions}}"
# The Claude config dirs whose transcripts are searched: CWS_CLAUDE_HOMES, else ~/.claude. The app
# that runs Claude (T3, Paseo, an IDE) picks which one a session uses; this list is only where to look.
: ${CWS_CLAUDE_HOMES:="$HOME/.claude"}
: ${CWS_TICKET_EXAMPLE:="PROJ-123"}

# claude-resume [--] [claude args...]: Claude Code, resuming by default. Everything goes to
# claude unchanged; with nothing it adds --resume, which opens the session picker. `--` ends
# claude-resume's options, for claude's own -p (print mode). CLAUDE_CONFIG_DIR is whatever
# this shell has (claude-search prints the right one with each session).

# --- claude-new --------------------------------------------------------------------
_claude_new_ticket() {
  # Normalise a ticket to PREFIX-123 or Other; non-zero if it is neither.
  local t="${1:u}"
  t="${t//[[:space:]]/}"
  case "$t" in
    OTHER|NONE|-) print -r -- "Other"; return 0 ;;
  esac
  [[ "$t" =~ '^[A-Z][A-Z0-9]+-[0-9]+$' ]] || return 1
  print -r -- "$t"
}

# Request folders on TICKET from the last DAYS days, newest first: "path<TAB>relative  name  (age)".
_cws_recent_folders() {
  WS_TICKET="$1" WS_DAYS="$2" WS_ROOT="$CLAUDE_WORK_ROOT" "$CWS_PYTHON" - <<'PYEOF'
import datetime, glob, json, os
root, ticket, days = os.environ["WS_ROOT"], os.environ["WS_TICKET"].upper(), int(os.environ["WS_DAYS"])
cutoff = (datetime.datetime.now() - datetime.timedelta(days=days)).strftime("%Y/%m/%d")
out = []
for meta in sorted(glob.glob(os.path.join(root, "[0-9]" * 4, "[0-9][0-9]", "[0-9][0-9]", "*", ".session.json")), reverse=True)[:400]:
    folder = os.path.dirname(meta)
    rel = os.path.relpath(folder, root).replace(os.sep, "/")
    if rel[:10] < cutoff:
        break
    try:
        d = json.load(open(meta))
    except (OSError, ValueError):
        continue
    if (d.get("ticket") or "").strip().upper() != ticket:
        continue
    try:
        when = datetime.datetime.strptime(rel[:19], "%Y/%m/%d/%H-%M-%S")
        age = (datetime.date.today() - when.date()).days   # calendar days, not 24-hour blocks
        age = "today" if age == 0 else "{}d ago".format(age)
    except ValueError:
        age = "?"
    out.append("{}\t{}  {}  ({})".format(folder, rel, d.get("name") or "", age))
    if len(out) == 5:
        break
print("\n".join(out))
PYEOF
}

# How a request is opened: CWS_OPEN_CMD in config.env, else the CWS_APP preset (CWS_OPEN in a
# config from before 3.1 names it too). Empty = print the folder's path.
# Placeholders {dir} {title} {prompt} {project} are replaced by shell-quoted values, so each one
# stays one argument however many spaces or quotes it holds. claude-audit's APP_PRESETS has the
# same presets, for the commands that aren't shell.
_cws_open_cmd() {
  if (( ${+CWS_OPEN_CMD} )); then print -r -- "$CWS_OPEN_CMD"; return; fi
  case "${${CWS_APP:-${CWS_OPEN:-}}:l}" in
    t3)    print -r -- 'claude-t3-sync --open {dir} --prompt {prompt}' ;;
    paseo) print -r -- 'claude-paseo --open {dir} --prompt {prompt}' ;;
  esac
}
# _cws_run_template TEMPLATE DIR TITLE PROMPT PROJECT: fill it in and run it
_cws_run_template() {
  local cmd="$1"
  cmd="${cmd//\{dir\}/${(q)2}}"
  cmd="${cmd//\{title\}/${(q)3}}"
  cmd="${cmd//\{prompt\}/${(q)4}}"
  cmd="${cmd//\{project\}/${(q)5}}"
  eval "$cmd"
}

# Open an existing request folder again, through CWS_OPEN_CMD.
_claude_new_continue() {
  local dir="$1" prompt="$2" title open
  title="$(WS_DIR="$dir" "$CWS_PYTHON" -c 'import json,os
try: print(json.load(open(os.path.join(os.environ["WS_DIR"], ".session.json"))).get("name") or "")
except Exception: print("")')"
  print -r -- "→ continuing in ${dir#$CLAUDE_WORK_ROOT/}"
  cd "$dir" || return 1
  open="$(_cws_open_cmd)"
  if [[ -z "$open" ]]; then print -r -- "$dir"; return 0; fi
  _cws_run_template "$open" "$dir" "${title:-${dir:t}}" "$prompt" ""
}

claude-new() {
  emulate -L zsh
  setopt local_options no_nomatch

  local name="" ticket="" canon="" dir slug started audit=1 ttype="" prompt="" fresh=0
  local goal="" done_when="" project="" front="" open
  local -a paths=()

  while [[ "$1" == -* ]]; do
    case "$1" in
      -n|--no-audit) audit=0;          shift ;;
      -a|--audit)    audit=1;          shift ;;
      --prompt)
        if [[ -z "$2" ]]; then print -u2 -- "claude-new: --prompt needs the text to start Claude with"; return 1; fi
        prompt="$2"; shift 2 ;;
      --new) fresh=1; shift ;;
      -T|--type)     ttype="$2";       shift 2 ;;
      -A|--project)  project="$2";     shift 2 ;;
      -F|--front)    front="$2";       shift 2 ;;
      -g|--goal)     goal="$2";       shift 2 ;;
      --done)        done_when="$2";   shift 2 ;;
      --path)
        if [[ -z "$2" || ! -d "${~2}" ]]; then print -u2 -- "claude-new: --path needs an existing folder"; return 1; fi
        paths+=("${${~2}:A}"); shift 2 ;;
      -t|--ticket)
        if [[ -z "$2" ]]; then
          print -u2 -- "claude-new: -t needs a ticket (e.g. $CWS_TICKET_EXAMPLE, or Other)"
          return 1
        fi
        ticket="$2"; shift 2 ;;
      -l|--list)
        print -r -- "Recent sessions in $CLAUDE_WORK_ROOT:"
        local d
        for d in "$CLAUDE_WORK_ROOT"/[0-9][0-9][0-9][0-9]/[0-9][0-9]/[0-9][0-9]/*(/On[1,15]N); do
          local meta="$d/.session.json" info="?"
          [[ -f $meta ]] && info=$("$CWS_PYTHON" -c 'import json,sys
d = json.load(open(sys.argv[1]))
print("{:<14} {:<16} {:<9}".format(d.get("ticket") or "-",
                                  (d.get("task_type") or "-")[:16],
                                  "no-audit" if d.get("audit") is False else ""))' "$meta" 2>/dev/null)
          printf '  %s %s\n' "$info" "${d#$CLAUDE_WORK_ROOT/}"
        done
        return 0 ;;
      -h|--help)
        print -r -- 'claude-new [-n] [-t TICKET] [-A PROJECT] [-F TYPE] [-T TASK TYPE] [-g GOAL] [--done TEXT] [--path DIR]... [--prompt TEXT] [name]'
        print -r -- '    create a YYYY/MM/DD/HH-mm-ss_slug folder, then open it with CWS_OPEN_CMD'
        print -r -- "    (now: ${$(_cws_open_cmd):-nothing, the folder path is printed})"
        print -r -- '    --prompt TEXT is the first prompt, e.g. --prompt /weekly-review: {prompt} in CWS_OPEN_CMD'
        print -r -- "    TICKET is optional: PREFIX-123 (e.g. $CWS_TICKET_EXAMPLE); asked on a terminal, Enter for none (Other)"
        print -r -- '    -A / --project NAME and -F / --front TYPE: its project and type, the T3 heading'
        print -r -- '    project/type (claude-project and claude-type list them). Both are asked on a terminal'
        print -r -- '    (Enter: the ticket last ones; + adds a new one); without one, the project is picked'
        print -r -- '    -T / --type records a task type for the weekly review; never asked'
        print -r -- '    -g / --goal is what the session should deliver (default: the name), --done how you will know'
        print -r -- '    --path DIR (repeatable): a folder or repo outside the request that is part of the work'
        print -r -- '    -n / --no-audit keeps the session out of claude-audit and the weekly review'
        print -r -- '    (claude-search still finds it); -a / --audit is the default'
        print -r -- '    --new always makes a new folder: no offer to continue in a recent one on the same ticket'
        print -r -- 'claude-new -l    list recent sessions'
        return 0 ;;
      *) print -u2 -- "claude-new: unknown option $1"; return 1 ;;
    esac
  done

  # A ticket-shaped first word is the ticket: `claude-new PROJ-123 azure cost`.
  if [[ -z "$ticket" && "${1:u}" =~ '^[A-Z][A-Z0-9]+-[0-9]+$' ]]; then
    ticket="$1"; shift
  fi

  name="$*"
  if [[ -z "$name" ]]; then
    read "name?Session name: " || return 1
  fi
  if [[ -z "${name//[[:space:]]/}" ]]; then
    print -u2 -- "claude-new: a session name is required"
    return 1
  fi

  # The ticket is optional: none (or Enter at the prompt) is Other.
  if [[ -z "$ticket" && -t 0 ]]; then
    read "ticket?Jira ticket (e.g. $CWS_TICKET_EXAMPLE; Enter for none): " || return 1
  fi
  [[ -z "${ticket//[[:space:]]/}" ]] && ticket="Other"
  if ! canon=$(_claude_new_ticket "$ticket"); then
    print -u2 -- "claude-new: '$ticket' is not a ticket -- expected PREFIX-123 (e.g. $CWS_TICKET_EXAMPLE) or Other"
    return 1
  fi
  ticket="$canon"

  # A ticket that already has a request folder from the last two weeks: continue there
  # instead of starting a fourth folder for the same work. --new skips the offer.
  if (( ! fresh )) && [[ -t 0 && "$ticket" != "Other" ]]; then
    local -a recent=("${(@f)$(_cws_recent_folders "$ticket" 14)}")
    recent=("${(@)recent:#}")
    if (( ${#recent} )); then
      print -r -- ""
      print -r -- "$ticket has recent request folders:"
      local i=1 line
      for line in $recent; do
        printf '  %d) %s
' $i "${line#*$'	'}"
        (( i++ ))
      done
      printf '  %d) a new folder
' $i
      local go=""
      read "go?Continue in [1]: " || return 1
      go="${go:-1}"
      if [[ "$go" == <-> ]] && (( go >= 1 && go <= ${#recent} )); then
        dir="${${recent[$go]}%%$'	'*}"
        _claude_new_continue "$dir" "$prompt"
        return
      elif [[ "$go" != "$i" ]]; then
        print -u2 -- "claude-new: invalid choice '$go'"; return 1
      fi
    fi
  fi

  # Nothing else is asked: the name is the goal unless -g says otherwise, and the session
  # counts in the audit unless -n.
  [[ -z "${goal//[[:space:]]/}" ]] && goal="$name"

  # slugify: lowercase, non-alphanumerics to dashes, collapse, trim, cap at 60 chars
  slug="${name:l}"
  slug="${slug//[^a-z0-9]/-}"
  while [[ "$slug" == *--* ]]; do slug="${slug//--/-}"; done
  slug="${slug#-}"; slug="${slug%-}"
  slug="${slug[1,60]}"; slug="${slug%-}"
  [[ -z "$slug" ]] && slug="session"

  # YYYY/MM/DD/HH-mm-ss_slug (no colons: OneDrive rejects them)
  dir="$CLAUDE_WORK_ROOT/$(date +%Y/%m/%d/%H-%M-%S)_$slug"
  if [[ -e "$dir" ]]; then
    local n=2
    while [[ -e "${dir}-${n}" ]]; do (( n++ )); done
    dir="${dir}-${n}"
  fi

  if ! mkdir -p "$dir"; then
    print -u2 -- "claude-new: could not create $dir"
    return 1
  fi

  started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  WS_NAME="$name" WS_TICKET="$ticket" WS_SLUG="$slug" WS_TYPE="$ttype" \
  WS_STARTED="$started" WS_DIR="$dir" WS_AUDIT="$audit" WS_GOAL="$goal" WS_DONE="$done_when" \
  WS_PATHS="${(pj:\n:)paths}" \
    "$CWS_PYTHON" -c '
import json, os, socket
p = os.path.join(os.environ["WS_DIR"], ".session.json")
json.dump({
    "name":       os.environ["WS_NAME"],
    "slug":       os.environ["WS_SLUG"],
    "ticket":     os.environ["WS_TICKET"],
    "task_type":  os.environ.get("WS_TYPE", ""),
    "goal":       os.environ["WS_GOAL"],
    "done_when":  os.environ["WS_DONE"],
    "paths":      [p for p in os.environ["WS_PATHS"].split("\n") if p],
    "audit":      os.environ["WS_AUDIT"] == "1",
    "started_at": os.environ["WS_STARTED"],
    "ended_at":   None,
    "host":       socket.gethostname(),
    "path":       os.environ["WS_DIR"],
}, open(p, "w"), indent=2)
'

  print -r -- "→ $ticket  ${ttype:+[$ttype]  }${dir#$CLAUDE_WORK_ROOT/}${${audit:#1}:+  (no-audit)}"
  cd "$dir" || return 1

  # Its project and type: -A / -F, else asked here; then claude-project sets them (a missing
  # project is picked) and tells the app (CWS_PLACE_CMD). Never fatal: without claude-project or a project list, the request has none.
  if command -v claude-project >/dev/null 2>&1; then
    # On a terminal, the project and the type are asked (unless -A / -F gave them)
    if [[ -t 0 ]]; then
      [[ -z "$project" ]] && { claude-project ask --dir "$dir" || true; }
      if [[ -z "$front" ]] && command -v claude-type >/dev/null 2>&1; then
        claude-type ask --dir "$dir" || true
      fi
    fi
    local -a hint=()
    [[ -n "$project" ]] && hint+=(--project "$project")
    [[ -n "$front" ]] && hint+=(--type "$front")
    claude-project pick --dir "$dir" "${hint[@]}" || true
    project="$(WS_DIR="$dir" "$CWS_PYTHON" -c 'import json,os
try: print(json.load(open(os.path.join(os.environ["WS_DIR"], ".session.json"))).get("project") or "")
except Exception: print("")')"
  fi
  # Then what opens it. Nothing waits for the app, so ended_at stays empty.
  open="$(_cws_open_cmd)"
  if [[ -z "$open" ]]; then print -r -- "$dir"; return 0; fi
  _cws_run_template "$open" "$dir" "$name" "$prompt" "$project"
}
