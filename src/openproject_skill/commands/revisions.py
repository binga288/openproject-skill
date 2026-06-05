"""Revision commands — revision-read, revision-list-by-wp."""

from __future__ import annotations

import click

from openproject_skill.client import hal_link, op_fetch


@click.command("revision-read")
@click.option("--id", "rev_id", required=True, help="Revision ID")
def revision_read(rev_id: str) -> None:
    """Read revision details."""
    r = op_fetch(f"/revisions/{rev_id}")
    click.echo(f"Revision #{r['id']}")
    click.echo(f"   Identifier: {r.get('identifier', '?')}")
    click.echo(f"   Author:     {hal_link(r, 'author')}")
    click.echo(f"   Created:    {(r.get('createdAt') or '?')[:10]}")
    msg = r.get("message", {}).get("raw", "")
    if msg:
        click.echo(f"   Message:    {msg[:80]}")


@click.command("revision-list-by-wp")
@click.option("--wp-id", required=True, help="Work package ID")
def revision_list_by_wp(wp_id: str) -> None:
    """List revisions linked to a work package."""
    resp = op_fetch(f"/work_packages/{wp_id}/revisions")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No revisions found.")
        return
    for r in elements:
        date = (r.get("createdAt") or "")[:10]
        msg = (r.get("message", {}).get("raw") or "")[:60]
        click.echo(f"  #{r['id']}  {r.get('identifier', '?')[:12]}  {date}  {msg}")
    click.echo(f"\n{len(elements)} revision(s)")
