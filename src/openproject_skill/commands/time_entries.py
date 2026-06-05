"""Time entry commands — time-list, time-create, time-update, time-delete."""

from __future__ import annotations

import json
import sys

import click

from openproject_skill.client import hal_link, op_fetch, parse_duration
from openproject_skill.config import get_config


@click.command("time-list")
@click.option("-p", "--project", default=None, help="Project identifier")
@click.option("--wp-id", default=None, help="Work package ID")
def time_list(project: str | None, wp_id: str | None) -> None:
    """List time entries."""
    cfg = get_config()
    filters: list[dict] = []
    if project:
        proj = op_fetch(f"/projects/{project}")
        filters.append({"project": {"operator": "=", "values": [str(proj["id"])]}})
    if wp_id:
        filters.append({"work_package": {"operator": "=", "values": [wp_id]}})

    filter_param = f"&filters={json.dumps(filters)}" if filters else ""
    resp = op_fetch(f'/time_entries?pageSize={cfg.max_results}{filter_param}&sortBy=[["spentOn","desc"]]')
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No time entries found.")
        return
    for te in elements:
        user = hal_link(te, "user")
        wp = hal_link(te, "workPackage")
        spent_on = te.get("spentOn", "?")
        hours = te.get("hours", "?")
        comment = (te.get("comment", {}).get("raw") or "")[:40]
        click.echo(f"  #{te['id']}  {spent_on}  {hours:<10}  {user:<20}  WP:{wp:<8}  {comment}")
    click.echo(f"\n{len(elements)} time entry(ies)")


@click.command("time-create")
@click.option("--wp-id", required=True, help="Work package ID")
@click.option("--hours", required=True, help="Hours (e.g. '2.5' or '2h30m')")
@click.option("--comment", default=None, help="Comment")
@click.option("--spent-on", default=None, help="Date (YYYY-MM-DD, default: today)")
@click.option("--activity-id", default=None, help="Activity type ID")
def time_create(wp_id: str, hours: str, comment: str | None, spent_on: str | None, activity_id: str | None) -> None:
    """Log time to a work package."""
    try:
        h = float(hours)
        total_min = int(h * 60)
        iso_hours = f"PT{total_min // 60}H{total_min % 60}M" if total_min % 60 else f"PT{total_min // 60}H"
    except ValueError:
        iso_hours = parse_duration(hours)

    payload: dict = {
        "hours": iso_hours,
        "_links": {"workPackage": {"href": f"/api/v3/work_packages/{wp_id}"}},
    }
    if spent_on:
        payload["spentOn"] = spent_on
    if comment:
        payload["comment"] = {"format": "plain", "raw": comment}
    if activity_id:
        payload["_links"]["activity"] = {"href": f"/api/v3/time_entries/activities/{activity_id}"}

    result = op_fetch("/time_entries", method="POST", json_body=payload)
    click.echo(f"Time logged: #{result['id']} — {result.get('hours', '?')}")


@click.command("time-update")
@click.option("--id", "te_id", required=True, help="Time entry ID")
@click.option("--hours", default=None, help="New hours")
@click.option("--comment", default=None, help="New comment")
@click.option("--spent-on", default=None, help="New date (YYYY-MM-DD)")
@click.option("--activity-id", default=None, help="New activity type ID")
def time_update(te_id: str, hours: str | None, comment: str | None, spent_on: str | None, activity_id: str | None) -> None:
    """Update a time entry."""
    payload: dict = {"_links": {}}
    if hours:
        try:
            h = float(hours)
            total_min = int(h * 60)
            payload["hours"] = f"PT{total_min // 60}H{total_min % 60}M" if total_min % 60 else f"PT{total_min // 60}H"
        except ValueError:
            payload["hours"] = parse_duration(hours)
    if comment:
        payload["comment"] = {"format": "plain", "raw": comment}
    if spent_on:
        payload["spentOn"] = spent_on
    if activity_id:
        payload["_links"]["activity"] = {"href": f"/api/v3/time_entries/activities/{activity_id}"}
    if not payload["_links"]:
        del payload["_links"]

    op_fetch(f"/time_entries/{te_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated time entry: #{te_id}")


@click.command("time-delete")
@click.option("--id", "te_id", required=True, help="Time entry ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def time_delete(te_id: str, confirm: bool) -> None:
    """Delete a time entry (requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/time_entries/{te_id}", method="DELETE")
    click.echo(f"Deleted time entry: #{te_id}")
