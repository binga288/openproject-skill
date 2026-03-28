"""Relation commands — relation-list, relation-read, relation-create, relation-update, relation-delete."""

from __future__ import annotations

import json
import sys

import click

from openproject_skill.client import hal_link, op_fetch
from openproject_skill.config import get_config


@click.command("relation-list")
@click.option("--wp-id", default=None, help="Filter by work package ID")
@click.option("-t", "--type", "rel_type", default=None, help="Filter by relation type")
def relation_list(wp_id: str | None, rel_type: str | None) -> None:
    """List relations."""
    cfg = get_config()
    filters: list[dict] = []
    if wp_id:
        filters.append({"involved": {"operator": "=", "values": [wp_id]}})
    if rel_type:
        filters.append({"type": {"operator": "=", "values": [rel_type]}})

    filter_param = f"&filters={json.dumps(filters)}" if filters else ""
    resp = op_fetch(f"/relations?pageSize={cfg.max_results}{filter_param}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No relations found.")
        return
    for r in elements:
        from_wp = hal_link(r, "from")
        to_wp = hal_link(r, "to")
        rtype = r.get("type", "?")
        lag = r.get("lag") or ""
        lag_str = f" (lag: {lag})" if lag else ""
        click.echo(f"  #{r['id']}  {from_wp} --[{rtype}]--> {to_wp}{lag_str}")
    click.echo(f"\n{len(elements)} relation(s)")


@click.command("relation-read")
@click.option("--id", "rel_id", required=True, help="Relation ID")
def relation_read(rel_id: str) -> None:
    """Read relation details."""
    r = op_fetch(f"/relations/{rel_id}")
    click.echo(f"Relation #{r['id']}")
    click.echo(f"   Type:  {r.get('type', '?')}")
    click.echo(f"   From:  {hal_link(r, 'from')}")
    click.echo(f"   To:    {hal_link(r, 'to')}")
    if r.get("lag"):
        click.echo(f"   Lag:   {r['lag']} day(s)")
    if r.get("description"):
        click.echo(f"   Desc:  {r['description']}")


@click.command("relation-create")
@click.option("--wp-id", required=True, help="Source work package ID")
@click.option("--to-wp-id", required=True, help="Target work package ID")
@click.option("-t", "--type", "rel_type", required=True, help="Relation type: relates, duplicates, blocks, precedes, follows, includes, partof, requires")
@click.option("-d", "--description", default=None, help="Description")
@click.option("--lag", default=None, type=int, help="Lag in days (for precedes/follows)")
def relation_create(wp_id: str, to_wp_id: str, rel_type: str, description: str | None, lag: int | None) -> None:
    """Create a relation between work packages."""
    payload: dict = {
        "type": rel_type,
        "_links": {
            "from": {"href": f"/api/v3/work_packages/{wp_id}"},
            "to": {"href": f"/api/v3/work_packages/{to_wp_id}"},
        },
    }
    if description:
        payload["description"] = description
    if lag is not None:
        payload["lag"] = lag

    result = op_fetch("/relations", method="POST", json_body=payload)
    click.echo(f"Created relation: #{result['id']} ({rel_type})")


@click.command("relation-update")
@click.option("--id", "rel_id", required=True, help="Relation ID")
@click.option("-t", "--type", "rel_type", default=None, help="New relation type")
@click.option("-d", "--description", default=None, help='New description (empty string to clear)')
@click.option("--lag", default=None, type=int, help="New lag in days")
def relation_update(rel_id: str, rel_type: str | None, description: str | None, lag: int | None) -> None:
    """Update a relation."""
    payload: dict = {}
    if rel_type:
        payload["type"] = rel_type
    if description is not None:
        payload["description"] = description
    if lag is not None:
        payload["lag"] = lag

    op_fetch(f"/relations/{rel_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated relation: #{rel_id}")


@click.command("relation-delete")
@click.option("--id", "rel_id", required=True, help="Relation ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def relation_delete(rel_id: str, confirm: bool) -> None:
    """Delete a relation (requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/relations/{rel_id}", method="DELETE")
    click.echo(f"Deleted relation: #{rel_id}")
