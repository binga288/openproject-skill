"""Comment (activity) commands — comment-list, comment-add."""

from __future__ import annotations

import click

from openproject_skill.client import hal_link, op_fetch


@click.command("comment-list")
@click.option("--wp-id", required=True, help="Work package ID")
def comment_list(wp_id: str) -> None:
    """List comments on a work package."""
    resp = op_fetch(f"/work_packages/{wp_id}/activities")
    elements = resp.get("_embedded", {}).get("elements", [])
    comments = [e for e in elements if e.get("comment", {}).get("raw")]
    if not comments:
        click.echo("No comments found.")
        return
    for c in comments:
        user = hal_link(c, "user")
        date = (c.get("createdAt") or "")[:10]
        text = c["comment"]["raw"][:80]
        click.echo(f"  #{c['id']}  {user:<20}  {date}  {text}")
    click.echo(f"\n{len(comments)} comment(s)")


@click.command("comment-add")
@click.option("--wp-id", required=True, help="Work package ID")
@click.option("-b", "--body", required=True, help="Comment text (markdown)")
def comment_add(wp_id: str, body: str) -> None:
    """Add a comment to a work package."""
    payload = {"comment": {"format": "markdown", "raw": body}}
    result = op_fetch(f"/work_packages/{wp_id}/activities", method="POST", json_body=payload)
    click.echo(f"Comment added (activity #{result['id']})")
