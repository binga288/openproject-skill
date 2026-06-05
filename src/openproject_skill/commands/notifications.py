"""Notification commands."""

from __future__ import annotations

import json
import sys

import click

from openproject_skill.client import hal_link, op_fetch
from openproject_skill.config import get_config


@click.command("notification-list")
@click.option("--unread", is_flag=True, help="Show only unread notifications")
@click.option("--reason", default=None, help="Filter by reason (assigned, commented, mentioned, watched, ...)")
@click.option("-p", "--project", default=None, help="Filter by project ID")
@click.option("--wp-id", default=None, help="Filter by work package ID")
def notification_list(unread: bool, reason: str | None, project: str | None, wp_id: str | None) -> None:
    """List notifications."""
    cfg = get_config()
    filters: list[dict] = []
    if unread:
        filters.append({"readIAN": {"operator": "=", "values": ["f"]}})
    if reason:
        filters.append({"reason": {"operator": "=", "values": [reason]}})
    if project:
        filters.append({"project": {"operator": "=", "values": [project]}})
    if wp_id:
        filters.append({"resourceId": {"operator": "=", "values": [wp_id]}})

    filter_param = f"&filters={json.dumps(filters)}" if filters else ""
    resp = op_fetch(f"/notifications?pageSize={cfg.max_results}{filter_param}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No notifications found.")
        return
    for n in elements:
        reason_val = n.get("reason", "?")
        subject = hal_link(n, "resource")
        read_status = " " if n.get("readIAN") else "*"
        date = (n.get("createdAt") or "")[:10]
        click.echo(f" {read_status} #{str(n['id']).ljust(6)}  {reason_val:<12}  {date}  {subject}")
    click.echo(f"\n{len(elements)} notification(s)")


@click.command("notification-read")
@click.option("--id", "nid", required=True, help="Notification ID")
def notification_read(nid: str) -> None:
    """Read notification details."""
    n = op_fetch(f"/notifications/{nid}")
    click.echo(f"Notification #{n['id']}")
    click.echo(f"   Reason:   {n.get('reason', '?')}")
    click.echo(f"   Read:     {n.get('readIAN', '?')}")
    click.echo(f"   Resource: {hal_link(n, 'resource')}")
    click.echo(f"   Project:  {hal_link(n, 'project')}")
    click.echo(f"   Actor:    {hal_link(n, 'actor')}")
    click.echo(f"   Created:  {(n.get('createdAt') or '?')[:10]}")


@click.command("notification-mark-read")
@click.option("--id", "nid", default=None, help="Notification ID")
@click.option("--all", "mark_all", is_flag=True, help="Mark all as read")
@click.option("-p", "--project", default=None, help="Filter by project (with --all)")
def notification_mark_read(nid: str | None, mark_all: bool, project: str | None) -> None:
    """Mark notification(s) as read."""
    if mark_all:
        filters: list[dict] = []
        if project:
            filters.append({"project": {"operator": "=", "values": [project]}})
        filter_param = f"?filters={json.dumps(filters)}" if filters else ""
        op_fetch(f"/notifications/read_ian{filter_param}", method="POST", json_body={})
        click.echo("All notifications marked as read.")
    elif nid:
        op_fetch(f"/notifications/{nid}/read_ian", method="POST", json_body={})
        click.echo(f"Notification #{nid} marked as read.")
    else:
        click.echo("ERROR: Provide --id or --all", err=True)
        sys.exit(1)


@click.command("notification-mark-unread")
@click.option("--id", "nid", default=None, help="Notification ID")
@click.option("--all", "mark_all", is_flag=True, help="Mark all as unread")
@click.option("-p", "--project", default=None, help="Filter by project (with --all)")
def notification_mark_unread(nid: str | None, mark_all: bool, project: str | None) -> None:
    """Mark notification(s) as unread."""
    if mark_all:
        filters: list[dict] = []
        if project:
            filters.append({"project": {"operator": "=", "values": [project]}})
        filter_param = f"?filters={json.dumps(filters)}" if filters else ""
        op_fetch(f"/notifications/unread_ian{filter_param}", method="POST", json_body={})
        click.echo("All notifications marked as unread.")
    elif nid:
        op_fetch(f"/notifications/{nid}/unread_ian", method="POST", json_body={})
        click.echo(f"Notification #{nid} marked as unread.")
    else:
        click.echo("ERROR: Provide --id or --all", err=True)
        sys.exit(1)
