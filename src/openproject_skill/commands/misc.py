"""Miscellaneous commands — config, render, posts, reminders, days, oauth,
help-texts, custom-fields/actions, capabilities, preferences, budgets,
meetings, portfolios, programs, placeholder-users, project-statuses,
project-phases.
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

import click
import httpx

from openproject_skill.client import check_file_size, hal_link, op_fetch, safe_path
from openproject_skill.config import get_config

# ── Configuration ────────────────────────────────────────────────────────────


@click.command("config-read")
def config_read() -> None:
    """View instance configuration."""
    c = op_fetch("/configuration")
    for k, v in c.items():
        if not k.startswith("_"):
            click.echo(f"  {k}: {v}")


@click.command("project-config-read")
@click.option("-p", "--project", default=None, help="Project identifier")
def project_config_read(project: str | None) -> None:
    """View project configuration."""
    cfg = get_config()
    project = project or cfg.default_project
    if not project:
        click.echo("ERROR: --project is required", err=True)
        sys.exit(1)
    c = op_fetch(f"/projects/{project}/settings")
    for k, v in c.items():
        if not k.startswith("_"):
            click.echo(f"  {k}: {v}")


# ── Render ───────────────────────────────────────────────────────────────────


@click.command("render-markdown")
@click.option("--text", required=True, help="Markdown text to render")
def render_markdown(text: str) -> None:
    """Render markdown to HTML."""
    result = op_fetch("/render/markdown", method="POST", json_body={"text": text})
    click.echo(result.get("html", result) if isinstance(result, dict) else result)


@click.command("render-plain")
@click.option("--text", required=True, help="Plain text to render")
def render_plain(text: str) -> None:
    """Render plain text to HTML."""
    result = op_fetch("/render/plain", method="POST", json_body={"text": text})
    click.echo(result.get("html", result) if isinstance(result, dict) else result)


# ── Posts (Forum) ────────────────────────────────────────────────────────────


@click.command("post-read")
@click.option("--id", "post_id", required=True, help="Post ID")
def post_read(post_id: str) -> None:
    """Read a forum post."""
    p = op_fetch(f"/posts/{post_id}")
    click.echo(f"Post #{p['id']}: {p.get('subject', '?')}")
    click.echo(f"   Author:  {hal_link(p, 'author')}")
    click.echo(f"   Created: {(p.get('createdAt') or '?')[:10]}")
    if p.get("description", {}).get("raw"):
        click.echo(f"\n{p['description']['raw']}")


@click.command("post-attachment-list")
@click.option("--id", "post_id", required=True, help="Post ID")
def post_attachment_list(post_id: str) -> None:
    """List attachments on a forum post."""
    resp = op_fetch(f"/posts/{post_id}/attachments")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No attachments found.")
        return
    for a in elements:
        click.echo(f"  #{a['id']}  {a['fileName']}")
    click.echo(f"\n{len(elements)} attachment(s)")


# ── Reminders ────────────────────────────────────────────────────────────────


@click.command("reminder-list")
def reminder_list() -> None:
    """List reminders."""
    resp = op_fetch("/reminders")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No reminders found.")
        return
    for r in elements:
        wp = hal_link(r, "workPackage")
        remind_at = r.get("remindAt", "?")
        note = (r.get("note") or "")[:40]
        click.echo(f"  #{r['id']}  WP:{wp}  {remind_at}  {note}")
    click.echo(f"\n{len(elements)} reminder(s)")


@click.command("reminder-create")
@click.option("--wp-id", required=True, help="Work package ID")
@click.option("--remind-at", required=True, help="ISO 8601 datetime (e.g. 2026-03-20T09:00:00Z)")
@click.option("--note", default=None, help="Reminder note")
def reminder_create(wp_id: str, remind_at: str, note: str | None) -> None:
    """Create a reminder."""
    payload: dict = {
        "remindAt": remind_at,
        "_links": {"workPackage": {"href": f"/api/v3/work_packages/{wp_id}"}},
    }
    if note:
        payload["note"] = note
    result = op_fetch("/reminders", method="POST", json_body=payload)
    click.echo(f"Created reminder: #{result['id']}")


@click.command("reminder-update")
@click.option("--id", "rem_id", required=True, help="Reminder ID")
@click.option("--remind-at", default=None, help="New ISO 8601 datetime")
@click.option("--note", default=None, help="New note")
def reminder_update(rem_id: str, remind_at: str | None, note: str | None) -> None:
    """Update a reminder."""
    payload: dict = {}
    if remind_at:
        payload["remindAt"] = remind_at
    if note is not None:
        payload["note"] = note
    op_fetch(f"/reminders/{rem_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated reminder: #{rem_id}")


@click.command("reminder-delete")
@click.option("--id", "rem_id", required=True, help="Reminder ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def reminder_delete(rem_id: str, confirm: bool) -> None:
    """Delete a reminder (requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/reminders/{rem_id}", method="DELETE")
    click.echo(f"Deleted reminder: #{rem_id}")


# ── Days ─────────────────────────────────────────────────────────────────────


@click.command("day-read")
@click.option("--date", required=True, help="Date (YYYY-MM-DD)")
def day_read(date: str) -> None:
    """Check if a date is a working day."""
    d = op_fetch(f"/days/{date}")
    working = "Working day" if d.get("working") else "Non-working day"
    click.echo(f"{date}: {working}")


@click.command("days-list")
@click.option("--from", "from_date", default=None, help="Start date (YYYY-MM-DD)")
@click.option("--to", "to_date", default=None, help="End date (YYYY-MM-DD)")
def days_list(from_date: str | None, to_date: str | None) -> None:
    """List days in a date range."""
    params = []
    if from_date:
        params.append(f"from={from_date}")
    if to_date:
        params.append(f"to={to_date}")
    qs = "&".join(params)
    resp = op_fetch(f"/days?{qs}" if qs else "/days")
    elements = resp.get("_embedded", {}).get("elements", [])
    for d in elements:
        w = "W" if d.get("working") else "-"
        click.echo(f"  {d.get('date', '?')}  {w}  {d.get('name', '')}")
    click.echo(f"\n{len(elements)} day(s)")


@click.command("non-working-days-list")
def non_working_days_list() -> None:
    """List all non-working days (holidays)."""
    resp = op_fetch("/days/non_working")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No non-working days defined.")
        return
    for d in elements:
        click.echo(f"  {d.get('date', '?')}  {d.get('name', '')}")
    click.echo(f"\n{len(elements)} non-working day(s)")


@click.command("non-working-day-read")
@click.option("--date", required=True, help="Date (YYYY-MM-DD)")
def non_working_day_read(date: str) -> None:
    """View a non-working day."""
    d = op_fetch(f"/days/non_working/{date}")
    click.echo(f"{d.get('date', '?')}: {d.get('name', '?')}")


@click.command("week-days-list")
def week_days_list() -> None:
    """List week day configuration."""
    resp = op_fetch("/days/week")
    elements = resp.get("_embedded", {}).get("elements", [])
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for d in elements:
        day_num = d.get("day", 0)
        name = day_names[day_num - 1] if 1 <= day_num <= 7 else str(day_num)
        working = "Working" if d.get("working") else "Non-working"
        click.echo(f"  {name} ({day_num}): {working}")


@click.command("week-day-read")
@click.option("--day", required=True, help="Day number (1=Monday, 7=Sunday)")
def week_day_read(day: str) -> None:
    """View a week day configuration."""
    d = op_fetch(f"/days/week/{day}")
    working = "Working" if d.get("working") else "Non-working"
    click.echo(f"Day {d.get('day', '?')}: {working}")


# ── Project Statuses ─────────────────────────────────────────────────────────


@click.command("project-status-read")
@click.option("--id", "status_id", required=True, help="Project status ID (on_track, at_risk, off_track)")
def project_status_read(status_id: str) -> None:
    """Read a project status."""
    s = op_fetch(f"/project_statuses/{status_id}")
    click.echo(f"Project Status: {s.get('name', '?')}")
    if s.get("explanation"):
        click.echo(f"   Explanation: {s['explanation']}")


# ── Project Phases (Enterprise) ──────────────────────────────────────────────


@click.command("project-phase-definition-list")
def project_phase_definition_list() -> None:
    """List project phase definitions (Enterprise)."""
    resp = op_fetch("/project_phase_definitions")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No phase definitions found.")
        return
    for pd in elements:
        click.echo(f"  #{pd['id']}  {pd.get('name', '?')}")
    click.echo(f"\n{len(elements)} definition(s)")


@click.command("project-phase-definition-read")
@click.option("--id", "pd_id", required=True, help="Phase definition ID")
def project_phase_definition_read(pd_id: str) -> None:
    """Read a project phase definition (Enterprise)."""
    pd = op_fetch(f"/project_phase_definitions/{pd_id}")
    click.echo(f"Phase Definition #{pd['id']}: {pd.get('name', '?')}")


@click.command("project-phase-read")
@click.option("--id", "phase_id", required=True, help="Project phase ID")
def project_phase_read(phase_id: str) -> None:
    """Read a project phase (Enterprise)."""
    ph = op_fetch(f"/project_phases/{phase_id}")
    click.echo(f"Project Phase #{ph['id']}")
    click.echo(f"   Definition: {hal_link(ph, 'phaseDefinition')}")
    click.echo(f"   Project:    {hal_link(ph, 'project')}")


# ── Portfolios (Enterprise) ─────────────────────────────────────────────────


@click.command("portfolio-list")
def portfolio_list() -> None:
    """List portfolios (Enterprise)."""
    resp = op_fetch("/portfolios")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No portfolios found.")
        return
    for p in elements:
        click.echo(f"  #{p['id']}  {p.get('name', '?')}")
    click.echo(f"\n{len(elements)} portfolio(s)")


@click.command("portfolio-read")
@click.option("--id", "port_id", required=True, help="Portfolio ID")
def portfolio_read(port_id: str) -> None:
    """Read a portfolio (Enterprise)."""
    p = op_fetch(f"/portfolios/{port_id}")
    click.echo(f"Portfolio #{p['id']}: {p.get('name', '?')}")


@click.command("portfolio-update")
@click.option("--id", "port_id", required=True, help="Portfolio ID")
@click.option("-n", "--name", default=None, help="New name")
def portfolio_update(port_id: str, name: str | None) -> None:
    """Update a portfolio (Enterprise)."""
    payload: dict = {}
    if name:
        payload["name"] = name
    op_fetch(f"/portfolios/{port_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated portfolio: #{port_id}")


@click.command("portfolio-delete")
@click.option("--id", "port_id", required=True, help="Portfolio ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def portfolio_delete(port_id: str, confirm: bool) -> None:
    """Delete a portfolio (Enterprise, requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/portfolios/{port_id}", method="DELETE")
    click.echo(f"Deleted portfolio: #{port_id}")


# ── Programs (Enterprise) ───────────────────────────────────────────────────


@click.command("program-list")
def program_list() -> None:
    """List programs (Enterprise)."""
    resp = op_fetch("/programs")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No programs found.")
        return
    for p in elements:
        click.echo(f"  #{p['id']}  {p.get('name', '?')}")
    click.echo(f"\n{len(elements)} program(s)")


@click.command("program-read")
@click.option("--id", "prog_id", required=True, help="Program ID")
def program_read(prog_id: str) -> None:
    """Read a program (Enterprise)."""
    p = op_fetch(f"/programs/{prog_id}")
    click.echo(f"Program #{p['id']}: {p.get('name', '?')}")


@click.command("program-update")
@click.option("--id", "prog_id", required=True, help="Program ID")
@click.option("-n", "--name", default=None, help="New name")
@click.option("-d", "--description", default=None, help="New description")
def program_update(prog_id: str, name: str | None, description: str | None) -> None:
    """Update a program (Enterprise)."""
    payload: dict = {}
    if name:
        payload["name"] = name
    if description:
        payload["description"] = {"format": "markdown", "raw": description}
    op_fetch(f"/programs/{prog_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated program: #{prog_id}")


@click.command("program-delete")
@click.option("--id", "prog_id", required=True, help="Program ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def program_delete(prog_id: str, confirm: bool) -> None:
    """Delete a program (Enterprise, requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/programs/{prog_id}", method="DELETE")
    click.echo(f"Deleted program: #{prog_id}")


# ── Placeholder Users (Enterprise) ──────────────────────────────────────────


@click.command("placeholder-user-list")
def placeholder_user_list() -> None:
    """List placeholder users (Enterprise)."""
    resp = op_fetch("/placeholder_users")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No placeholder users found.")
        return
    for u in elements:
        click.echo(f"  #{str(u['id']).ljust(6)}  {u.get('name', '?')}")
    click.echo(f"\n{len(elements)} placeholder user(s)")


@click.command("placeholder-user-read")
@click.option("--id", "pu_id", required=True, help="Placeholder user ID")
def placeholder_user_read(pu_id: str) -> None:
    """Read a placeholder user (Enterprise)."""
    u = op_fetch(f"/placeholder_users/{pu_id}")
    click.echo(f"Placeholder User #{u['id']}: {u.get('name', '?')}")


@click.command("placeholder-user-create")
@click.option("-n", "--name", required=True, help="Placeholder name")
def placeholder_user_create(name: str) -> None:
    """Create a placeholder user (Enterprise)."""
    result = op_fetch("/placeholder_users", method="POST", json_body={"name": name})
    click.echo(f"Created placeholder user: #{result['id']} — {result.get('name', '?')}")


@click.command("placeholder-user-update")
@click.option("--id", "pu_id", required=True, help="Placeholder user ID")
@click.option("-n", "--name", default=None, help="New name")
def placeholder_user_update(pu_id: str, name: str | None) -> None:
    """Update a placeholder user (Enterprise)."""
    payload: dict = {}
    if name:
        payload["name"] = name
    op_fetch(f"/placeholder_users/{pu_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated placeholder user: #{pu_id}")


@click.command("placeholder-user-delete")
@click.option("--id", "pu_id", required=True, help="Placeholder user ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def placeholder_user_delete(pu_id: str, confirm: bool) -> None:
    """Delete a placeholder user (Enterprise, requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/placeholder_users/{pu_id}", method="DELETE")
    click.echo(f"Deleted placeholder user: #{pu_id}")


# ── Budgets (Enterprise) ────────────────────────────────────────────────────


@click.command("budget-list")
@click.option("-p", "--project", default=None, help="Project identifier")
def budget_list(project: str | None) -> None:
    """List project budgets (Enterprise)."""
    cfg = get_config()
    project = project or cfg.default_project
    if not project:
        click.echo("ERROR: --project is required", err=True)
        sys.exit(1)
    resp = op_fetch(f"/projects/{project}/budgets?pageSize={cfg.max_results}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No budgets found.")
        return
    for b in elements:
        click.echo(f"  #{b['id']}  {b.get('subject', '?')}")
    click.echo(f"\n{len(elements)} budget(s)")


@click.command("budget-read")
@click.option("--id", "budget_id", required=True, help="Budget ID")
def budget_read(budget_id: str) -> None:
    """Read budget details (Enterprise)."""
    b = op_fetch(f"/budgets/{budget_id}")
    click.echo(f"Budget #{b['id']}: {b.get('subject', '?')}")
    click.echo(f"   Project: {hal_link(b, 'project')}")


# ── Meetings (Enterprise) ───────────────────────────────────────────────────


@click.command("meeting-read")
@click.option("--id", "meeting_id", required=True, help="Meeting ID")
def meeting_read(meeting_id: str) -> None:
    """Read a meeting (Enterprise)."""
    m = op_fetch(f"/meetings/{meeting_id}")
    click.echo(f"Meeting #{m['id']}: {m.get('title', '?')}")
    click.echo(f"   Start: {m.get('startTime', '?')}")
    click.echo(f"   End:   {m.get('endTime', '?')}")


@click.command("meeting-attachment-list")
@click.option("--id", "meeting_id", required=True, help="Meeting ID")
def meeting_attachment_list(meeting_id: str) -> None:
    """List meeting attachments (Enterprise)."""
    resp = op_fetch(f"/meetings/{meeting_id}/attachments")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No attachments found.")
        return
    for a in elements:
        click.echo(f"  #{a['id']}  {a['fileName']}")
    click.echo(f"\n{len(elements)} attachment(s)")


@click.command("meeting-attachment-add")
@click.option("--id", "meeting_id", required=True, help="Meeting ID")
@click.option("-f", "--file", "file_path", required=True, help="Local file path")
def meeting_attachment_add(meeting_id: str, file_path: str) -> None:
    """Upload attachment to a meeting (Enterprise)."""
    safe_path(file_path)
    resolved = Path(file_path).resolve()
    check_file_size(str(resolved))

    cfg = get_config()
    token = base64.b64encode(f"apikey:{cfg.api_token}".encode()).decode()
    url = f"{cfg.base_url}/meetings/{meeting_id}/attachments"

    with httpx.Client(timeout=120) as client:
        resp = client.post(
            url,
            headers={"Authorization": f"Basic {token}"},
            files={"file": (resolved.name, resolved.read_bytes(), "application/octet-stream")},
            data={"metadata": '{"fileName":"' + resolved.name + '"}'},
        )
    if not resp.is_success:
        click.echo(f"ERROR ({resp.status_code}): {resp.text}", err=True)
        sys.exit(1)
    result = resp.json()
    click.echo(f"Uploaded: #{result['id']} — {result['fileName']}")


# ── OAuth ────────────────────────────────────────────────────────────────────


@click.command("oauth-app-read")
@click.option("--id", "app_id", required=True, help="OAuth application ID")
def oauth_app_read(app_id: str) -> None:
    """Read an OAuth application."""
    a = op_fetch(f"/oauth_applications/{app_id}")
    click.echo(f"OAuth App #{a['id']}: {a.get('name', '?')}")
    click.echo(f"   Client ID:    {a.get('clientId', '?')}")
    click.echo(f"   Redirect URI: {a.get('redirectUri', '?')}")


@click.command("oauth-credentials-read")
@click.option("--id", "cred_id", required=True, help="OAuth client credentials ID")
def oauth_credentials_read(cred_id: str) -> None:
    """Read OAuth client credentials."""
    c = op_fetch(f"/oauth_client_credentials/{cred_id}")
    click.echo(f"OAuth Credentials #{c['id']}")
    for k, v in c.items():
        if not k.startswith("_"):
            click.echo(f"  {k}: {v}")


# ── Help Texts ───────────────────────────────────────────────────────────────


@click.command("help-text-list")
def help_text_list() -> None:
    """List attribute help texts."""
    resp = op_fetch("/help_texts")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No help texts found.")
        return
    for h in elements:
        click.echo(f"  #{h['id']}  {h.get('attribute', '?')}")
    click.echo(f"\n{len(elements)} help text(s)")


@click.command("help-text-read")
@click.option("--id", "ht_id", required=True, help="Help text ID")
def help_text_read(ht_id: str) -> None:
    """Read a help text."""
    h = op_fetch(f"/help_texts/{ht_id}")
    click.echo(f"Help Text #{h['id']}")
    click.echo(f"   Attribute: {h.get('attribute', '?')}")
    if h.get("helpText", {}).get("raw"):
        click.echo(f"\n{h['helpText']['raw']}")


# ── Custom Fields & Options ─────────────────────────────────────────────────


@click.command("custom-field-items")
@click.option("--id", "cf_id", required=True, help="Custom field ID")
def custom_field_items(cf_id: str) -> None:
    """List items for a hierarchical custom field."""
    resp = op_fetch(f"/custom_fields/{cf_id}/items")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No items found.")
        return
    for item in elements:
        click.echo(f"  #{item['id']}  {item.get('value', '?')}")
    click.echo(f"\n{len(elements)} item(s)")


@click.command("custom-field-item-read")
@click.option("--id", "item_id", required=True, help="Custom field item ID")
def custom_field_item_read(item_id: str) -> None:
    """Read a custom field item."""
    item = op_fetch(f"/custom_field_items/{item_id}")
    click.echo(f"Item #{item['id']}: {item.get('value', '?')}")


@click.command("custom-field-item-branch")
@click.option("--id", "item_id", required=True, help="Custom field item ID")
def custom_field_item_branch(item_id: str) -> None:
    """Get a custom field item branch (ancestors)."""
    resp = op_fetch(f"/custom_field_items/{item_id}/branch")
    elements = resp.get("_embedded", {}).get("elements", [])
    for item in elements:
        click.echo(f"  #{item['id']}  {item.get('value', '?')}")


@click.command("custom-option-read")
@click.option("--id", "opt_id", required=True, help="Custom option ID")
def custom_option_read(opt_id: str) -> None:
    """Read a custom option value."""
    o = op_fetch(f"/custom_options/{opt_id}")
    click.echo(f"Custom Option #{o['id']}: {o.get('value', '?')}")


# ── Custom Actions ──────────────────────────────────────────────────────────


@click.command("custom-action-read")
@click.option("--id", "ca_id", required=True, help="Custom action ID")
def custom_action_read(ca_id: str) -> None:
    """Read a custom action."""
    a = op_fetch(f"/custom_actions/{ca_id}")
    click.echo(f"Custom Action #{a['id']}: {a.get('name', '?')}")
    if a.get("description"):
        click.echo(f"   Description: {a['description']}")


@click.command("custom-action-execute")
@click.option("--id", "ca_id", required=True, help="Custom action ID")
@click.option("--wp-id", required=True, help="Work package ID")
def custom_action_execute(ca_id: str, wp_id: str) -> None:
    """Execute a custom action on a work package."""
    wp = op_fetch(f"/work_packages/{wp_id}")
    payload = {
        "lockVersion": wp["lockVersion"],
        "_links": {"workPackage": {"href": f"/api/v3/work_packages/{wp_id}"}},
    }
    op_fetch(f"/custom_actions/{ca_id}/execute", method="POST", json_body=payload)
    click.echo(f"Executed custom action #{ca_id} on WP #{wp_id}")


# ── Capabilities & Actions ──────────────────────────────────────────────────


@click.command("capability-list")
@click.option("--principal", default=None, help='Principal filter ("me" or user ID)')
def capability_list(principal: str | None) -> None:
    """List capabilities."""
    cfg = get_config()
    filters: list[dict] = []
    if principal:
        filters.append({"principal": {"operator": "=", "values": [principal]}})
    filter_param = f"&filters={json.dumps(filters)}" if filters else ""
    resp = op_fetch(f"/capabilities?pageSize={cfg.max_results}{filter_param}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No capabilities found.")
        return
    for c in elements:
        click.echo(f"  #{c['id']}  {hal_link(c, 'action')}  {hal_link(c, 'context')}")
    click.echo(f"\n{len(elements)} capability(ies)")


@click.command("capability-global")
def capability_global() -> None:
    """List global capabilities."""
    resp = op_fetch("/capabilities/contexts/global")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No global capabilities found.")
        return
    for c in elements:
        click.echo(f"  #{c['id']}  {hal_link(c, 'action')}")
    click.echo(f"\n{len(elements)} global capability(ies)")


@click.command("action-list")
def action_list() -> None:
    """List available actions."""
    resp = op_fetch("/actions")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No actions found.")
        return
    for a in elements:
        click.echo(f"  {a['id']}")
    click.echo(f"\n{len(elements)} action(s)")


@click.command("action-read")
@click.option("--id", "action_id", required=True, help="Action ID (e.g. work_packages/create)")
def action_read(action_id: str) -> None:
    """Read action details."""
    a = op_fetch(f"/actions/{action_id}")
    click.echo(f"Action: {a['id']}")


# ── My Preferences ──────────────────────────────────────────────────────────


@click.command("my-preferences-read")
def my_preferences_read() -> None:
    """Read personal preferences."""
    p = op_fetch("/my_preferences")
    for k, v in p.items():
        if not k.startswith("_"):
            click.echo(f"  {k}: {v}")


@click.command("my-preferences-update")
@click.option("--time-zone", default=None, help="Time zone (e.g. Europe/Brussels)")
@click.option("--comment-order", default=None, help="Comment sort order (asc/desc)")
def my_preferences_update(time_zone: str | None, comment_order: str | None) -> None:
    """Update personal preferences."""
    payload: dict = {}
    if time_zone:
        payload["timeZone"] = time_zone
    if comment_order:
        payload["commentSortDescending"] = comment_order.lower() == "desc"
    op_fetch("/my_preferences", method="PATCH", json_body=payload)
    click.echo("Preferences updated.")
