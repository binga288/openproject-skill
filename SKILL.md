---
name: openproject-skill
description: "OpenProject CRUD skill (Python) — manage work packages (with full assignee, estimates & progress support), projects, groups, news, users, watchers, relations, notifications, time entries, comments, attachments, wiki pages, and more via OpenProject API v3. Integrates telegram-task-tracker for pre-processing unstructured chat input into structured in-memory task rows, then applies semantic similarity search to detect duplicates before creation. OpenProject is the single source of truth — no local task files."
metadata:
  {"openclaw": 
    {
      "emoji": "📊",
      "requires": { "bins": ["uv"], "env": ["OP_HOST", "OP_API_TOKEN"] }, 
      "optional": {
        "env": ["OP_DEFAULT_PROJECT", "OP_MAX_RESULTS", "OP_MAX_FILE_SIZE", "OPENCLAW_API_HOST"]
      }
    }
  }
---

# OpenProject Skill (Python)

Manage OpenProject work packages, projects, groups, news, users, watchers, relations, notifications, time entries, comments, attachments, wiki pages, and more via API v3. Works with cloud and self-hosted instances.

Full support for **assignee**, **responsible**, **estimated time**, **remaining time**, **duration**, **start/due dates**, **version**, and **category** on work package create and update.

Integrates **telegram-task-tracker** as a mandatory pre-processing step — before creating any task, the agent must first parse and organize the input through the Telegram task tracker to produce **structured in-memory task rows** (no local files), then apply **semantic similarity search** via OpenClaw API to detect duplicates.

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

5. (Optional) Set the OpenClaw API host for similarity search:

```
OPENCLAW_API_HOST=http://localhost:8000
```
- `python-dotenv` — environment variable loading
- Python >= 3.11

### 晨會回報解析規則（重要）

晨會回報格式如 `1. Mac 紅卡demo , 抽紅卡交接祐呈。5/21檔案檢查...` 是**狀態報告**（該成員今天做了什麼），不是 task creation（指派新工作）。解析方式：

1. 先 fetch `wp-list --status open --full` 取得現有任務
2. 比對晨會回報中提到的工作，視為 `UPDATE` / `NO_OP`，而非 `CREATE`
3. 若無匹配任務，再考慮建立新任務（需經相似度檢查）
4. 若多名成員回報同一任務不同部分，合併為一次 UPDATE

**錯誤示範**：看到 `Mac 紅卡demo` 就以為要建立新任務 → 建立一堆 [#127, #128, #129, #130, #131, #132] 其中多數是已存在任務的狀態更新。

**正確流程**：先 `wp-list --full` 比對 → 有匹配就 UPDATE 現有任務 → 無匹配才 CREATE。

### CLI Path Per-Environment

The skill supports two invocation styles:
- `uv run python {baseDir}/scripts/openproject.py <cmd>` — works when uv is in PATH
- `{baseDir}/.venv/bin/openproject <cmd>` — direct binary, always works when the .venv is present

In this environment (WSL + hermes-agent):
- `{baseDir}` = `/root/.hermes/skills/openproject-skill/`
- The `.venv/bin/openproject` and `.venv/bin/python` binaries may fail with `GLIBC_2.38 not found` on older hosts — if so, use the **temp venv workaround** below.

**Working invocation pattern (use this when .venv binaries fail):**

```bash
# Create a temp venv with the host's system Python (avoids GLIBC version mismatch)
cd /tmp && uv venv myenv --python 3.12
uv run --python /tmp/myenv/bin/python \
  --with click --with httpx --with python-dotenv \
  python /root/.hermes/skills/openproject-skill/scripts/openproject.py <cmd>
```

**NOT**: `uv run python {baseDir}/scripts/openproject.py` without `--python` — uv will still resolve to the broken `.venv/bin/python3`.
**Working invocation pattern (use this when .venv binaries fail):**

```bash
# Create a temp venv with the host's system Python (avoids GLIBC version mismatch)
cd /tmp && uv venv myenv --python 3.12
uv run --python /tmp/myenv/bin/python \
  --with click --with httpx --with python-dotenv \
  python /root/.hermes/skills/openproject-skill/scripts/openproject.py <cmd>
```

**NOT**: `uv run python {baseDir}/scripts/openproject.py` without `--python` — uv will still resolve to the broken `.venv/bin/python3`.

### User ID Mapping

For this team's OpenProject instance, see `references/user-mapping.md` for the current user roster, Telegram-to-OpenProject name mapping table, and CLI invocation patterns per host.

### Cron Job Delivery Targets

For Telegram topic delivery targets, see `references/cron-jobs.md`.

---

### Work Packages

Before creating any work package, use the OpenClaw similarity API to check for semantically similar existing tasks.

**API Endpoint:** `POST ${OPENCLAW_API_HOST}/api/tasks/similarity` (default: `http://0.0.0.0:8000`)

```bash
# Search for similar tasks by title and description
curl -X POST "${OPENCLAW_API_HOST:-http://0.0.0.0:8000}/api/tasks/similarity" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Fix login bug",
    "description": "Users cannot log in after password reset",
    "top_k": 5,
    "project_id": 1
  }'
```

**Request fields:**

| Field | Type | Required | Default | Description |
|---|---|---:|---:|---|
| `title` | `string` | Yes | — | Task title to search against |
| `description` | `string` | No | `""` | Task description for additional context |
| `top_k` | `integer` | No | `10` | Number of results to return (1–100) |
| `project_id` | `integer \| null` | No | `null` | Limit search to a specific project |

**Response example (200 OK):**

```json
{
  "results": [
    {
      "task_id": 10,
      "title": "Deploy pipeline",
      "score": 0.88,
      "status": "In progress"
    },
    {
      "task_id": 20,
      "title": "CI/CD setup",
      "score": 0.7,
      "status": "New"
    }
  ]
}
```

- `score` = `1 - cosine_distance` — higher means more similar
- Results are sorted by score descending
- Empty `results` array means no similar tasks found

### Work Packages

```bash
# List work packages (with optional filters)
uv run python {baseDir}/scripts/openproject.py wp-list --project my-project --status open --assignee me

# Create a work package (full field support)
uv run python {baseDir}/scripts/openproject.py wp-create --project my-project --type Task --subject "Fix login bug" --description "Users can't log in" --assignee me --estimated-time 8h --start-date 2026-03-21 --due-date 2026-03-25 --priority High

# Read work package details (shows all fields including estimates & progress)
uv run python {baseDir}/scripts/openproject.py wp-read --id 42

# Update a work package (full field support including assignee & progress)
uv run python {baseDir}/scripts/openproject.py wp-update --id 42 --assignee 5 --estimated-time 12h --remaining-time 4h --percent-done 66 --status "In progress" --version "Sprint 5"

# Unassign / clear fields
uv run python {baseDir}/scripts/openproject.py wp-update --id 42 --assignee none --version none --start-date none

# Delete a work package (requires --confirm)
uv run python {baseDir}/scripts/openproject.py wp-delete --id 42 --confirm
```

### Projects

```bash
uv run python {baseDir}/scripts/openproject.py project-list
uv run python {baseDir}/scripts/openproject.py project-read --id my-project
uv run python {baseDir}/scripts/openproject.py project-create --name "My Project" --identifier my-project
```

### Comments (Activities)

```bash
uv run python {baseDir}/scripts/openproject.py comment-list --wp-id 42
uv run python {baseDir}/scripts/openproject.py comment-add --wp-id 42 --body "Ready for review"
```

### Attachments

```bash
uv run python {baseDir}/scripts/openproject.py attachment-list --wp-id 42
uv run python {baseDir}/scripts/openproject.py attachment-add --wp-id 42 --file ./screenshot.png
uv run python {baseDir}/scripts/openproject.py attachment-delete --id 10 --confirm
```

### Time Entries

```bash
uv run python {baseDir}/scripts/openproject.py time-list --project my-project
uv run python {baseDir}/scripts/openproject.py time-create --wp-id 42 --hours 2.5 --comment "Code review" --activity-id 1
uv run python {baseDir}/scripts/openproject.py time-update --id 5 --hours 3 --comment "Updated"
uv run python {baseDir}/scripts/openproject.py time-delete --id 5 --confirm
```

### Statuses & Reference Data

```bash
uv run python {baseDir}/scripts/openproject.py status-list
uv run python {baseDir}/scripts/openproject.py type-list
uv run python {baseDir}/scripts/openproject.py priority-list
uv run python {baseDir}/scripts/openproject.py member-list --project my-project
uv run python {baseDir}/scripts/openproject.py version-list --project my-project
uv run python {baseDir}/scripts/openproject.py category-list --project my-project
```

### Users

```bash
uv run python {baseDir}/scripts/openproject.py user-list
uv run python {baseDir}/scripts/openproject.py user-list --status active --name "John"
uv run python {baseDir}/scripts/openproject.py user-read --id 5
uv run python {baseDir}/scripts/openproject.py user-read --id me
uv run python {baseDir}/scripts/openproject.py user-me

# Create an invited user (only email is required — invitation email will be sent)
uv run python {baseDir}/scripts/openproject.py user-create --email "alice@example.com" --first-name Alice --last-name Wonder --login a.wonder

# Create an active user with a password (login + password required)
uv run python {baseDir}/scripts/openproject.py user-create \
  --status active \
  --login j.sheppard \
  --first-name John --last-name Sheppard \
  --email shep@mail.com \
  --password "StrongPassw0rd!" \
  --language en \
  --admin

# Create an active user authenticated via LDAP / OmniAuth (no password)
uv run python {baseDir}/scripts/openproject.py user-create --status active --login l.user --email l@x.com --auth-source 1
uv run python {baseDir}/scripts/openproject.py user-create --status active --login o.user --email o@x.com --identity-url "https://idp.example.com/u/o"

# Update user attributes (admin or manage_user permission)
uv run python {baseDir}/scripts/openproject.py user-update --id 14 --first-name Mara --last-name Jade --email m.jade@empire.org --language en
uv run python {baseDir}/scripts/openproject.py user-update --id 14 --admin           # grant admin
uv run python {baseDir}/scripts/openproject.py user-update --id 14 --no-admin        # revoke admin

# Self-service password change (must provide current password)
uv run python {baseDir}/scripts/openproject.py user-update --id me --password "NewPassw0rd!" --current-password "OldPassw0rd!"

# Permanently delete a user (requires --confirm; admin or self-delete only)
uv run python {baseDir}/scripts/openproject.py user-delete --id 14 --confirm
uv run python {baseDir}/scripts/openproject.py user-delete --id me --confirm
```

Notes:

- `status` is only writable on **create** (`active` or `invited`). To activate or deactivate an existing user, use the lock/unlock endpoints (not yet wired as commands).
- `--admin/--no-admin` on `user-update` only sends the field when explicitly passed; omitting it leaves the flag unchanged.
- `--current-password` is required when a user changes **their own** password; it is ignored when an administrator updates another user.
- `user-delete` returns `202 Accepted` — deletion is processed asynchronously and is permanent. Admin deletion is gated by the instance setting `users_deletable_by_admin`; self-deletion by `users_deletable_by_self`.

### Notifications

```bash
uv run python {baseDir}/scripts/openproject.py notification-list
uv run python {baseDir}/scripts/openproject.py notification-list --unread
uv run python {baseDir}/scripts/openproject.py notification-read --id 100
uv run python {baseDir}/scripts/openproject.py notification-mark-read --id 100
uv run python {baseDir}/scripts/openproject.py notification-mark-read --all
uv run python {baseDir}/scripts/openproject.py notification-mark-unread --id 100
```

### Documents

> ⚠️ **API Capability Limitation (confirmed 2026-05-28):** OpenProject API v3 Documents endpoint only supports **READ** and **UPDATE** — there is **no POST /documents endpoint** for creation. Wiki pages (`/wiki_pages`) also only support **READ** — no create/update. These cannot be automated via API; files must be created manually in the OpenProject UI.

```bash
# READ and UPDATE only — no create command available
uv run python {baseDir}/scripts/openproject.py document-list
uv run python {baseDir}/scripts/openproject.py document-read --id 5
uv run python {baseDir}/scripts/openproject.py document-update --id 5 --title "Updated title"
```

### Revisions

```bash
uv run python {baseDir}/scripts/openproject.py revision-read --id 10
uv run python {baseDir}/scripts/openproject.py revision-list-by-wp --wp-id 42
```

### Capabilities & Actions

```bash
uv run python {baseDir}/scripts/openproject.py capability-list --principal me
uv run python {baseDir}/scripts/openproject.py capability-global
uv run python {baseDir}/scripts/openproject.py action-list
uv run python {baseDir}/scripts/openproject.py action-read --id work_packages/create
```

### My Preferences

```bash
uv run python {baseDir}/scripts/openproject.py my-preferences-read
uv run python {baseDir}/scripts/openproject.py my-preferences-update --time-zone "Europe/Brussels" --comment-order desc
```

### Render

```bash
uv run python {baseDir}/scripts/openproject.py render-markdown --text "**bold** and _italic_"
uv run python {baseDir}/scripts/openproject.py render-plain --text "plain text"
```

### Posts (Forum)

```bash
uv run python {baseDir}/scripts/openproject.py post-read --id 5
uv run python {baseDir}/scripts/openproject.py post-attachment-list --id 5
```

### Reminders

```bash
uv run python {baseDir}/scripts/openproject.py reminder-list
uv run python {baseDir}/scripts/openproject.py reminder-create --wp-id 42 --remind-at "2026-03-20T09:00:00Z" --note "Check status"
uv run python {baseDir}/scripts/openproject.py reminder-update --id 3 --remind-at "2026-03-21T09:00:00Z"
uv run python {baseDir}/scripts/openproject.py reminder-delete --id 3 --confirm
```

### Days (Working/Non-Working)

```bash
uv run python {baseDir}/scripts/openproject.py day-read --date 2026-03-18
uv run python {baseDir}/scripts/openproject.py days-list --from 2026-03-01 --to 2026-03-31
uv run python {baseDir}/scripts/openproject.py non-working-days-list
uv run python {baseDir}/scripts/openproject.py non-working-day-read --date 2026-12-25
uv run python {baseDir}/scripts/openproject.py week-days-list
uv run python {baseDir}/scripts/openproject.py week-day-read --day 6
```

### Configuration

```bash
uv run python {baseDir}/scripts/openproject.py config-read
uv run python {baseDir}/scripts/openproject.py project-config-read --project my-project
```

### Relations

```bash
uv run python {baseDir}/scripts/openproject.py relation-list --wp-id 42
uv run python {baseDir}/scripts/openproject.py relation-create --wp-id 42 --to-wp-id 43 --type blocks
uv run python {baseDir}/scripts/openproject.py relation-update --id 5 --type follows --lag 1
uv run python {baseDir}/scripts/openproject.py relation-delete --id 5 --confirm
```

### Watchers

```bash
uv run python {baseDir}/scripts/openproject.py watcher-list --wp-id 42
uv run python {baseDir}/scripts/openproject.py watcher-add --wp-id 42 --user-id 5
uv run python {baseDir}/scripts/openproject.py watcher-remove --wp-id 42 --user-id 5
uv run python {baseDir}/scripts/openproject.py watcher-available --wp-id 42
```

### Groups

```bash
uv run python {baseDir}/scripts/openproject.py group-list
uv run python {baseDir}/scripts/openproject.py group-read --id 3
uv run python {baseDir}/scripts/openproject.py group-create --name "Dev Team" --members 5,6,7
uv run python {baseDir}/scripts/openproject.py group-update --id 3 --name "Engineering" --members 5,6,7,8
uv run python {baseDir}/scripts/openproject.py group-delete --id 3 --confirm
```

### News

```bash
uv run python {baseDir}/scripts/openproject.py news-list
uv run python {baseDir}/scripts/openproject.py news-create --project my-project --title "Sprint 12 Released" --summary "Bug fixes" --description "Details..."
uv run python {baseDir}/scripts/openproject.py news-update --id 5 --title "Updated headline"
uv run python {baseDir}/scripts/openproject.py news-delete --id 5 --confirm
```

### Wiki Pages

> ⚠️ **Read-only API:** OpenProject `/wiki_pages` endpoint only supports **READ** — no create, update, or delete. Attachments can be added (via separate attachment endpoint) but wiki content itself cannot be automated.

```bash
uv run python {baseDir}/scripts/openproject.py wiki-read --id 72
uv run python {baseDir}/scripts/openproject.py wiki-attachment-list --id 72
uv run python {baseDir}/scripts/openproject.py wiki-attachment-add --id 72 --file ./diagram.png
```

### Enterprise Features

```bash
# Project Phases
uv run python {baseDir}/scripts/openproject.py project-phase-definition-list
uv run python {baseDir}/scripts/openproject.py project-phase-read --id 5

# Portfolios
uv run python {baseDir}/scripts/openproject.py portfolio-list
uv run python {baseDir}/scripts/openproject.py portfolio-update --id 1 --name "Q1 Portfolio"
uv run python {baseDir}/scripts/openproject.py portfolio-delete --id 1 --confirm

# Programs
uv run python {baseDir}/scripts/openproject.py program-list
uv run python {baseDir}/scripts/openproject.py program-update --id 1 --name "Platform Program"
uv run python {baseDir}/scripts/openproject.py program-delete --id 1 --confirm

# Placeholder Users
uv run python {baseDir}/scripts/openproject.py placeholder-user-list
uv run python {baseDir}/scripts/openproject.py placeholder-user-create --name "Future Developer"
uv run python {baseDir}/scripts/openproject.py placeholder-user-delete --id 10 --confirm

# Budgets
uv run python {baseDir}/scripts/openproject.py budget-list --project my-project
uv run python {baseDir}/scripts/openproject.py budget-read --id 3

# Meetings
uv run python {baseDir}/scripts/openproject.py meeting-read --id 10
uv run python {baseDir}/scripts/openproject.py meeting-attachment-list --id 10
uv run python {baseDir}/scripts/openproject.py meeting-attachment-add --id 10 --file ./agenda.pdf
```

### OAuth / Help Texts / Custom Fields

```bash
uv run python {baseDir}/scripts/openproject.py oauth-app-read --id 1
uv run python {baseDir}/scripts/openproject.py help-text-list
uv run python {baseDir}/scripts/openproject.py custom-field-items --id 10
uv run python {baseDir}/scripts/openproject.py custom-action-execute --id 1 --wp-id 42
```

## Rules

### Task Pre-processing — Telegram Chat Parsing (Mandatory First Step)

**This rule applies to ALL work package creation requests, with no exceptions. It runs BEFORE similarity check.**

When the user asks to create work packages — whether from a single request, a batch, or raw chat logs — the agent MUST first use the **telegram-task-tracker** skill to parse and organize the input into a structured in-memory list of task rows.

**Procedure:**

1. **Invoke telegram-task-tracker**: Read and follow the skill at [skills/telegram-task-tracker/SKILL.md](../telegram-task-tracker/SKILL.md). Feed the user's input (chat transcript, free-form request, or task list) as `{{user_input}}` to the system/user prompt defined in that skill.

2. **Produce structured in-memory rows**: The output MUST be a structured in-memory list of rows with fields: `Action | WP_ID | Task | Assignee | Date | Status | Description | Changed_Fields`. This list is the **single source of truth** for the rest of this turn. There is **no on-disk task file** — the rows live only in memory until the matching OP CLI calls are issued.

3. **Present to user for confirmation using the card format**: Render the extracted rows to the user using the per-assignee vertical card format defined in `telegram-task-tracker` Section 4 (Mode B). Do **NOT** render as a Markdown table — Telegram displays tables poorly. Ask the user to confirm, modify, or reject entries before proceeding. Do **NOT** create any work packages until the user confirms.

4. **Route each row by Action**:
   - `CREATE` → proceed to **Similarity Check** (next rule), then `wp-create` if no duplicate.
   - `UPDATE` → use the `WP_ID` carried from `wp-list` baseline (or look up via similarity API per `telegram-task-tracker` Section 3.6 pre-flight check), then run `wp-update --id <WP_ID>`. Never read `WP_ID` from a local file.
   - `CLOSE` → same `WP_ID` resolution as UPDATE, then `wp-update --id <WP_ID> --status "Closed"`.
   - `NO_OP` → skip; no CLI call.
   - `STALE` → `comment-add --wp-id <WP_ID> --body "[stale since YYYY-MM-DD] ..."` and optionally `wp-update --id <WP_ID> --description ...`.

5. **Carry forward fields**: Map the row fields to OpenProject CLI flags:
   - `Task` → `--subject`
   - `Assignee` → `--assignee` (validate via Batch Assignee Validation rule)
   - `Date` → `--due-date` (if parseable as `YYYY-MM-DD`; skip if `TBD`)
   - `Status` → `--status` (map to OpenProject status names)
   - `Description` → `--description`

**Example interaction:**

```
User: 幫我把這段 Telegram 對話建成任務：
[Alice]: 我來處理 API 的部分，下週五前搞定
[Bob]: 登入的 bug 我修，今天會完成
[Charlie]: 文件的部分還沒有人認領

Agent:
1. Fetches BASELINE = wp-list --project <X> --status open
2. Invokes telegram-task-tracker → produces 3 in-memory rows.
3. Presents to user using the card format (grouped by assignee):

👤 @Alice 的任務：

1.
Date: 2026-04-17
Assignee: @Alice
Task: API implementation
Status: To Do
Description: Handle the API part

👤 @Bob 的任務：

1.
Date: 2026-04-11
Assignee: @Bob
Task: Fix login bug
Status: In Progress
Description: Fix the login bug, completing today

👤 Unassigned 的任務：

1.
Date: TBD
Assignee: Unassigned
Task: Documentation
Status: To Do
Description: Documentation work, no one claimed yet

Asks: "以上是從對話中整理出的任務，請確認是否正確，或需要修改？"

4. User confirms → proceeds to similarity check for each CREATE row, then creates work packages.
```

**Edge cases:**

- If the user's input is already a well-structured single task (e.g., "Create a task 'Fix login bug'"), the agent still runs the telegram-task-tracker step. For a single explicit task the in-memory list will have one `CREATE` row — this is expected and keeps the flow consistent.
- If telegram-task-tracker produces no rows (no actionable tasks detected), report this to the user and ask for clarification. Do NOT create any work packages.

---

### Task Creation — Mandatory Similarity Check

**This rule applies to ALL `CREATE` rows from the pre-processing step, with no exceptions.**

After the user confirms the structured rows (presented as per-assignee cards), for each row with `Action = CREATE`, the agent MUST follow this procedure:

1. **Search for similar tasks**: Call `POST ${OPENCLAW_API_HOST}/api/tasks/similarity` with the row's `Task` as `title`, `Description` as `description`, and `project_id` (if known). Use `top_k: 10` by default.

2. **Evaluate results**: Examine the returned `results` array. Apply these thresholds:
   - **score ≥ 0.85** → treat as **duplicate** (high confidence)
   - **0.70 ≤ score < 0.85** → treat as **potentially related** (needs user confirmation)
   - **score < 0.70** → treat as **distinct** (safe to create)

3. **Act based on evaluation**:

   - **Duplicate found (score ≥ 0.85)**:
     - Do **NOT** create a new work package.
     - Instead, add a comment to the existing work package via `comment-add --wp-id <task_id> --body "<context>"`.
     - Report to the user: which existing task matched, the score, and that a comment was added instead of creating a duplicate.

   - **Potentially related (0.70 ≤ score < 0.85)**:
     - Present the similar tasks to the user with their scores and titles.
     - Ask the user to confirm: create a new task, or add a comment to an existing one.
     - Do **NOT** proceed until the user confirms.

   - **No match (score < 0.70 or empty results)**:
     - Proceed to create the new work package as normal.

4. **Report**: Always show the similarity search results (or lack thereof) to the user before taking action.

**Example — full flow (telegram parsing → similarity check → create):**

```
User: 幫我建一個任務 "Set up CI pipeline" 在 backend 專案

Agent:
1. Invokes telegram-task-tracker → produces one in-memory row:

   👤 Unassigned 的任務：

   1.
   Date: TBD
   Assignee: Unassigned
   Task: Set up CI pipeline
   Status: To Do
   Description: Set up CI pipeline for backend project

2. User confirms.

3. Similarity check: POST /api/tasks/similarity
   → { "title": "Set up CI pipeline", "project_id": 3, "top_k": 10 }
   → Results:
     - task_id: 101, "CI/CD setup", score: 0.91, status: "In progress"
     - task_id: 205, "Jenkins integration", score: 0.62, status: "New"

4. Score 0.91 ≥ 0.85 → duplicate detected.

5. Runs: comment-add --wp-id 101 --body "Duplicate request: 'Set up CI pipeline'. Original requester context: ..."
   → Comment added to #101.

6. Reports:
   🔍 Similarity search results:
     - #101 "CI/CD setup" — score: 0.91 (duplicate)
     - #205 "Jenkins integration" — score: 0.62 (distinct)

   ⚠ Duplicate detected: #101 "CI/CD setup" (score: 0.91, status: In progress)
   → Added comment to #101 instead of creating a new task.
```

**Example — no duplicates:**

```
User: Create a task "Design new logo" in project branding

Agent:
1. Invokes telegram-task-tracker → produces one in-memory row:

   👤 Unassigned 的任務：

   1.
   Date: TBD
   Assignee: Unassigned
   Task: Design new logo
   Status: To Do
   Description: Design new logo for branding project

2. User confirms.

3. Similarity check: POST /api/tasks/similarity
   → { "title": "Design new logo", "project_id": 7, "top_k": 10 }
   → Results: [] (empty)

4. No similar tasks found → safe to create.

5. Runs: wp-create --project branding --type Task --subject "Design new logo"
   → Created #301

6. Reports:
   🔍 No similar tasks found.
   ✅ Created #301 "Design new logo" in project branding.
```

### Task Update — Embedding Synchronization

When a work package's `subject` (title) or `description` is updated via `wp-update`, the corresponding embedding in the vector database will be automatically re-synced by the backend after the OpenProject webhook fires. The agent does not need to manually trigger embedding updates, but should be aware that:

- Similarity search results reflect the **latest synced** embeddings.
- There may be a brief delay between a `wp-update` and the embedding being refreshed.

### Closed / Deleted Task Exclusion

Tasks that are **closed** or **deleted** in OpenProject are automatically excluded from similarity search results by the backend. The agent should NOT filter results further — the API already handles this.

### Batch Work Package Creation — Assignee Validation

When asked to create multiple work packages with assignees, follow this procedure:

1. **Pre-validate users**: Before creating any work packages, run `user-list` to fetch all available users. Build a lookup of valid user names/IDs.
2. **Cross-check assignees**: Compare every requested assignee against the lookup. Split them into two sets: **valid** (exist in OpenProject) and **invalid** (not found).
3. **Create work packages**:
   - For work packages whose assignee is **valid** — create with `--assignee <id>` as normal.
   - For work packages whose assignee is **invalid** — create the work package **without** `--assignee` (leave unassigned).
4. **Report results**: After all work packages are created, output a summary:
   - List of successfully created work packages with their IDs and assigned users.
   - A section listing **users that need to be created**, including the names that were requested but not found. Ask the user to provide each missing user's email (and any other required info) so you can create them via `user-list` / invite flow.
   - A section listing **work package IDs that need manual assignee update** — the WP IDs that were created without an assignee because the user didn't exist. Once the missing users are created, these can be updated via `wp-update --id <id> --assignee <new-user-id>`.

**Example interaction:**

```
User: Create these tasks in project "backend":
  - "Set up CI" assigned to Alice
  - "Write docs" assigned to Bob
  - "Fix auth bug" assigned to Charlie

Agent:
1. Runs: user-list
   → Found: Alice (id=5), Bob (id=8). NOT found: Charlie.
2. Runs: wp-create --project backend --subject "Set up CI" --assignee 5
   → Created #101
3. Runs: wp-create --project backend --subject "Write docs" --assignee 8
   → Created #102
4. Runs: wp-create --project backend --subject "Fix auth bug"
   → Created #103 (no assignee)
5. Reports:
   ✅ Created work packages:
     - #101 "Set up CI" → assigned to Alice
     - #102 "Write docs" → assigned to Bob
     - #103 "Fix auth bug" → unassigned

   ⚠ Users not found — please provide info to create them:
     - Charlie (need: email, first name, last name)

   📌 After creating missing users, update these work packages:
     - wp-update --id 103 --assignee <charlie-user-id>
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
