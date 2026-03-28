---
name: openproject-skill
description: "OpenProject CRUD skill (Python) — manage work packages (with full assignee, estimates & progress support), projects, groups, news, users, watchers, relations, notifications, time entries, comments, attachments, wiki pages, and more via OpenProject API v3."
metadata:
  {"openclaw": 
    {
      "emoji": "📊",
      "requires": { "bins": ["uv"], "env": ["OP_HOST", "OP_API_TOKEN"] }, 
      "optional": {
        "env": ["OP_DEFAULT_PROJECT", "OP_MAX_RESULTS", "OP_MAX_FILE_SIZE"]
      }, 
      "primaryEnv": "OP_API_TOKEN"
    }
  }
---

# OpenProject Skill (Python)

Manage OpenProject work packages, projects, groups, news, users, watchers, relations, notifications, time entries, comments, attachments, wiki pages, and more via API v3. Works with cloud and self-hosted instances.

Full support for **assignee**, **responsible**, **estimated time**, **remaining time**, **duration**, **start/due dates**, **version**, and **category** on work package create and update.

## Setup

1. Log in to your OpenProject instance
2. Go to **My Account → Access Tokens → + Add**
3. Create an API token and copy it
4. Set environment variables (or create `.env` in `{baseDir}`):

```
OP_HOST=https://projects.example.com
OP_API_TOKEN=your-api-token
OP_DEFAULT_PROJECT=my-project
```

5. Install dependencies: `cd {baseDir} && uv sync`

## Commands

### Work Packages

```bash
# List work packages (with optional filters)
python {baseDir}/scripts/openproject.py wp-list --project my-project --status open --assignee me

# Create a work package (full field support)
python {baseDir}/scripts/openproject.py wp-create --project my-project --type Task --subject "Fix login bug" --description "Users can't log in" --assignee me --estimated-time 8h --start-date 2026-03-21 --due-date 2026-03-25 --priority High

# Read work package details (shows all fields including estimates & progress)
python {baseDir}/scripts/openproject.py wp-read --id 42

# Update a work package (full field support including assignee & progress)
python {baseDir}/scripts/openproject.py wp-update --id 42 --assignee 5 --estimated-time 12h --remaining-time 4h --percent-done 66 --status "In progress" --version "Sprint 5"

# Unassign / clear fields
python {baseDir}/scripts/openproject.py wp-update --id 42 --assignee none --version none --start-date none

# Delete a work package (requires --confirm)
python {baseDir}/scripts/openproject.py wp-delete --id 42 --confirm
```

### Projects

```bash
python {baseDir}/scripts/openproject.py project-list
python {baseDir}/scripts/openproject.py project-read --id my-project
python {baseDir}/scripts/openproject.py project-create --name "My Project" --identifier my-project
```

### Comments (Activities)

```bash
python {baseDir}/scripts/openproject.py comment-list --wp-id 42
python {baseDir}/scripts/openproject.py comment-add --wp-id 42 --body "Ready for review"
```

### Attachments

```bash
python {baseDir}/scripts/openproject.py attachment-list --wp-id 42
python {baseDir}/scripts/openproject.py attachment-add --wp-id 42 --file ./screenshot.png
python {baseDir}/scripts/openproject.py attachment-delete --id 10 --confirm
```

### Time Entries

```bash
python {baseDir}/scripts/openproject.py time-list --project my-project
python {baseDir}/scripts/openproject.py time-create --wp-id 42 --hours 2.5 --comment "Code review" --activity-id 1
python {baseDir}/scripts/openproject.py time-update --id 5 --hours 3 --comment "Updated"
python {baseDir}/scripts/openproject.py time-delete --id 5 --confirm
```

### Statuses & Reference Data

```bash
python {baseDir}/scripts/openproject.py status-list
python {baseDir}/scripts/openproject.py type-list
python {baseDir}/scripts/openproject.py priority-list
python {baseDir}/scripts/openproject.py member-list --project my-project
python {baseDir}/scripts/openproject.py version-list --project my-project
python {baseDir}/scripts/openproject.py category-list --project my-project
```

### Users

```bash
python {baseDir}/scripts/openproject.py user-list
python {baseDir}/scripts/openproject.py user-list --status active --name "John"
python {baseDir}/scripts/openproject.py user-read --id 5
python {baseDir}/scripts/openproject.py user-me
```

### Notifications

```bash
python {baseDir}/scripts/openproject.py notification-list
python {baseDir}/scripts/openproject.py notification-list --unread
python {baseDir}/scripts/openproject.py notification-read --id 100
python {baseDir}/scripts/openproject.py notification-mark-read --id 100
python {baseDir}/scripts/openproject.py notification-mark-read --all
python {baseDir}/scripts/openproject.py notification-mark-unread --id 100
```

### Documents

```bash
python {baseDir}/scripts/openproject.py document-list
python {baseDir}/scripts/openproject.py document-read --id 5
python {baseDir}/scripts/openproject.py document-update --id 5 --title "Updated title"
```

### Revisions

```bash
python {baseDir}/scripts/openproject.py revision-read --id 10
python {baseDir}/scripts/openproject.py revision-list-by-wp --wp-id 42
```

### Capabilities & Actions

```bash
python {baseDir}/scripts/openproject.py capability-list --principal me
python {baseDir}/scripts/openproject.py capability-global
python {baseDir}/scripts/openproject.py action-list
python {baseDir}/scripts/openproject.py action-read --id work_packages/create
```

### My Preferences

```bash
python {baseDir}/scripts/openproject.py my-preferences-read
python {baseDir}/scripts/openproject.py my-preferences-update --time-zone "Europe/Brussels" --comment-order desc
```

### Render

```bash
python {baseDir}/scripts/openproject.py render-markdown --text "**bold** and _italic_"
python {baseDir}/scripts/openproject.py render-plain --text "plain text"
```

### Posts (Forum)

```bash
python {baseDir}/scripts/openproject.py post-read --id 5
python {baseDir}/scripts/openproject.py post-attachment-list --id 5
```

### Reminders

```bash
python {baseDir}/scripts/openproject.py reminder-list
python {baseDir}/scripts/openproject.py reminder-create --wp-id 42 --remind-at "2026-03-20T09:00:00Z" --note "Check status"
python {baseDir}/scripts/openproject.py reminder-update --id 3 --remind-at "2026-03-21T09:00:00Z"
python {baseDir}/scripts/openproject.py reminder-delete --id 3 --confirm
```

### Days (Working/Non-Working)

```bash
python {baseDir}/scripts/openproject.py day-read --date 2026-03-18
python {baseDir}/scripts/openproject.py days-list --from 2026-03-01 --to 2026-03-31
python {baseDir}/scripts/openproject.py non-working-days-list
python {baseDir}/scripts/openproject.py non-working-day-read --date 2026-12-25
python {baseDir}/scripts/openproject.py week-days-list
python {baseDir}/scripts/openproject.py week-day-read --day 6
```

### Configuration

```bash
python {baseDir}/scripts/openproject.py config-read
python {baseDir}/scripts/openproject.py project-config-read --project my-project
```

### Relations

```bash
python {baseDir}/scripts/openproject.py relation-list --wp-id 42
python {baseDir}/scripts/openproject.py relation-create --wp-id 42 --to-wp-id 43 --type blocks
python {baseDir}/scripts/openproject.py relation-update --id 5 --type follows --lag 1
python {baseDir}/scripts/openproject.py relation-delete --id 5 --confirm
```

### Watchers

```bash
python {baseDir}/scripts/openproject.py watcher-list --wp-id 42
python {baseDir}/scripts/openproject.py watcher-add --wp-id 42 --user-id 5
python {baseDir}/scripts/openproject.py watcher-remove --wp-id 42 --user-id 5
python {baseDir}/scripts/openproject.py watcher-available --wp-id 42
```

### Groups

```bash
python {baseDir}/scripts/openproject.py group-list
python {baseDir}/scripts/openproject.py group-read --id 3
python {baseDir}/scripts/openproject.py group-create --name "Dev Team" --members 5,6,7
python {baseDir}/scripts/openproject.py group-update --id 3 --name "Engineering" --members 5,6,7,8
python {baseDir}/scripts/openproject.py group-delete --id 3 --confirm
```

### News

```bash
python {baseDir}/scripts/openproject.py news-list
python {baseDir}/scripts/openproject.py news-create --project my-project --title "Sprint 12 Released" --summary "Bug fixes" --description "Details..."
python {baseDir}/scripts/openproject.py news-update --id 5 --title "Updated headline"
python {baseDir}/scripts/openproject.py news-delete --id 5 --confirm
```

### Wiki Pages

```bash
python {baseDir}/scripts/openproject.py wiki-read --id 72
python {baseDir}/scripts/openproject.py wiki-attachment-list --id 72
python {baseDir}/scripts/openproject.py wiki-attachment-add --id 72 --file ./diagram.png
```

### Enterprise Features

```bash
# Project Phases
python {baseDir}/scripts/openproject.py project-phase-definition-list
python {baseDir}/scripts/openproject.py project-phase-read --id 5

# Portfolios
python {baseDir}/scripts/openproject.py portfolio-list
python {baseDir}/scripts/openproject.py portfolio-update --id 1 --name "Q1 Portfolio"
python {baseDir}/scripts/openproject.py portfolio-delete --id 1 --confirm

# Programs
python {baseDir}/scripts/openproject.py program-list
python {baseDir}/scripts/openproject.py program-update --id 1 --name "Platform Program"
python {baseDir}/scripts/openproject.py program-delete --id 1 --confirm

# Placeholder Users
python {baseDir}/scripts/openproject.py placeholder-user-list
python {baseDir}/scripts/openproject.py placeholder-user-create --name "Future Developer"
python {baseDir}/scripts/openproject.py placeholder-user-delete --id 10 --confirm

# Budgets
python {baseDir}/scripts/openproject.py budget-list --project my-project
python {baseDir}/scripts/openproject.py budget-read --id 3

# Meetings
python {baseDir}/scripts/openproject.py meeting-read --id 10
python {baseDir}/scripts/openproject.py meeting-attachment-list --id 10
python {baseDir}/scripts/openproject.py meeting-attachment-add --id 10 --file ./agenda.pdf
```

### OAuth / Help Texts / Custom Fields

```bash
python {baseDir}/scripts/openproject.py oauth-app-read --id 1
python {baseDir}/scripts/openproject.py help-text-list
python {baseDir}/scripts/openproject.py custom-field-items --id 10
python {baseDir}/scripts/openproject.py custom-action-execute --id 1 --wp-id 42
```

## Security

- API token auth (Basic auth with `apikey` as username)
- No secrets or tokens printed to stdout
- All delete operations require explicit `--confirm` flag
- Path traversal prevention for file uploads
- Built-in rate limiting with exponential backoff retry

## Dependencies

- `click` — CLI framework
- `httpx` — HTTP client
- `python-dotenv` — environment variable loading
- Python >= 3.11
