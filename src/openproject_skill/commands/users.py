"""User commands — user-list, user-read, user-me, user-create, user-update, user-delete."""

from __future__ import annotations

import json
import sys
from typing import Any

import click

from openproject_skill.client import op_fetch
from openproject_skill.config import get_config

_VALID_CREATE_STATUSES = ("active", "invited")


def _print_user(u: dict[str, Any]) -> None:
    click.echo(f"User #{u['id']}: {u.get('name', '?')}")
    click.echo(f"   Login:   {u.get('login', '?')}")
    click.echo(f"   Email:   {u.get('email', '?')}")
    click.echo(f"   Status:  {u.get('status', '?')}")
    click.echo(f"   Admin:   {u.get('admin', '?')}")
    click.echo(f"   Lang:    {u.get('language', '?')}")
    click.echo(f"   Created: {(u.get('createdAt') or '?')[:10]}")
    click.echo(f"   Updated: {(u.get('updatedAt') or '?')[:10]}")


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
@click.option("--id", "user_id", required=True, help="User ID (numeric or 'me')")
def user_read(user_id: str) -> None:
    """Read user details."""
    u = op_fetch(f"/users/{user_id}")
    _print_user(u)


@click.command("user-me")
def user_me() -> None:
    """Show current authenticated user."""
    u = op_fetch("/users/me")
    _print_user(u)


@click.command("user-create")
@click.option("--login", default=None, help="Login name (required for status=active)")
@click.option("--first-name", default=None, help="First name")
@click.option("--last-name", default=None, help="Last name")
@click.option("--email", required=True, help="Email address (required)")
@click.option(
    "--status",
    type=click.Choice(_VALID_CREATE_STATUSES, case_sensitive=False),
    default="invited",
    show_default=True,
    help="Activation status: 'active' (needs password/auth-source/identity-url) or 'invited' (only email required)",
)
@click.option("--password", default=None, help="Password (required when status=active and no auth-source/identity-url)")
@click.option("--admin", is_flag=True, help="Mark the user as administrator")
@click.option("--language", default=None, help="ISO 639-1 language code, e.g. 'en', 'zh-TW'")
@click.option("--auth-source", default=None, help="LDAP auth source ID (alternative to password for status=active)")
@click.option("--identity-url", default=None, help="OmniAuth identity URL (alternative to password for status=active)")
def user_create(
    login: str | None,
    first_name: str | None,
    last_name: str | None,
    email: str,
    status: str,
    password: str | None,
    admin: bool,
    language: str | None,
    auth_source: str | None,
    identity_url: str | None,
) -> None:
    """Create a new user (requires admin or manage_user permission)."""
    status = status.lower()

    if status == "active" and not (password or auth_source or identity_url):
        click.echo(
            "ERROR: status=active requires one of --password, --auth-source, --identity-url",
            err=True,
        )
        sys.exit(1)

    payload: dict[str, Any] = {"email": email, "status": status}
    if login:
        payload["login"] = login
    if first_name:
        payload["firstName"] = first_name
    if last_name:
        payload["lastName"] = last_name
    if password:
        payload["password"] = password
    if admin:
        payload["admin"] = True
    if language:
        payload["language"] = language
    if identity_url:
        payload["identityUrl"] = identity_url

    links: dict[str, Any] = {}
    if auth_source:
        links["auth_source"] = {"href": f"/api/v3/auth_sources/{auth_source}"}
    if links:
        payload["_links"] = links

    result = op_fetch("/users", method="POST", json_body=payload)
    click.echo(f"Created user: #{result['id']} — {result.get('name', result.get('login', '?'))}")
    _print_user(result)


@click.command("user-update")
@click.option("--id", "user_id", required=True, help="User ID (numeric or 'me')")
@click.option("--login", default=None, help="New login name")
@click.option("--first-name", default=None, help="New first name")
@click.option("--last-name", default=None, help="New last name")
@click.option("--email", default=None, help="New email address")
@click.option(
    "--admin/--no-admin",
    "admin",
    default=None,
    help="Set or clear admin flag (omit to leave unchanged)",
)
@click.option("--language", default=None, help="New language (ISO 639-1)")
@click.option("--password", default=None, help="New password (self-update requires --current-password)")
@click.option("--current-password", default=None, help="Current password (required for self password change)")
@click.option("--identity-url", default=None, help="New OmniAuth identity URL (admin only)")
def user_update(
    user_id: str,
    login: str | None,
    first_name: str | None,
    last_name: str | None,
    email: str | None,
    admin: bool | None,
    language: str | None,
    password: str | None,
    current_password: str | None,
    identity_url: str | None,
) -> None:
    """Update a user's attributes (PATCH).

    Note: 'status' is only writable on creation, not on update, per OpenProject API.
    To change activation status use lock/unlock endpoints instead.
    """
    payload: dict[str, Any] = {}
    if login is not None:
        payload["login"] = login
    if first_name is not None:
        payload["firstName"] = first_name
    if last_name is not None:
        payload["lastName"] = last_name
    if email is not None:
        payload["email"] = email
    if admin is not None:
        payload["admin"] = admin
    if language is not None:
        payload["language"] = language
    if password is not None:
        payload["password"] = password
    if current_password is not None:
        payload["currentPassword"] = current_password
    if identity_url is not None:
        payload["identityUrl"] = identity_url

    if not payload:
        click.echo("ERROR: nothing to update — provide at least one field", err=True)
        sys.exit(1)

    result = op_fetch(f"/users/{user_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated user: #{result['id']}")
    _print_user(result)


@click.command("user-delete")
@click.option("--id", "user_id", required=True, help="User ID (numeric or 'me')")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def user_delete(user_id: str, confirm: bool) -> None:
    """Permanently delete a user (requires --confirm).

    Permissions: administrator (controlled by setting `users_deletable_by_admin`),
    or the user themselves (controlled by `users_deletable_by_self`).
    The API returns 202 Accepted; deletion may be processed asynchronously.
    """
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/users/{user_id}", method="DELETE")
    click.echo(f"Deleted user: #{user_id} (queued for permanent removal)")
