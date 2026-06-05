"""Reference data commands — status-list, type-list, priority-list, member-list, version-list, category-list."""

from __future__ import annotations

import click

from openproject_skill.client import hal_link, op_fetch
from openproject_skill.config import get_config


@click.command("status-list")
def status_list() -> None:
    """List all work package statuses."""
    resp = op_fetch("/statuses")
    for s in resp.get("_embedded", {}).get("elements", []):
        closed = " (closed)" if s.get("isClosed") else ""
        click.echo(f"  #{str(s['id']).ljust(4)}  {s['name']}{closed}")


@click.command("type-list")
def type_list() -> None:
    """List work package types."""
    resp = op_fetch("/types")
    for t in resp.get("_embedded", {}).get("elements", []):
        click.echo(f"  #{str(t['id']).ljust(4)}  {t['name']}")


@click.command("priority-list")
def priority_list() -> None:
    """List priorities."""
    resp = op_fetch("/priorities")
    for p in resp.get("_embedded", {}).get("elements", []):
        default = " (default)" if p.get("isDefault") else ""
        click.echo(f"  #{str(p['id']).ljust(4)}  {p['name']}{default}")


@click.command("member-list")
@click.option("-p", "--project", required=True, help="Project identifier")
def member_list(project: str) -> None:
    """List project members."""
    cfg = get_config()
    resp = op_fetch(f"/projects/{project}/memberships?pageSize={cfg.max_results}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No members found.")
        return
    for m in elements:
        principal = hal_link(m, "principal")
        roles = ", ".join(
            r.get("title", "?")
            for r in (m.get("_links", {}).get("roles") or [])
            if isinstance(r, dict)
        )
        click.echo(f"  #{str(m['id']).ljust(6)}  {principal:<25}  {roles}")
    click.echo(f"\n{len(elements)} member(s)")


@click.command("version-list")
@click.option("-p", "--project", required=True, help="Project identifier")
def version_list(project: str) -> None:
    """List versions/milestones."""
    resp = op_fetch(f"/projects/{project}/versions")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No versions found.")
        return
    for v in elements:
        status = v.get("status", "?")
        click.echo(f"  #{str(v['id']).ljust(6)}  {v['name']:<30}  {status}")
    click.echo(f"\n{len(elements)} version(s)")


@click.command("category-list")
@click.option("-p", "--project", required=True, help="Project identifier")
def category_list(project: str) -> None:
    """List work package categories."""
    resp = op_fetch(f"/projects/{project}/categories")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No categories found.")
        return
    for c in elements:
        click.echo(f"  #{str(c['id']).ljust(6)}  {c['name']}")
    click.echo(f"\n{len(elements)} category(ies)")
