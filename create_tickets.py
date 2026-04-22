import os
import sys
import yaml
import requests
import anthropic
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

JIRA_URL = os.getenv("JIRA_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_PAT = os.getenv("JIRA_PAT")
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

JIRA_AUTH = (JIRA_EMAIL, JIRA_PAT)
JIRA_HEADERS = {"Accept": "application/json", "Content-Type": "application/json"}


def enrich_description(epic_context: str, story_title: str, app_context: str) -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    prompt = f"""You are a senior product manager writing Jira stories for a shipping business web app.

App context: {app_context}
Epic: {epic_context}
Story: {story_title}

Write a concise Jira story description. Include:
- One sentence user story (As a... I want... So that...)
- Acceptance criteria as a bullet list (3-5 items max)

Be specific, technical where appropriate, and brief."""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def get_or_create_epic(epic: dict) -> str:
    """Create epic in Jira, return its key."""
    payload = {
        "fields": {
            "project": {"key": JIRA_PROJECT_KEY},
            "summary": epic["summary"],
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": epic.get("description", epic["summary"])}],
                    }
                ],
            },
            "issuetype": {"name": "Epic"},
        }
    }

    resp = requests.post(
        f"{JIRA_URL}/rest/api/3/issue",
        json=payload,
        auth=JIRA_AUTH,
        headers=JIRA_HEADERS,
    )
    resp.raise_for_status()
    epic_key = resp.json()["key"]
    print(f"  Created epic: {epic_key} — {epic['summary']}")
    return epic_key


def create_story(story: dict, epic_key: str, epic_summary: str, app_context: str) -> str:
    description = story.get("description")
    if not description:
        print(f"    Enriching description for: {story['summary']}")
        description = enrich_description(epic_summary, story["summary"], app_context)

    payload = {
        "fields": {
            "project": {"key": JIRA_PROJECT_KEY},
            "summary": story["summary"],
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": description}],
                    }
                ],
            },
            "issuetype": {"name": "Story"},
            "parent": {"key": epic_key},
        }
    }

    if "story_points" in story:
        payload["fields"]["story_points"] = story["story_points"]

    resp = requests.post(
        f"{JIRA_URL}/rest/api/3/issue",
        json=payload,
        auth=JIRA_AUTH,
        headers=JIRA_HEADERS,
    )
    resp.raise_for_status()
    story_key = resp.json()["key"]
    print(f"    Created story: {story_key} — {story['summary']}")
    return story_key


def run(yaml_path: str):
    path = Path(yaml_path)
    if not path.exists():
        print(f"File not found: {yaml_path}")
        sys.exit(1)

    with open(path) as f:
        data = yaml.safe_load(f)

    app_context = data.get("app_context", "A shipping business web app.")
    epic = data["epic"]
    stories = data.get("stories", [])

    print(f"\nCreating epic: {epic['summary']}")
    epic_key = get_or_create_epic(epic)

    print(f"\nCreating {len(stories)} stories under {epic_key}:")
    for story in stories:
        create_story(story, epic_key, epic["summary"], app_context)

    print("\nDone.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python create_tickets.py <path_to_yaml>")
        sys.exit(1)
    run(sys.argv[1])
