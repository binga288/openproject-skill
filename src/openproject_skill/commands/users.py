"""User commands — user-list, user-read, user-me."""

from __future__ import annotations

import json

import click

from openproject_skill.client import op_fetch
from openproject_skill.config import get_config


@click.command("user-list")
@click.option("--status", default=None, help="Filter by status (active, registered, locked, invited)")
@click.option("--name", default=None, help="Filter by name (partial match)")
def user_list(status: str | None, name: str | None) -> None:
    """List users."""
    cfg = get_config()
    filters: list[dict] = []
    if status:
        filters.append({"status": {"operator": "=", "values": [status]}})
    if name:
        filters.append({"name": {"operator": "~", "values": [name]}})

    filter_param = f"&filters={json.dumps(filters)}" if filters else ""
    resp = op_fetch(f"/users?pageSize={cfg.max_results}{filter_param}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No users found.")
        return
    for u in elements:
        st = u.get("status", "?")
        email = u.get("email", "")
        click.echo(f"  #{str(u['id']).ljust(6)}  {u.get('login', '?'):<20}  {u.get('name', '?'):<25}  {st:<10}  {email}")
    click.echo(f"\n{len(elements)} user(s)")


@click.command("user-read")
@click.option("--id", "user_id", required=True, help="User ID")
def user_read(user_id: str) -> None:
    """Read user details."""
    u = op_fetch(f"/users/{user_id}")
    click.echo(f"User #{u['id']}: {u.get('name', '?')}")
    click.echo(f"   Login:   {u.get('login', '?')}")
    click.echo(f"   Email:   {u.get('email', '?')}")
    click.echo(f"   Status:  {u.get('status', '?')}")
    click.echo(f"   Admin:   {u.get('admin', '?')}")
    click.echo(f"   Created: {(u.get('createdAt') or '?')[:10]}")
    click.echo(f"   Updated: {(u.get('updatedAt') or '?')[:10]}")


@click.command("user-me")
def user_me() -> None:
    """Show current authenticated user."""
    u = op_fetch("/users/me")
    click.echo(f"User #{u['id']}: {u.get('name', '?')}")
    click.echo(f"   Login:   {u.get('login', '?')}")
    click.echo(f"   Email:   {u.get('email', '?')}")
    click.echo(f"   Status:  {u.get('status', '?')}")
    click.echo(f"   Admin:   {u.get('admin', '?')}")
