"""Project commands — project-list, project-read, project-create."""

from __future__ import annotations

import sys

import click

from openproject_skill.client import hal_link, op_fetch
from openproject_skill.config import get_config


@click.command("project-list")
def project_list() -> None:
    """List projects."""
    cfg = get_config()
    resp = op_fetch(f"/projects?pageSize={cfg.max_results}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No projects found.")
        return
    for p in elements:
        status = "+" if p.get("active") else "-"
        updated = (p.get("updatedAt") or "")[:10]
        click.echo(f"{status}  {p['identifier']:<25}  {p['name']:<30}  {updated}")
    click.echo(f"\n{len(elements)} project(s)")


@click.command("project-read")
@click.option("--id", "project_id", required=True, help="Project identifier or numeric ID")
def project_read(project_id: str) -> None:
    """Read project details."""
    cfg = get_config()
    p = op_fetch(f"/projects/{project_id}")
    click.echo(f"{p['name']}")
    click.echo(f"   Identifier:  {p['identifier']}")
    click.echo(f"   ID:          {p['id']}")
    click.echo(f"   Active:      {'Yes' if p.get('active') else 'No'}")
    click.echo(f"   Public:      {'Yes' if p.get('public') else 'No'}")
    click.echo(f"   Created:     {(p.get('createdAt') or '?')[:10]}")
    click.echo(f"   Updated:     {(p.get('updatedAt') or '?')[:10]}")
    click.echo(f"   URL:         {cfg.host}/projects/{p['identifier']}")
    if p.get("description", {}).get("raw"):
        click.echo(f"\nDescription:\n{p['description']['raw']}")


@click.command("project-create")
@click.option("-n", "--name", required=True, help="Project name")
@click.option("-i", "--identifier", required=True, help="Project identifier (slug)")
@click.option("-d", "--description", default=None, help="Description (markdown)")
@click.option("--public/--no-public", default=False, help="Public project")
def project_create(name: str, identifier: str, description: str | None, public: bool) -> None:
    """Create a project."""
    payload: dict = {"name": name, "identifier": identifier, "public": public}
    if description:
        payload["description"] = {"format": "markdown", "raw": description}
    result = op_fetch("/projects", method="POST", json_body=payload)
    click.echo(f"Created: {result['name']} ({result['identifier']})")
