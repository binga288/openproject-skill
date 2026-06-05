# OpenProject User ID Mapping (GameLab AI-Game)

## Current User Roster

| User ID | Login | Display Name | Email | Status |
|---------|-------|--------------|-------|--------|
| 4 | admin | OpenProject Admin | admin@example.net | active |
| 5 | Hank | Hank user | hank@example.com | invited |
| 6 | mac | Mac user | mac@example.com | active |
| 7 | binssin | Binssin user | binssin@example.com | active |
| 8 | howard | Howard user | howard@example.com | active |
| 9 | eric | Eric Yang | eric@example.com | active |
| 10 | hy | HY user | hy@example.com | active |
| 11 | nick | Nick user | nick@example.com | active |
| 12 | bob | Bob user | bob@example.com | active |
| 13 | akita | Akita Liu | akita@example.com | active |
| 14 | ethan | Ethan user | ethan@example.com | active |
| 15 | ann | Ann user | ann@example.com | active |
| 16 | Blue | Blue PM | blue@example.com | active |
| 17 | junyiwu | JUN YI WU | junyi.wu@gamelab.com | active |
| 18 | stevt | Steve Tan (Binga Tan) | steve.tan@gamelab.com | active |

## Telegram / Meeting Name → OpenProject Mapping

| Telegram / Meeting Name | OpenProject Name | User ID |
|------------------------|-----------------|---------|
| Binga Tan | Steve Tan (Binga Tan) | 18 |
| Eric Yang | Eric Yang | 9 |
| Akita Liu | Akita Liu | 13 |
| Mac | Mac user | 6 |
| HY / HYS | HY user | 10 |
| Bob | Bob user | 12 |
| Nick | Nick user | 11 |
| Ann | Ann user | 15 |
| Howard | Howard user | 8 |
| Binssin | Binssin user | 7 |
| Ethan | Ethan user | 14 |
| Jun Yi Wu / JUN YI WU | JUN YI WU | 17 |
| Blue PM | Blue PM | 16 |
| Steve | Unassigned | — |

**Name resolution priority**: Telegram/Meeting name → this table → `user-list` fallback. When resolving names, check this table first before running `user-list`.

## Projects

- `ai-game` — AI-Game (main project for all task operations)
- `your-scrum-project` — Scrum project
- `demo-project` — Demo project

## CLI Invocation (this environment)

On this host (WSL, GLIBC mismatch issue):
```
cd /tmp && uv venv myenv --python 3.12
uv run --python /tmp/myenv/bin/python \
  --with click --with httpx --with python-dotenv \
  python /root/.hermes/skills/openproject-skill/scripts/openproject.py <cmd>
```

On hosts where `.venv/bin/python` works:
```
/root/.hermes/skills/openproject-skill/.venv/bin/openproject <cmd>
```