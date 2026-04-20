"""Work Package commands — wp-list, wp-create, wp-read, wp-update, wp-delete.

Fully supports assignee, responsible, estimatedTime, remainingTime,
startDate, dueDate, duration, version, category, and percentageDone.
"""

from __future__ import annotations

import json
import sys

import click

from openproject_skill.client import (
    OpenProjectError,
    hal_id,
    hal_link,
    op_fetch,
    parse_duration,
    resolve_category_href,
    resolve_open_status_ids,
    resolve_priority_href,
    resolve_status_href,
    resolve_type_href,
    resolve_user_href,
    resolve_user_id,
    resolve_version_href,
)
from openproject_skill.config import get_config


def _serialize_wp_full(wp: dict) -> dict:
    """Serialize a WP dict into the contract required by telegram-task-tracker."""
    return {
        "id": wp["id"],
        "type": hal_link(wp, "type"),
        "subject": wp.get("subject", ""),
        "status": hal_link(wp, "status"),
        "priority": hal_link(wp, "priority"),
        "assignee": hal_link(wp, "assignee") if hal_id(wp, "assignee") else "Unassigned",
        "responsible": hal_link(wp, "responsible") if hal_id(wp, "responsible") else None,
        "updatedAt": (wp.get("updatedAt") or "")[:10] or None,
        "createdAt": (wp.get("createdAt") or "")[:10] or None,
        "startDate": wp.get("startDate"),
        "dueDate": wp.get("dueDate"),
        "description": (wp.get("description") or {}).get("raw", "") or "",
        "percentageDone": wp.get("percentageDone"),
        "estimatedTime": wp.get("estimatedTime"),
        "version": hal_link(wp, "version") if hal_id(wp, "version") else None,
        "category": hal_link(wp, "category") if hal_id(wp, "category") else None,
    }


@click.command("wp-list")
@click.option("-p", "--project", default=None, help="Project identifier")
@click.option(
    "-s",
    "--status",
    default=None,
    help="Filter by status name, or 'open'/'closed'/'rejected' aliases",
)
@click.option(
    "-a",
    "--assignee",
    default=None,
    help='Filter by assignee ("me", numeric user ID, or username)',
)
@click.option("-t", "--type", "wp_type", default=None, help="Filter by type name")
@click.option(
    "-f",
    "--full",
    is_flag=True,
    default=False,
    help="Emit full structured JSON for every WP (contract for downstream agents).",
)
def wp_list(
    project: str | None,
    status: str | None,
    assignee: str | None,
    wp_type: str | None,
    full: bool,
) -> None:
    """List work packages."""
    cfg = get_config()
    project = project or cfg.default_project
    filters: list[dict] = []

    if project:
        proj = op_fetch(f"/projects/{project}")
        filters.append({"project": {"operator": "=", "values": [str(proj["id"])]}})
    if status:
        key = status.lower()
        if key == "open":
            ids = resolve_open_status_ids()
            if ids:
                filters.append({"status": {"operator": "=", "values": ids}})
        elif key in ("closed", "rejected"):
            href = resolve_status_href(key.capitalize())
            if href:
                sid = href.rsplit("/", 1)[-1]
                filters.append({"status": {"operator": "=", "values": [sid]}})
        else:
            href = resolve_status_href(status)
            if href:
                sid = href.rsplit("/", 1)[-1]
                filters.append({"status": {"operator": "=", "values": [sid]}})
    if assignee:
        if assignee.lower() == "me":
            val = "me"
        elif assignee.isdigit():
            val = assignee
        else:
            val = resolve_user_id(assignee)
        filters.append({"assignee": {"operator": "=", "values": [val]}})
    if wp_type:
        filters.append({"type": {"operator": "=", "values": [wp_type]}})

    filter_param = f"&filters={json.dumps(filters)}" if filters else ""
    resp = op_fetch(f'/work_packages?pageSize={cfg.max_results}{filter_param}&sortBy=[["updatedAt","desc"]]')

    elements = resp.get("_embedded", {}).get("elements", [])

    if full:
        rows = [_serialize_wp_full(wp) for wp in elements]
        click.echo(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    if not elements:
        click.echo("No work packages found.")
        return

    click.echo("  ID          Type        Status      Priority    Assignee      Updated     Subject     Description")
    for wp in elements:
        st = hal_link(wp, "status")
        pri = hal_link(wp, "priority")
        asgn = hal_link(wp, "assignee")
        tp = hal_link(wp, "type")
        updated = (wp.get("updatedAt") or "")[:10]
        description = wp.get("description", {}).get("raw", "-").strip()[:100] + "..."

        asgn_display = asgn if asgn != "?" else "Unassigned"
        click.echo(
            f"  #{str(wp['id']).ljust(6)}  {tp:<10}  {st:<14}  {pri:<8}  "
            f"{asgn_display:<20}  {updated}  {wp['subject']}  {description}"
        )
    click.echo(f"\n{len(elements)} of {resp.get('total', '?')} work packages")


@click.command("wp-create")
@click.option("-p", "--project", default=None, help="Project identifier")
@click.option("-s", "--subject", required=True, help="Work package subject")
@click.option("-d", "--description", default=None, help="Description (markdown)")
@click.option("-t", "--type", "wp_type", default=None, help="Type (Task, Bug, Feature...)")
@click.option("--priority", default=None, help="Priority name")
@click.option("--status", default=None, help="Status name")
@click.option("--assignee", default=None, help="Assignee user ID or 'me'")
@click.option("--responsible", default=None, help="Responsible user ID or 'me'")
@click.option("--estimated-time", default=None, help="Estimated time, e.g. '8h', '2d', 'PT8H'")
@click.option("--start-date", default=None, help="Start date (YYYY-MM-DD)")
@click.option("--due-date", default=None, help="Due date (YYYY-MM-DD)")
@click.option("--duration", default=None, help="Duration, e.g. '3d', 'P3D'")
@click.option("--version", default=None, help="Version/milestone name or ID")
@click.option("--category", default=None, help="Category name or ID")
def wp_create(
    project: str | None,
    subject: str,
    description: str | None,
    wp_type: str | None,
    priority: str | None,
    status: str | None,
    assignee: str | None,
    responsible: str | None,
    estimated_time: str | None,
    start_date: str | None,
    due_date: str | None,
    duration: str | None,
    version: str | None,
    category: str | None,
) -> None:
    """Create a work package with full field support."""
    cfg = get_config()
    project = project or cfg.default_project
    if not project:
        click.echo("ERROR: --project is required (or set OP_DEFAULT_PROJECT)", err=True)
        sys.exit(1)

    payload: dict = {"subject": subject, "_links": {}}

    if description:
        payload["description"] = {"format": "markdown", "raw": description}
    if start_date:
        payload["startDate"] = start_date
    if due_date:
        payload["dueDate"] = due_date
    if estimated_time:
        payload["estimatedTime"] = parse_duration(estimated_time)
    if duration:
        payload["duration"] = parse_duration(duration)

    # --- _links resolution ---
    if wp_type:
        href = resolve_type_href(project, wp_type)
        if href:
            payload["_links"]["type"] = {"href": href}
    if priority:
        href = resolve_priority_href(priority)
        if href:
            payload["_links"]["priority"] = {"href": href}
    if status:
        href = resolve_status_href(status)
        if href:
            payload["_links"]["status"] = {"href": href}
    if assignee:
        href = resolve_user_href(assignee)
        payload["_links"]["assignee"] = {"href": href}
    if responsible:
        href = resolve_user_href(responsible)
        payload["_links"]["responsible"] = {"href": href}
    if version:
        href = resolve_version_href(project, version)
        if href:
            payload["_links"]["version"] = {"href": href}
    if category:
        href = resolve_category_href(project, category)
        if href:
            payload["_links"]["category"] = {"href": href}

    if not payload["_links"]:
        del payload["_links"]

    result = op_fetch(f"/projects/{project}/work_packages", method="POST", json_body=payload)
    click.echo(f"Created: #{result['id']} — {result['subject']}")
    click.echo(f"   URL: {cfg.host}/work_packages/{result['id']}")


@click.command("wp-read")
@click.option("--id", "wp_id", required=True, help="Work package ID")
def wp_read(wp_id: str) -> None:
    """Read work package details (full field display)."""
    cfg = get_config()
    wp = op_fetch(f"/work_packages/{wp_id}")

    click.echo(f"#{wp['id']}: {wp['subject']}")
    click.echo(f"   Type:            {hal_link(wp, 'type')}")
    click.echo(f"   Status:          {hal_link(wp, 'status')}")
    click.echo(f"   Priority:        {hal_link(wp, 'priority')}")
    click.echo(f"   Assignee:        {hal_link(wp, 'assignee')}")
    click.echo(f"   Responsible:     {hal_link(wp, 'responsible')}")
    click.echo(f"   Author:          {hal_link(wp, 'author')}")
    click.echo(f"   Project:         {hal_link(wp, 'project')}")
    click.echo(f"   Version:         {hal_link(wp, 'version')}")
    click.echo(f"   Category:        {hal_link(wp, 'category')}")
    click.echo(f"   Start date:      {wp.get('startDate') or '?'}")
    click.echo(f"   Due date:        {wp.get('dueDate') or '?'}")
    click.echo(f"   Duration:        {wp.get('duration') or '?'}")
    click.echo(f"   Estimated time:  {wp.get('estimatedTime') or '?'}")
    click.echo(f"   Remaining time:  {wp.get('remainingTime') or '?'}")
    click.echo(f"   Spent time:      {wp.get('spentTime') or '?'}")
    click.echo(f"   % Complete:      {wp.get('percentageDone', '?')}%")

    derived_est = wp.get("derivedEstimatedTime")
    derived_pct = wp.get("derivedPercentageDone")
    if derived_est or derived_pct is not None:
        click.echo(f"   Derived est.:    {derived_est or '?'}")
        click.echo(f"   Derived % done:  {derived_pct if derived_pct is not None else '?'}%")

    click.echo(f"   Created:         {(wp.get('createdAt') or '?')[:10]}")
    click.echo(f"   Updated:         {(wp.get('updatedAt') or '?')[:10]}")
    click.echo(f"   URL:             {cfg.host}/work_packages/{wp['id']}")

    if wp.get("description", {}).get("raw"):
        click.echo(f"\nDescription:\n{wp['description']['raw']}")


@click.command("wp-update")
@click.option("--id", "wp_id", required=True, help="Work package ID")
@click.option("-s", "--subject", default=None, help="New subject")
@click.option("-d", "--description", default=None, help="New description")
@click.option("--status", default=None, help="New status name")
@click.option("--priority", default=None, help="New priority name")
@click.option("-t", "--type", "wp_type", default=None, help="New type name")
@click.option("--percent-done", default=None, type=int, help="Percentage done (0-100)")
@click.option("--assignee", default=None, help="Assignee user ID, 'me', or 'none' to unassign")
@click.option("--responsible", default=None, help="Responsible user ID, 'me', or 'none'")
@click.option("--estimated-time", default=None, help="Estimated time, e.g. '8h', 'PT8H'")
@click.option("--remaining-time", default=None, help="Remaining time, e.g. '4h', 'PT4H'")
@click.option("--start-date", default=None, help="Start date (YYYY-MM-DD) or 'none'")
@click.option("--due-date", default=None, help="Due date (YYYY-MM-DD) or 'none'")
@click.option("--duration", default=None, help="Duration, e.g. '3d', 'P3D'")
@click.option("--version", default=None, help="Version name/ID or 'none'")
@click.option("--category", default=None, help="Category name/ID or 'none'")
@click.option("--notify/--no-notify", default=True, help="Send notifications (default: yes)")
def wp_update(
    wp_id: str,
    subject: str | None,
    description: str | None,
    status: str | None,
    priority: str | None,
    wp_type: str | None,
    percent_done: int | None,
    assignee: str | None,
    responsible: str | None,
    estimated_time: str | None,
    remaining_time: str | None,
    start_date: str | None,
    due_date: str | None,
    duration: str | None,
    version: str | None,
    category: str | None,
    notify: bool,
) -> None:
    """Update a work package with full field support."""
    current = op_fetch(f"/work_packages/{wp_id}")
    payload: dict = {"lockVersion": current["lockVersion"], "_links": {}}

    if subject:
        payload["subject"] = subject
    if description:
        payload["description"] = {"format": "markdown", "raw": description}
    if percent_done is not None:
        payload["percentageDone"] = percent_done

    # Date fields — 'none' clears the value
    if start_date is not None:
        payload["startDate"] = None if start_date.lower() == "none" else start_date
    if due_date is not None:
        payload["dueDate"] = None if due_date.lower() == "none" else due_date
    if estimated_time is not None:
        payload["estimatedTime"] = parse_duration(estimated_time)
    if remaining_time is not None:
        payload["remainingTime"] = parse_duration(remaining_time)
    if duration is not None:
        payload["duration"] = parse_duration(duration)

    # --- _links ---
    if status:
        href = resolve_status_href(status)
        if href:
            payload["_links"]["status"] = {"href": href}
    if priority:
        href = resolve_priority_href(priority)
        if href:
            payload["_links"]["priority"] = {"href": href}
    if wp_type:
        project_id = hal_id(current, "project")
        if project_id:
            href = resolve_type_href(project_id, wp_type)
            if href:
                payload["_links"]["type"] = {"href": href}

    if assignee is not None:
        if assignee.lower() == "none":
            payload["_links"]["assignee"] = {"href": None}
        else:
            payload["_links"]["assignee"] = {"href": resolve_user_href(assignee)}
    if responsible is not None:
        if responsible.lower() == "none":
            payload["_links"]["responsible"] = {"href": None}
        else:
            payload["_links"]["responsible"] = {"href": resolve_user_href(responsible)}
    if version is not None:
        if version.lower() == "none":
            payload["_links"]["version"] = {"href": None}
        else:
            project_id = hal_id(current, "project")
            if project_id:
                href = resolve_version_href(project_id, version)
                if href:
                    payload["_links"]["version"] = {"href": href}
    if category is not None:
        if category.lower() == "none":
            payload["_links"]["category"] = {"href": None}
        else:
            project_id = hal_id(current, "project")
            if project_id:
                href = resolve_category_href(project_id, category)
                if href:
                    payload["_links"]["category"] = {"href": href}

    if not payload["_links"]:
        del payload["_links"]

    notify_param = "" if notify else "?notify=false"
    op_fetch(f"/work_packages/{wp_id}{notify_param}", method="PATCH", json_body=payload)
    click.echo(f"Updated: #{wp_id}")


@click.command("wp-delete")
@click.option("--id", "wp_id", required=True, help="Work package ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def wp_delete(wp_id: str, confirm: bool) -> None:
    """Delete a work package (requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        click.echo("Usage: openproject wp-delete --id 42 --confirm", err=True)
        sys.exit(1)

    op_fetch(f"/work_packages/{wp_id}", method="DELETE")
    click.echo(f"Deleted: #{wp_id}")
