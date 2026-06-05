"""Attachment commands — attachment-list, attachment-add, attachment-delete."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from openproject_skill.client import check_file_size, op_fetch, safe_path
from openproject_skill.config import get_config


@click.command("attachment-list")
@click.option("--wp-id", required=True, help="Work package ID")
def attachment_list(wp_id: str) -> None:
    """List attachments on a work package."""
    resp = op_fetch(f"/work_packages/{wp_id}/attachments")
    elements = resp.get("_embedded", {}).get("elements", [])
    if not elements:
        click.echo("No attachments found.")
        return
    for a in elements:
        size_kb = (a.get("fileSize") or 0) / 1024
        click.echo(f"  #{a['id']}  {a['fileName']:<30}  {size_kb:.1f} KB  {a.get('contentType', '?')}")
    click.echo(f"\n{len(elements)} attachment(s)")


@click.command("attachment-add")
@click.option("--wp-id", required=True, help="Work package ID")
@click.option("-f", "--file", "file_path", required=True, help="Local file path")
def attachment_add(wp_id: str, file_path: str) -> None:
    """Upload an attachment to a work package."""
    safe = safe_path(file_path)
    resolved = Path(file_path).resolve()
    check_file_size(str(resolved))

    file_name = resolved.name
    file_bytes = resolved.read_bytes()
    content_type = _guess_content_type(file_name)

    import httpx

    cfg = get_config()
    import base64
    token = base64.b64encode(f"apikey:{cfg.api_token}".encode()).decode()
    url = f"{cfg.base_url}/work_packages/{wp_id}/attachments"

    with httpx.Client(timeout=120) as client:
        resp = client.post(
            url,
            headers={
                "Authorization": f"Basic {token}",
            },
            files={"file": (file_name, file_bytes, content_type)},
            data={"metadata": '{"fileName":"' + file_name + '"}'},
        )
    if not resp.is_success:
        click.echo(f"ERROR ({resp.status_code}): {resp.text}", err=True)
        sys.exit(1)
    result = resp.json()
    click.echo(f"Uploaded: #{result['id']} — {result['fileName']}")


@click.command("attachment-delete")
@click.option("--id", "att_id", required=True, help="Attachment ID")
@click.option("--confirm", is_flag=True, help="Confirm deletion (required)")
def attachment_delete(att_id: str, confirm: bool) -> None:
    """Delete an attachment (requires --confirm)."""
    if not confirm:
        click.echo("ERROR: Delete requires --confirm flag for safety", err=True)
        sys.exit(1)
    op_fetch(f"/attachments/{att_id}", method="DELETE")
    click.echo(f"Deleted attachment: #{att_id}")


def _guess_content_type(name: str) -> str:
    ext = Path(name).suffix.lower()
    types = {
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".gif": "image/gif", ".pdf": "application/pdf", ".txt": "text/plain",
        ".csv": "text/csv", ".zip": "application/zip",
    }
    return types.get(ext, "application/octet-stream")
