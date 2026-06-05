# Cron Job IDs and Delivery Targets (GameLab)

## Active Cron Jobs

| Job ID | Name | Schedule | Deliver To | Notes |
|--------|------|----------|------------|-------|
| 1528b872a0a3 | 每日任務狀態回報 | 0 19 * * * (daily 7pm TPE) | `telegram:-1003495415430:4` (topic 4 Task Check) | Reports task status in Mode C format |

## Telegram Topic Delivery

Format: `telegram:<chat_id>:<thread_id>`

- `telegram:-1003495415430:4` = OpenProject 自動化測試 group, topic 4 (Task Check)
- `telegram:-1003495415430` (no thread) = group home
- `origin` = current conversation (used by default for cron)

When creating cron jobs that report to Telegram, prefer explicit `telegram:<chat_id>:<thread_id>` over `origin` to ensure delivery goes to the right topic.