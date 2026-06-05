"""Wiki page commands — wiki-read, wiki-attachment-list, wiki-attachment-add."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

import click
import httpx

from openproject_skill.client import check_file_size, op_fetch, safe_path
from openproject_skill.config import get_config


@click.command("wiki-read")
@click.option("--id", "wiki_id", required=True, help="Wiki page numeric ID")
def wiki_read(wiki_id: str) -> None:
    """Read a wiki page."""
    w = op_fetch(f"/wiki_pages/{wiki_id}")
    click.echo(f"Wiki #{w['id']}: {w.get('title', '?')}")
    if w.get("description", {}).get("raw"):
        click.echo(f"\n{w['description']['raw']}")


@click.command("wiki-attachment-list")
@click.option("--id", "wiki_id", required=True, help="Wiki page numeric ID")
def wiki_attachment_list(wiki_id: str) -> None:
    """List attachments on a wiki page."""
    resp = op_fetch(f"/wiki_pages/{wiki_id}/attachments")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No attachments found.")
        return
    for a in elements:
        size_kb = (a.get("fileSize") or 0) / 1024
        click.echo(f"  #{a['id']}  {a['fileName']:<30}  {size_kb:.1f} KB")
    click.echo(f"\n{len(elements)} attachment(s)")


@click.command("wiki-attachment-add")
@click.option("--id", "wiki_id", required=True, help="Wiki page numeric ID")
@click.option("-f", "--file", "file_path", required=True, help="Local file path")
def wiki_attachment_add(wiki_id: str, file_path: str) -> None:
    """Upload an attachment to a wiki page."""
    safe_path(file_path)
    resolved = Path(file_path).resolve()
    check_file_size(str(resolved))

    cfg = get_config()
    token = base64.b64encode(f"apikey:{cfg.api_token}".encode()).decode()
    url = f"{cfg.base_url}/wiki_pages/{wiki_id}/attachments"

    with httpx.Client(timeout=120) as client:
        resp = client.post(
            url,
            headers={"Authorization": f"Basic {token}"},
            files={"file": (resolved.name, resolved.read_bytes(), "application/octet-stream")},
            data={"metadata": '{"fileName":"' + resolved.name + '"}'},
        )
    if not resp.is_success:
        click.echo(f"ERROR ({resp.status_code}): {resp.text}", err=True)
        sys.exit(1)
    result = resp.json()
    click.echo(f"Uploaded: #{result['id']} — {result['fileName']}")
