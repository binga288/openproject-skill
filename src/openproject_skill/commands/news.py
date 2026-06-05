"""News commands — news-list, news-read, news-create, news-update, news-delete."""

from __future__ import annotations

import sys

import click

from openproject_skill.client import hal_link, op_fetch
from openproject_skill.config import get_config


@click.command("news-list")
def news_list() -> None:
    """List news."""
    cfg = get_config()
    resp = op_fetch(f"/news?pageSize={cfg.max_results}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No news found.")
        return
    for n in elements:
        project = hal_link(n, "project")
        date = (n.get("createdAt") or "")[:10]
        click.echo(f"  #{str(n['id']).ljust(6)}  {date}  {project:<20}  {n.get('title', '?')}")
    click.echo(f"\n{len(elements)} news item(s)")


@click.command("news-read")
@click.option("--id", "news_id", required=True, help="News ID")
def news_read(news_id: str) -> None:
    """Read news details."""
    n = op_fetch(f"/news/{news_id}")
    click.echo(f"News #{n['id']}: {n.get('title', '?')}")
    click.echo(f"   Project: {hal_link(n, 'project')}")
    click.echo(f"   Author:  {hal_link(n, 'author')}")
    click.echo(f"   Created: {(n.get('createdAt') or '?')[:10]}")
    if n.get("summary"):
        click.echo(f"   Summary: {n['summary']}")
    if n.get("description", {}).get("raw"):
        click.echo(f"\nDescription:\n{n['description']['raw']}")


@click.command("news-create")
@click.option("--title", required=True, help="News headline")
@click.option("-p", "--project", default=None, help="Project identifier")
@click.option("-s", "--summary", default=None, help="Short summary")
@click.option("-d", "--description", default=None, help="Full description (markdown)")
def news_create(title: str, project: str | None, summary: str | None, description: str | None) -> None:
    """Create a news item."""
    cfg = get_config()
    project = project or cfg.default_project
    if not project:
        click.echo("ERROR: --project is required (or set OP_DEFAULT_PROJECT)", err=True)
        sys.exit(1)
    payload: dict = {"title": title}
    if summary:
        payload["summary"] = summary
    if description:
        payload["description"] = {"format": "markdown", "raw": description}
    result = op_fetch(f"/projects/{project}/news", method="POST", json_body=payload)
    click.echo(f"Created news: #{result['id']} — {result.get('title', '?')}")


@click.command("news-update")
@click.option("--id", "news_id", required=True, help="News ID")
@click.option("--title", default=None, help="New headline")
@click.option("-s", "--summary", default=None, help="New summary")
@click.option("-d", "--description", default=None, help="New description (markdown)")
def news_update(news_id: str, title: str | None, summary: str | None, description: str | None) -> None:
    """Update a news item."""
    payload: dict = {}
    if title:
        payload["title"] = title
    if summary:
        payload["summary"] = summary
    if description:
        payload["description"] = {"format": "markdown", "raw": description}
    op_fetch(f"/news/{news_id}", method="PATCH", json_body=payload)
    click.echo(f"Updated news: #{news_id}")


@click.command("news-delete")
@click.option("--id", "news_id", required=True, help="News ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def news_delete(news_id: str, confirm: bool) -> None:
    """Delete a news item (requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/news/{news_id}", method="DELETE")
    click.echo(f"Deleted news: #{news_id}")
