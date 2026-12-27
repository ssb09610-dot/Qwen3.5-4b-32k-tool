# Tool roadmap

## MVP tools

### 1. CSV summary

No external integration. An Open WebUI user needs read-only access to a mounted
directory containing CSV files.

### 2. Local document search

No external integration. An Open WebUI user needs read-only access to a mounted
document directory.

### 3. Safe PC control

Only exposes system status, process listing, approved URL opening, and approved
directory opening. It deliberately does not execute arbitrary shell commands.
Host desktop access requires explicit enablement and is not available through
most Docker containers without a desktop bridge.

## Six-area expansion

| Area | First function | Cost | Permissions or integration |
| --- | --- | --- | --- |
| Data analysis | CSV summary | $0 | Read-only data mount |
| Automation | File organizer preview | $0 | File-system write permission; start with dry-run only |
| Knowledge management | Local document search | $0 | Read-only document mount |
| Creative tools | Mermaid diagram generator | $0 | No integration; output file or chat rendering |
| Productivity | Local task tracker | $0 | SQLite write permission |
| Learning | Quiz generator from text | $0 | Read-only document or pasted text |

## Ideas with extra integrations

- Calendar management: requires Google/Microsoft OAuth or CalDAV credentials.
- Email organization: requires IMAP and SMTP credentials or provider OAuth.
- System monitoring: requires host metrics, API access, or agent permissions.
- Cloud file organization: requires provider OAuth and write access.
- Scheduled reminders: needs a scheduler and persistent service outside the chat.
- Interactive web projects: needs a development environment and write access.

## Four-B-model implementation rules

1. Give each tool 1-3 parameters.
2. Keep parameter names and types obvious.
3. Never pass nested objects or arrays in the first tool-call version.
4. Validate every argument again inside the Python tool.
5. Return compact JSON or a short summary, not raw records.
6. Return a stable `error` field instead of raising uncaught exceptions.
7. Add a dry-run mode before any tool that changes files or external systems.
8. Test missing fields, extra fields, wrong types, invalid paths, empty files,
   and values outside permitted ranges.
