# Qwen3.5-4b-32k-tool

中文说明请参见 [README.zh-CN.md](README.zh-CN.md)。

A local, zero-paid-API toolset for Ollama and Open WebUI using `qwen3.5:4b-32k`.
The MVP contains two 4B-friendly tools:

1. **CSV summary** - profiles a CSV, including row count, columns, missing values,
   and numeric ranges without loading the whole file into the model context.
2. **Local document search** - finds matching lines in text documents below an
   allowed local directory.

Both tools use small, flat schemas and strict validation. They are deliberately
offline and require no API keys.

## Recommended MVP

| Priority | Function | Why it fits a 4B model |
| --- | --- | --- |
| 1 | CSV summary | Small request schema, deterministic output, useful for data analysis |
| 2 | Local document search | Small request schema, avoids dumping a large knowledge base into context |

The model should call a tool for data or file operations; it should only receive
the compact result JSON. The model should not receive raw datasets or credential
files.

## Project layout

```text
.
├── open_webui_tools/
│   ├── __init__.py
│   ├── csv_summary.py
│   └── local_document_search.py
├── tests/
│   ├── test_csv_summary.py
│   └── test_local_document_search.py
├── examples/
│   └── sample.csv
├── docs/
│   └── roadmap.md
├── .gitignore
├── LICENSE
├── requirements.txt
└── README.md
```

## Prerequisites

- Ollama with a local model named `qwen3.5:4b-32k`
- Open WebUI with **Native** function calling enabled
- Python 3.10 or newer
- Git and a GitHub account

Confirm the model exists:

```bash
ollama list
```

Verification:

- `qwen3.5:4b-32k` appears in the list.
- Open WebUI can start a chat using that model.

## Install the tools in Open WebUI

Open WebUI Python tools run inside the Open WebUI process. Mount or copy these
files where Open WebUI can read them.

For Docker, prefer a bind-mounted file under an allowed host directory. Example:

```yaml
services:
  open-webui:
    volumes:
      - /your/local/data:/data:ro
      - /your/local/documents:/documents:ro
```

Then, in Open WebUI:

1. Open **Workspace > Tools**.
2. Create a tool and paste the contents of
   `open_webui_tools/csv_summary.py`.
3. Save and enable the tool.
4. Under the tool's **Valves**, set `allowed_root` to `/data`.
5. Repeat for `open_webui_tools/local_document_search.py`, setting
   `allowed_root` to `/documents`.

This is the Native function-calling MVP. An MCP server is not required and adds
process and protocol complexity before these tools are reliable.

## Tool schemas

Keep schemas flat. Do not add nested objects or optional catch-all parameters.

### CSV summary

```json
{
  "file_path": "/data/sample.csv",
  "max_rows": 10000
}
```

- `file_path`: absolute path below the configured `allowed_root`
- `max_rows`: integer from 1 through 100000

The tool returns a JSON string with `row_count`, `columns`, `missing_values`,
`numeric_summary`, `error`, and a short `message`.

### Local document search

```json
{
  "directory": "/documents",
  "query": "quarterly revenue",
  "max_results": 20
}
```

- `directory`: absolute directory below `allowed_root`
- `query`: 1 to 200 characters
- `max_results`: integer from 1 through 100

The tool searches `.txt`, `.md`, `.rst`, `.csv`, `.json`, `.yaml`, and `.yml`
files. It returns matching file paths and line excerpts, never complete
personal files.

## Native function-calling setup

1. Open the model selector and choose `qwen3.5:4b-32k`.
2. Enable the two tools in the chat.
3. Use prompt wording that names the tool operation and the exact flat arguments:

   ```text
   Summarize the CSV at /data/sample.csv using at most 10000 rows.
   Report the columns and missing-value counts.
   ```

4. For search:

   ```text
   Search /documents for "quarterly revenue" and return at most 20 matches.
   ```

Test failure behavior with a missing file, a path outside the allowed root, an
invalid row limit, and a query containing extra objects or unknown fields.

## Run local tests

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
```

## GitHub workflow

Run these commands from the repository directory.

### 1. Verify Git and the remote

```bash
git --version
git --no-pager remote -v
```

Verification:
- Git prints a version.
- `origin` points to `https://github.com/ssb09610-dot/Qwen3.5-4b-32k-tool`.

### 2. Initialize or update the repository

For a new clone, after entering the directory:

```bash
git init
git switch -c main 2>/dev/null || git switch main
git --no-pager remote add origin https://github.com/ssb09610-dot/Qwen3.5-4b-32k-tool.git 2>/dev/null || true
```

Verification:

```bash
git rev-parse --is-inside-work-tree
git branch --show-current
git --no-pager remote -v
```

- The first command prints `true`.
- The current branch is `main`.
- `origin` has the correct GitHub URL.

### 3. Review before staging

```bash
git --no-pager status --short
git --no-pager diff --stat
```

Verification:
- No `.env`, private key, credential JSON, personal data, virtual-environment
  directory, or personal document appears in the status list.
- If a sensitive file was accidentally staged, stop and remove it before the
  next step:

```bash
git rm --cached --ignore-unmatch PATH_TO_SENSITIVE_FILE
```

### 4. Stage and verify

```bash
git add .gitignore README.md LICENSE requirements.txt open_webui_tools tests examples docs
git --no-pager diff --cached --stat
git --no-pager diff --cached --name-only
```

Verification:

```bash
git --no-pager diff --cached --check
```

The output must be empty. Revisit the staged name list and ensure no secrets or
personal files are present.

### 5. Commit

```bash
git -c user.name="YOUR_NAME" -c user.email="YOUR_EMAIL" commit \
  -m "Add local CSV and document tools" \
  -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

Verification:

```bash
git --no-pager show --stat --oneline --decorate HEAD
git --no-pager status --short --branch
```

### 6. Push

```bash
git push -u origin main
```

If GitHub reports that `main` already exists and has commits, inspect before
changing history:

```bash
git --no-pager fetch origin
git --no-pager log --oneline --decorate --graph --all -10
```

Do not use force-push unless you deliberately intend to replace remote history.
Coordinate with repository collaborators if needed.

### 7. Verify the remote

```bash
git --no-pager status --short --branch
git ls-remote --heads origin main
gh repo view ssb09610-dot/Qwen3.5-4b-32k-tool --web
```

The local branch should be up to date, `ls-remote` should print the `main`
commit, and the GitHub page should show the committed files.

## Safety and permission boundaries

- CSV and document paths are confined to a tool-level allowed root.
- File reads are read-only. The tools do not move, delete, or overwrite files.
- Search returns short excerpts and a result limit.
- Never place OAuth secrets or service-account JSON files in this repository.
- A Docker mount should be read-only unless a tool explicitly needs write
  access.

## Safe PC control tool

The optional [PC control tool](open_webui_tools/pc_control.py) exposes only
four actions:

```text
system_status
list_processes
open_url
open_directory
```

It does not accept arbitrary shell commands, shell operators, or executable
names. Read-only actions work without desktop integration. Desktop actions
require all of the following:

- Set the tool valve `desktop_enabled` to `true`.
- Set `allowed_directory_root` to the intended directory boundary.
- Run Open WebUI on a host with `xdg-open` and desktop session access.
- Use an `http` or `https` URL, or an existing directory below the allowed root.

Docker containers normally cannot open their host desktop directly. For that
case, connect the tool to a host desktop bridge or run the tool in a host-side
service. Do not expose an unrestricted shell endpoint or port.

Flat Native function-calling examples:

```json
{"action":"system_status","target":""}
```

```json
{"action":"open_url","target":"https://example.com"}
```

The 4B model should receive only these two parameters:
`action` and `target`. Unknown fields, arbitrary commands, `file://` URLs,
credential-bearing URLs, and directories outside `allowed_directory_root`
must be rejected.

## Roadmap

See [docs/roadmap.md](docs/roadmap.md) for the six-area expansion plan,
realistic 4B sequencing, and explicit permission requirements.
