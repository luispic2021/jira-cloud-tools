# jira-cloud-tools

Product Manager tools to bulk-create Jira epics and stories, with Claude AI auto-enriching any story that lacks a description.

## Requirements

- Python 3.9+
- A Jira Cloud account with API access
- An Anthropic API key

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in your values
```

### Environment variables (`.env`)

| Variable | Description |
|---|---|
| `JIRA_URL` | Your Jira base URL, e.g. `https://yourcompany.atlassian.net` |
| `JIRA_EMAIL` | The email tied to your Jira API token |
| `JIRA_PAT` | Your Jira API token (from id.atlassian.com/manage-profile/security) |
| `JIRA_PROJECT_KEY` | Project key, e.g. `SHIP` |
| `ANTHROPIC_API_KEY` | Your Anthropic API key |

## Usage

```bash
python create_tickets.py epic_infrastructure.yaml
```

The script creates the epic first, then creates all stories under it. Stories with no `description` field are auto-enriched by Claude before being posted.

## Defining an epic in YAML

```yaml
app_context: |
  Describe the product here — stack, domain, team, etc.
  Injected into every Claude prompt so all descriptions stay consistent.

epic:
  summary: "Epic title"
  description: "Optional epic description"

stories:
  - summary: "Story with a pre-written description"
    description: |
      As a user I want X so that Y.
      Acceptance criteria:
      - ...

  - summary: "Story with no description — Claude will write one"
    # description intentionally omitted

  - summary: "Story with story points"
    story_points: 3
```

One YAML file per epic. Duplicate `epic_infrastructure.yaml` as a starting point.

## Key design decisions

- **Bring-your-own description or let Claude write it** — stories with a `description` are pushed as-is; empty ones trigger Claude enrichment automatically.
- **`app_context` for consistency** — injected into every Claude prompt so all generated descriptions share the same domain vocabulary.
- **Next-gen Jira projects** — this tool uses the `parent` field to link stories to their epic (not the deprecated `customfield_10014` Epic Link field). It targets the Jira Cloud next-gen (team-managed) project model.

## Troubleshooting

**Stories created but not linked to the epic**
This project uses next-gen Jira (team-managed), where the story→epic relationship is expressed via the `parent` field. If you're on a classic Jira project, replace `"parent": {"key": epic_key}` with `"customfield_10014": epic_key` in `create_story()`.

**Epic creation fails**
Classic Jira projects also require an Epic Name custom field (`customfield_10011`). Add `"customfield_10011": epic["summary"]` to the epic payload if your instance requires it.

To inspect your instance's fields:

```bash
source .env
curl -s -u "$JIRA_EMAIL:$JIRA_PAT" -H "Accept: application/json" \
  "$JIRA_URL/rest/api/3/field" | python3 -m json.tool | grep -i epic
```
