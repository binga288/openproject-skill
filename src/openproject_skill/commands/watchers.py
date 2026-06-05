"""Watcher commands — watcher-list, watcher-add, watcher-remove, watcher-available."""

from __future__ import annotations

import click

from openproject_skill.client import op_fetch


@click.command("watcher-list")
@click.option("--wp-id", required=True, help="Work package ID")
def watcher_list(wp_id: str) -> None:
    """List watchers on a work package."""
    resp = op_fetch(f"/work_packages/{wp_id}/watchers")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No watchers.")
        return
    for u in elements:
        click.echo(f"  #{str(u['id']).ljust(6)}  {u.get('name', '?')}")
    click.echo(f"\n{len(elements)} watcher(s)")


@click.command("watcher-add")
@click.option("--wp-id", required=True, help="Work package ID")
@click.option("--user-id", required=True, help="User ID to add as watcher")
def watcher_add(wp_id: str, user_id: str) -> None:
    """Add a watcher to a work package."""
    payload = {"user": {"href": f"/api/v3/users/{user_id}"}}
    op_fetch(f"/work_packages/{wp_id}/watchers", method="POST", json_body=payload)
    click.echo(f"Added watcher (user #{user_id}) to WP #{wp_id}")


@click.command("watcher-remove")
@click.option("--wp-id", required=True, help="Work package ID")
@click.option("--user-id", required=True, help="User ID to remove")
def watcher_remove(wp_id: str, user_id: str) -> None:
    """Remove a watcher from a work package."""
    op_fetch(f"/work_packages/{wp_id}/watchers/{user_id}", method="DELETE")
    click.echo(f"Removed watcher (user #{user_id}) from WP #{wp_id}")


@click.command("watcher-available")
@click.option("--wp-id", required=True, help="Work package ID")
def watcher_available(wp_id: str) -> None:
    """List users available as watchers."""
    resp = op_fetch(f"/work_packages/{wp_id}/available_watchers")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No available watchers.")
        return
    for u in elements:
        click.echo(f"  #{str(u['id']).ljust(6)}  {u.get('name', '?')}")
    click.echo(f"\n{len(elements)} available watcher(s)")
