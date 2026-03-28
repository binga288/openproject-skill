"""Group commands — group-list, group-read, group-create, group-update, group-delete."""

from __future__ import annotations

import sys

import click

from openproject_skill.client import op_fetch


@click.command("group-list")
def group_list() -> None:
    """List groups."""
    resp = op_fetch("/groups")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No groups found.")
        return
    for g in elements:
        click.echo(f"  #{str(g['id']).ljust(6)}  {g['name']}")
    click.echo(f"\n{len(elements)} group(s)")


@click.command("group-read")
@click.option("--id", "group_id", required=True, help="Group ID")
def group_read(group_id: str) -> None:
    """Read group details with members."""
    g = op_fetch(f"/groups/{group_id}")
    click.echo(f"Group #{g['id']}: {g['name']}")
    members = g.get("_embedded", {}).get("members", [])
    if members:
        click.echo("   Members:")
        for m in members:
            click.echo(f"     #{m['id']}  {m.get('name', '?')}")
    else:
        click.echo("   Members: (none)")


@click.command("group-create")
@click.option("-n", "--name", required=True, help="Group name")
@click.option("-m", "--members", default=None, help="Comma-separated user IDs")
def group_create(name: str, members: str | None) -> None:
    """Create a group."""
    payload: dict = {
        "name": name,
        "_links": {},
    }
    if members:
        payload["_links"]["members"] = [
            {"href": f"/api/v3/users/{uid.strip()}"} for uid in members.split(",")
        ]
    if not payload["_links"]:
        del payload["_links"]

    result = op_fetch("/groups", method="POST", json_body=payload)
    click.echo(f"Created group: #{result['id']} — {result['name']}")


@click.command("group-update")
@click.option("--id", "group_id", required=True, help="Group ID")
@click.option("-n", "--name", default=None, help="New group name")
@click.option("-m", "--members", default=None, help="New comma-separated user IDs (replaces all)")
def group_update(group_id: str, name: str | None, members: str | None) -> None:
    """Update a group."""
    payload: dict = {"_links": {}}
    if name:
        payload["name"] = name
    if members:
        payload["_links"]["members"] = [
            {"href": f"/api/v3/users/{uid.strip()}"} for uid in members.split(",")
        ]
    if not payload["_links"]:
        del payload["_links"]

    op_fetch(f"/groups/{group_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated group: #{group_id}")


@click.command("group-delete")
@click.option("--id", "group_id", required=True, help="Group ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def group_delete(group_id: str, confirm: bool) -> None:
    """Delete a group (requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/groups/{group_id}", method="DELETE")
    click.echo(f"Deleted group: #{group_id}")
