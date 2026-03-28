"""Document commands — document-list, document-read, document-update."""

from __future__ import annotations

import click

from openproject_skill.client import hal_link, op_fetch
from openproject_skill.config import get_config


@click.command("document-list")
def document_list() -> None:
    """List documents."""
    cfg = get_config()
    resp = op_fetch(f"/documents?pageSize={cfg.max_results}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No documents found.")
        return
    for d in elements:
        project = hal_link(d, "project")
        click.echo(f"  #{str(d['id']).ljust(6)}  {d.get('title', '?'):<30}  {project}")
    click.echo(f"\n{len(elements)} document(s)")


@click.command("document-read")
@click.option("--id", "doc_id", required=True, help="Document ID")
def document_read(doc_id: str) -> None:
    """Read document details."""
    d = op_fetch(f"/documents/{doc_id}")
    click.echo(f"Document #{d['id']}: {d.get('title', '?')}")
    click.echo(f"   Project: {hal_link(d, 'project')}")
    click.echo(f"   Created: {(d.get('createdAt') or '?')[:10]}")
    if d.get("description", {}).get("raw"):
        click.echo(f"\nDescription:\n{d['description']['raw']}")


@click.command("document-update")
@click.option("--id", "doc_id", required=True, help="Document ID")
@click.option("--title", default=None, help="New title")
@click.option("-d", "--description", default=None, help="New description")
def document_update(doc_id: str, title: str | None, description: str | None) -> None:
    """Update a document."""
    payload: dict = {}
    if title:
        payload["title"] = title
    if description:
        payload["description"] = {"format": "markdown", "raw": description}
    op_fetch(f"/documents/{doc_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated document: #{doc_id}")
