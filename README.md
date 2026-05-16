# gcal-mcp

A local MCP server that gives Claude access to your personal Google Calendar. Works alongside the Microsoft 365 MCP (if your org has it enabled) so Claude can cross-check personal and work events for conflicts.

## How it works

- This server handles your **personal Google Calendar** via OAuth2
- Your org's **M365 MCP** handles Outlook
- Claude orchestrates both and does the conflict reasoning

## Prerequisites

- **Python 3.10+** — the MCP SDK requires it. macOS still ships 3.9 by default, so if `python3 --version` is <3.10, run `brew install python@3.11` first.
- A personal Google account (the one whose calendar you want to expose)
- Either Claude Code or Claude Desktop installed

## Setup

### 1. Clone and install

```bash
git clone https://github.com/badamfox-bot/gcal-mcp ~/gcal-mcp
cd ~/gcal-mcp
python3.11 -m venv venv
./venv/bin/pip install -r requirements.txt
```

A venv keeps these dependencies isolated from your system Python. The venv path is referenced later when registering with Claude — don't skip it.

### 2. Google Cloud credentials (one-time)

Google moved OAuth setup under "Google Auth Platform" recently — the older instructions you'll find online are out of date.

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a project (e.g. `gcal-mcp-personal`).
2. **APIs & Services → Library** → search "Google Calendar API" → **Enable**.
3. **APIs & Services → Google Auth Platform → Get started**:
   - App name: anything (e.g. `gcal-mcp`)
   - User support email + developer email: your personal Gmail
   - Audience: **External**
   - Keep it in **Testing** mode. Don't switch to Production — Calendar is a sensitive scope, and Production triggers Google's verification process (privacy policy, security review, etc.) and refresh tokens that expire weekly.
4. **Audience** (left sidebar) → **Test users** → **Add users** → add the Gmail address you'll auth with.
   - Skipping this gives you `Access blocked: app has not completed the verification process` at sign-in.
5. **Clients** (left sidebar) → **Create client**:
   - Application type: **Desktop app**
   - Click **Download JSON** after it's created.
6. Save the downloaded JSON to `~/.gcal_mcp_credentials.json` and lock it down:
   ```bash
   mv ~/Downloads/client_secret_*.json ~/.gcal_mcp_credentials.json
   chmod 600 ~/.gcal_mcp_credentials.json
   ```

### 3. First-run auth (browser flow)

Trigger the OAuth consent flow once so a refresh token gets cached:

```bash
./venv/bin/python -c "from server import _get_service; _get_service().calendarList().list().execute(); print('OK')"
```

A browser window opens. You'll see "Google hasn't verified this app" — click **Advanced → Go to \<app name\> (unsafe)** (it's safe; it's just unverified) → **Allow**. The token is written to `~/.gcal_mcp_token.json` and reused automatically after that.

```bash
chmod 600 ~/.gcal_mcp_token.json
```

### 4. Register with Claude

#### Option A — Claude Code

```bash
claude mcp add-json --scope user google-calendar '{
  "command": "/Users/YOU/gcal-mcp/venv/bin/python",
  "args": ["/Users/YOU/gcal-mcp/server.py"]
}'
```

Replace `/Users/YOU/` with your absolute path. Verify with `claude mcp list` — you should see `google-calendar: ... ✓ Connected`. Start a fresh Claude Code session to pick it up.

#### Option B — Claude Desktop

Edit (or create) your Claude Desktop config file:

- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "google-calendar": {
      "command": "/Users/YOU/gcal-mcp/venv/bin/python",
      "args": ["/Users/YOU/gcal-mcp/server.py"]
    }
  }
}
```

Point `command` at the **venv's Python** (absolute path), not bare `python` — that's the only interpreter that has the MCP and Google API dependencies installed.

Restart Claude Desktop after editing.

## Tools available

| Tool | Description |
|------|-------------|
| `list_google_calendars` | List all calendars on your Google account |
| `get_google_events(start_time, end_time, calendar_id="primary")` | Read events in a time window (ISO 8601 with timezone) |
| `create_google_event(title, start_time, end_time, calendar_id, description, location)` | Create an event |
| `delete_google_event(event_id, calendar_id="primary")` | Delete an event by ID |

## Try it

In a fresh Claude session:

> Check if I have any personal Google Calendar events that conflict with my Outlook work calendar this week.

Claude pulls from both MCPs and flags overlaps.

## Troubleshooting

**`ERROR: Could not find a version that satisfies the requirement mcp>=1.0`**
Your `pip3` is bound to Python <3.10. Use `python3.11 -m venv venv` (or any 3.10+) as shown in step 1.

**`Access blocked: <app> has not completed the Google verification process`**
The Gmail address you're authing with isn't on the test-user list. Add it under Google Auth Platform → Audience → Test users, then retry.

**Claude Desktop shows the tool but every call fails**
Almost always means `command` in the JSON points to a Python without the deps. Use the absolute path to `./venv/bin/python`.

**Token expired / refresh failing**
Delete `~/.gcal_mcp_token.json` and re-run the first-run auth step.

## Security notes

- `~/.gcal_mcp_credentials.json` and `~/.gcal_mcp_token.json` give full read/write access to your Google Calendar. Keep them at `chmod 600` and never commit them anywhere.
- The repo's `.gitignore` excludes `*.json`, so credentials can't be accidentally committed even if you keep them inside the repo dir.
- The server runs locally only — no calendar data leaves your machine except via Claude's tool calls.
