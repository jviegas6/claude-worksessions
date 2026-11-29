# claude-worksessions

A work setup for AI coding agents on macOS, Linux and Windows (WSL): every request in its own
folder with its ticket and project, opened in the app you use (T3 Code, Paseo, or any other that
a config line can start), search across past sessions, and a time audit and weekly review built
from the transcripts. Nothing in the core knows an app or a model provider: both are config lines.

| piece | what it does |
|---|---|
| `claude-new` | creates `YYYY/MM/DD/HH-mm-ss_slug/` with `.session.json` (ticket, project, type), picks the project and type, and opens it in the app |
| `claude-project`, `claude-type` | the project and type lists (`_config/projects.json`) and their checks: add, rename, retire, merge; and a request's project and type, its heading `project/type` |
| `claude-search` | find past sessions by ticket or topic, and open one in the app or resume it in the terminal |
| `claude-audit` | what you worked on per day, week and month, from the transcripts plus meetings, mail and chats; the weekly report |
| `claude-retro` | where work stalled and whether the prompt caused it, with a better version and a trend |
| `claude-sessions` | the most recent sessions; also the library `claude-retro` reads |
| `claude-md-email` | a Markdown file onto the clipboard, formatted for email |
| `claude-t3-sync`, `claude-area` | the T3 Code adapter: open a request, put it under its `project/type` heading, tidy empty projects |
| `claude-paseo` | the Paseo adapter: a project is a Paseo project, a request its workspace, a session an agent |

