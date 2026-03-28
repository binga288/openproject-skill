"""Tests for work package command payload assembly."""

import json
import os
from unittest.mock import MagicMock, call, patch

import pytest

from openproject_skill.config import reset_config


@pytest.fixture(autouse=True)
def _env_and_reset():
    """Set minimal env vars for config and reset between tests."""
    env = {"OP_HOST": "https://op.test", "OP_API_TOKEN": "test-token"}
    with patch.dict(os.environ, env, clear=False):
        reset_config()
        yield
    reset_config()


class TestWpCreatePayload:
    """Verify wp-create assembles correct API payloads."""

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_minimal_create(self, mock_fetch: MagicMock) -> None:
        mock_fetch.return_value = {"id": 1, "subject": "Test"}

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_create

        runner = CliRunner()
        result = runner.invoke(wp_create, ["--project", "demo", "--subject", "Test"])

        assert result.exit_code == 0
        assert "Created: #1" in result.output

        post_call = mock_fetch.call_args_list[-1]
        assert post_call[0][0] == "/projects/demo/work_packages"
        assert post_call[1]["method"] == "POST"
        payload = post_call[1]["json_body"]
        assert payload["subject"] == "Test"

    @patch("openproject_skill.commands.work_packages.resolve_user_href", return_value="/api/v3/users/5")
    @patch("openproject_skill.commands.work_packages.resolve_type_href", return_value="/api/v3/types/1")
    @patch("openproject_skill.commands.work_packages.resolve_priority_href", return_value="/api/v3/priorities/2")
    @patch("openproject_skill.commands.work_packages.resolve_status_href", return_value="/api/v3/statuses/1")
    @patch("openproject_skill.commands.work_packages.resolve_version_href", return_value="/api/v3/versions/10")
    @patch("openproject_skill.commands.work_packages.resolve_category_href", return_value="/api/v3/categories/3")
    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_full_create(
        self,
        mock_fetch: MagicMock,
        mock_cat: MagicMock,
        mock_ver: MagicMock,
        mock_status: MagicMock,
        mock_pri: MagicMock,
        mock_type: MagicMock,
        mock_user: MagicMock,
    ) -> None:
        mock_fetch.return_value = {"id": 99, "subject": "Full WP"}

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_create

        runner = CliRunner()
        result = runner.invoke(wp_create, [
            "--project", "demo",
            "--subject", "Full WP",
            "--type", "Task",
            "--priority", "High",
            "--status", "New",
            "--assignee", "5",
            "--responsible", "5",
            "--estimated-time", "8h",
            "--start-date", "2026-04-01",
            "--due-date", "2026-04-15",
            "--version", "Sprint 1",
            "--category", "Backend",
        ])

        assert result.exit_code == 0, result.output
        post_call = mock_fetch.call_args_list[-1]
        payload = post_call[1]["json_body"]

        assert payload["subject"] == "Full WP"
        assert payload["estimatedTime"] == "PT8H"
        assert payload["startDate"] == "2026-04-01"
        assert payload["dueDate"] == "2026-04-15"
        assert payload["_links"]["type"]["href"] == "/api/v3/types/1"
        assert payload["_links"]["priority"]["href"] == "/api/v3/priorities/2"
        assert payload["_links"]["status"]["href"] == "/api/v3/statuses/1"
        assert payload["_links"]["assignee"]["href"] == "/api/v3/users/5"
        assert payload["_links"]["responsible"]["href"] == "/api/v3/users/5"
        assert payload["_links"]["version"]["href"] == "/api/v3/versions/10"
        assert payload["_links"]["category"]["href"] == "/api/v3/categories/3"


class TestWpUpdatePayload:
    """Verify wp-update assembles correct API payloads."""

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_update_assignee(self, mock_fetch: MagicMock) -> None:
        mock_fetch.side_effect = [
            {"id": 42, "lockVersion": 5, "_links": {"project": {"href": "/api/v3/projects/1"}}},
            {"id": 10, "name": "Me"},  # resolve_user_href -> /users/me
            None,  # PATCH result
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_update

        with patch("openproject_skill.commands.work_packages.resolve_user_href", return_value="/api/v3/users/10"):
            runner = CliRunner()
            result = runner.invoke(wp_update, ["--id", "42", "--assignee", "me"])

        assert result.exit_code == 0, result.output
        patch_call = mock_fetch.call_args_list[-1]
        payload = patch_call[1]["json_body"]
        assert payload["lockVersion"] == 5
        assert payload["_links"]["assignee"]["href"] == "/api/v3/users/10"

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_update_unassign(self, mock_fetch: MagicMock) -> None:
        mock_fetch.side_effect = [
            {"id": 42, "lockVersion": 3, "_links": {"project": {"href": "/api/v3/projects/1"}}},
            None,
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_update

        runner = CliRunner()
        result = runner.invoke(wp_update, ["--id", "42", "--assignee", "none"])

        assert result.exit_code == 0, result.output
        patch_call = mock_fetch.call_args_list[-1]
        payload = patch_call[1]["json_body"]
        assert payload["_links"]["assignee"]["href"] is None

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_update_estimates_and_progress(self, mock_fetch: MagicMock) -> None:
        mock_fetch.side_effect = [
            {"id": 42, "lockVersion": 7, "_links": {"project": {"href": "/api/v3/projects/1"}}},
            None,
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_update

        runner = CliRunner()
        result = runner.invoke(wp_update, [
            "--id", "42",
            "--estimated-time", "16h",
            "--remaining-time", "4h",
            "--percent-done", "75",
            "--start-date", "2026-04-01",
            "--due-date", "2026-04-10",
        ])

        assert result.exit_code == 0, result.output
        patch_call = mock_fetch.call_args_list[-1]
        payload = patch_call[1]["json_body"]
        assert payload["estimatedTime"] == "PT16H"
        assert payload["remainingTime"] == "PT4H"
        assert payload["percentageDone"] == 75
        assert payload["startDate"] == "2026-04-01"
        assert payload["dueDate"] == "2026-04-10"

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_update_clear_dates(self, mock_fetch: MagicMock) -> None:
        mock_fetch.side_effect = [
            {"id": 42, "lockVersion": 2, "_links": {"project": {"href": "/api/v3/projects/1"}}},
            None,
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_update

        runner = CliRunner()
        result = runner.invoke(wp_update, [
            "--id", "42",
            "--start-date", "none",
            "--due-date", "none",
        ])

        assert result.exit_code == 0, result.output
        patch_call = mock_fetch.call_args_list[-1]
        payload = patch_call[1]["json_body"]
        assert payload["startDate"] is None
        assert payload["dueDate"] is None

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_update_no_notify(self, mock_fetch: MagicMock) -> None:
        mock_fetch.side_effect = [
            {"id": 42, "lockVersion": 1, "_links": {"project": {"href": "/api/v3/projects/1"}}},
            None,
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_update

        runner = CliRunner()
        result = runner.invoke(wp_update, ["--id", "42", "--subject", "New", "--no-notify"])

        assert result.exit_code == 0, result.output
        patch_call = mock_fetch.call_args_list[-1]
        assert "notify=false" in patch_call[0][0]
