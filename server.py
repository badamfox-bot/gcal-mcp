"""
Google Calendar MCP Server
Exposes read/write tools for a personal Google Calendar account.
Works alongside M365 MCP so Claude can cross-check work + personal events.

Setup:
  1. pip install -r requirements.txt
  2. Get OAuth credentials from Google Cloud Console (Desktop app type)
     and save as ~/.gcal_mcp_credentials.json
  3. First run opens browser for one-time auth; token saved to ~/.gcal_mcp_token.json
"""

import datetime
import json
import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from mcp.server.fastmcp import FastMCP

SCOPES = ["https://www.googleapis.com/auth/calendar"]
TOKEN_PATH = os.path.expanduser("~/.gcal_mcp_token.json")
CREDS_PATH = os.path.expanduser("~/.gcal_mcp_credentials.json")

mcp = FastMCP("Google Calendar")


def _get_service():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, "w") as f:
            f.write(creds.to_json())
    return build("calendar", "v3", credentials=creds)


@mcp.tool()
def list_google_calendars() -> str:
    """List all calendars on the authenticated personal Google account."""
    result = _get_service().calendarList().list().execute()
    calendars = [
        {"id": c["id"], "name": c["summary"]}
        for c in result.get("items", [])
    ]
    return json.dumps(calendars, indent=2)


@mcp.tool()
def get_google_events(
    start_time: str,
    end_time: str,
    calendar_id: str = "primary",
) -> str:
    """
    Get personal Google Calendar events in a time window.

    Args:
        start_time: ISO 8601 datetime, e.g. '2026-05-15T00:00:00-05:00'
        end_time:   ISO 8601 datetime, e.g. '2026-05-16T00:00:00-05:00'
        calendar_id: calendar to query (default 'primary')
    """
    result = (
        _get_service()
        .events()
        .list(
            calendarId=calendar_id,
            timeMin=start_time,
            timeMax=end_time,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )
    events = []
    for e in result.get("items", []):
        events.append(
            {
                "id": e["id"],
                "title": e.get("summary", "(No title)"),
                "start": e["start"].get("dateTime", e["start"].get("date")),
                "end": e["end"].get("dateTime", e["end"].get("date")),
                "description": e.get("description", ""),
                "location": e.get("location", ""),
            }
        )
    return json.dumps(events, indent=2)


@mcp.tool()
def create_google_event(
    title: str,
    start_time: str,
    end_time: str,
    calendar_id: str = "primary",
    description: str = "",
    location: str = "",
) -> str:
    """
    Create an event on the personal Google Calendar.

    Args:
        title:       Event title
        start_time:  ISO 8601 with timezone, e.g. '2026-05-15T09:00:00-05:00'
        end_time:    ISO 8601 with timezone
        calendar_id: target calendar (default 'primary')
        description: optional event body text
        location:    optional location string
    """
    body: dict = {
        "summary": title,
        "start": {"dateTime": start_time},
        "end": {"dateTime": end_time},
    }
    if description:
        body["description"] = description
    if location:
        body["location"] = location

    created = _get_service().events().insert(calendarId=calendar_id, body=body).execute()
    return json.dumps({"id": created["id"], "link": created.get("htmlLink", "")})


@mcp.tool()
def delete_google_event(event_id: str, calendar_id: str = "primary") -> str:
    """
    Delete a personal Google Calendar event by ID.

    Args:
        event_id:    the event's ID (from get_google_events)
        calendar_id: calendar it lives in (default 'primary')
    """
    _get_service().events().delete(calendarId=calendar_id, eventId=event_id).execute()
    return json.dumps({"deleted": event_id})


if __name__ == "__main__":
    mcp.run()
