# gcal-mcp

A local MCP server that gives Claude access to your personal Google Calendar. Works alongside the Microsoft 365 MCP (if your org has it enabled) so Claude can cross-check personal and work events for conflicts.

## How it works

- This server handles your **personal Google Calendar** via OAuth2
- Your org's **M365 MCP** handles Outlook
- Claude orchestrates both and does the conflict reasoning

## Setup

### 1. Google Cloud credentials (one-time)

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a project
2. Enable the **Google Calendar API**
3. Go to **APIs & Services → Credentials → Create → OAuth 2.0 Client ID → Desktop app**
4. Download the JSON file and save it as `~/.gcal_mcp_credentials.json`
5. In **OAuth consent screen**, add your personal Gmail as a test user

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. First run (browser auth)

```bash
python server.py
```

A browser window will open — log in with your personal Google account. The token is saved to `~/.gcal_mcp_token.json` and reused automatically after that.

### 4. Add to Claude Desktop

Edit your Claude Desktop config file:
- **Mac:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "google-calendar": {
      "command": "python",
      "args": ["/absolute/path/to/gcal-mcp/server.py"]
    }
  }
}
```

Restart Claude Desktop.

## Tools available

| Tool | Description |
|------|-------------|
| `list_google_calendars` | List all calendars on your Google account |
| `get_google_events` | Get events in a time range |
| `create_google_event` | Create a new event |
| `delete_google_event` | Delete an event by ID |

## Example prompt

> "Check if I have any personal Google Calendar events that conflict with my Outlook work calendar this week"

Claude will pull from both MCPs and flag any overlaps.
