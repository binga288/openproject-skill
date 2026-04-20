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


def _sample_wp(description_raw: str = "Short desc") -> dict:
    return {
        "id": 101,
        "subject": "Ship v1.2",
        "updatedAt": "2026-04-18T03:14:15Z",
        "createdAt": "2026-04-01T08:00:00Z",
        "startDate": "2026-04-02",
        "dueDate": "2026-04-25",
        "description": {"raw": description_raw, "format": "markdown"},
        "percentageDone": 40,
        "estimatedTime": "PT8H",
        "_links": {
            "type": {"title": "Task"},
            "status": {"title": "In progress"},
            "priority": {"title": "Normal"},
            "assignee": {"href": "/api/v3/users/5", "title": "Alice"},
            "responsible": {"href": "/api/v3/users/7", "title": "Bob"},
            "version": {"href": "/api/v3/versions/3", "title": "Sprint 1"},
            "category": {"href": "/api/v3/categories/2", "title": "Backend"},
        },
    }


def _find_wp_list_call(mock_fetch: MagicMock) -> str:
    """Return the path argument of the /work_packages op_fetch call."""
    for c in mock_fetch.call_args_list:
        path = c[0][0]
        if path.startswith("/work_packages"):
            return path
    raise AssertionError("no /work_packages call captured")


class TestWpListFull:
    """Verify wp-list --full behavior matches telegram-task-tracker contract."""

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_full_returns_json_with_contract_fields(self, mock_fetch: MagicMock) -> None:
        long_desc = "x" * 300
        mock_fetch.side_effect = [
            {"id": 1},  # /projects/demo
            {"_embedded": {"elements": [_sample_wp(description_raw=long_desc)]}, "total": 1},
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_list

        runner = CliRunner()
        result = runner.invoke(wp_list, ["--project", "demo", "--full"])
        assert result.exit_code == 0, result.output

        rows = json.loads(result.output)
        assert isinstance(rows, list) and len(rows) == 1
        row = rows[0]

        expected_keys = {
            "id", "type", "subject", "status", "priority", "assignee",
            "responsible", "updatedAt", "createdAt", "startDate", "dueDate",
            "description", "percentageDone", "estimatedTime", "version", "category",
        }
        assert expected_keys <= set(row.keys())

        assert row["id"] == 101
        assert row["type"] == "Task"
        assert row["subject"] == "Ship v1.2"
        assert row["status"] == "In progress"
        assert row["priority"] == "Normal"
        assert row["assignee"] == "Alice"
        assert row["responsible"] == "Bob"
        assert row["version"] == "Sprint 1"
        assert row["category"] == "Backend"
        assert row["startDate"] == "2026-04-02"
        assert row["dueDate"] == "2026-04-25"
        assert row["updatedAt"] == "2026-04-18"  # YYYY-MM-DD only
        assert row["createdAt"] == "2026-04-01"
        assert row["percentageDone"] == 40
        assert row["estimatedTime"] == "PT8H"
        assert row["description"] == long_desc  # NOT truncated

    @patch("openproject_skill.commands.work_packages.resolve_open_status_ids", return_value=["1", "7", "12"])
    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_status_open_resolves_to_non_terminal_ids(
        self, mock_fetch: MagicMock, mock_open_ids: MagicMock
    ) -> None:
        mock_fetch.side_effect = [
            {"id": 1},  # /projects/demo
            {"_embedded": {"elements": []}, "total": 0},
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_list

        runner = CliRunner()
        result = runner.invoke(wp_list, ["--project", "demo", "--status", "open", "--full"])
        assert result.exit_code == 0, result.output

        wp_path = _find_wp_list_call(mock_fetch)
        # filters=...<urlencoded-or-raw JSON>...
        assert '"status"' in wp_path
        assert '"values": ["1", "7", "12"]' in wp_path
        mock_open_ids.assert_called_once()

    @patch("openproject_skill.commands.work_packages.resolve_user_id", return_value="42")
    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_assignee_by_name_resolves_to_id(
        self, mock_fetch: MagicMock, mock_resolve: MagicMock
    ) -> None:
        mock_fetch.side_effect = [
            {"id": 1},  # /projects/demo
            {"_embedded": {"elements": []}, "total": 0},
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_list

        runner = CliRunner()
        result = runner.invoke(wp_list, ["--project", "demo", "--assignee", "Alice", "--full"])
        assert result.exit_code == 0, result.output

        mock_resolve.assert_called_once_with("Alice")
        wp_path = _find_wp_list_call(mock_fetch)
        assert '"assignee"' in wp_path
        assert '"values": ["42"]' in wp_path
        assert "Alice" not in wp_path  # raw name must not leak into filter

    @patch("openproject_skill.commands.work_packages.op_fetch")
    def test_default_mode_still_truncates(self, mock_fetch: MagicMock) -> None:
        long_desc = "y" * 300
        mock_fetch.side_effect = [
            {"id": 1},  # /projects/demo
            {"_embedded": {"elements": [_sample_wp(description_raw=long_desc)]}, "total": 1},
        ]

        from click.testing import CliRunner
        from openproject_skill.commands.work_packages import wp_list

        runner = CliRunner()
        result = runner.invoke(wp_list, ["--project", "demo"])
        assert result.exit_code == 0, result.output

        # description preview: first 100 chars of "y"*300 + "..."
        assert ("y" * 100 + "...") in result.output
        assert ("y" * 101) not in result.output  # did not leak full text
