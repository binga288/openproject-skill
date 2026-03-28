"""Tests for HTTP client helpers."""

import os
from unittest.mock import MagicMock, patch

import pytest

from openproject_skill.client import OpenProjectError, hal_id, hal_link


class TestHalLink:
    def test_returns_title(self) -> None:
        obj = {"_links": {"assignee": {"href": "/api/v3/users/5", "title": "Alice"}}}
        assert hal_link(obj, "assignee") == "Alice"

    def test_returns_last_segment_when_no_title(self) -> None:
        obj = {"_links": {"status": {"href": "/api/v3/statuses/3"}}}
        assert hal_link(obj, "status") == "3"

    def test_returns_question_mark_when_missing(self) -> None:
        obj = {"_links": {}}
        assert hal_link(obj, "assignee") == "?"

    def test_returns_question_mark_when_null(self) -> None:
        obj = {"_links": {"assignee": {"href": None}}}
        assert hal_link(obj, "assignee") == "?"

    def test_no_links_at_all(self) -> None:
        assert hal_link({}, "assignee") == "?"


class TestHalId:
    def test_extracts_numeric_id(self) -> None:
        obj = {"_links": {"project": {"href": "/api/v3/projects/42"}}}
        assert hal_id(obj, "project") == "42"

    def test_returns_none_when_missing(self) -> None:
        assert hal_id({}, "project") is None

    def test_returns_none_for_non_numeric(self) -> None:
        obj = {"_links": {"project": {"href": "/api/v3/projects/my-project"}}}
        assert hal_id(obj, "project") is None


class TestOpenProjectError:
    def test_with_status_code(self) -> None:
        err = OpenProjectError("Not found", status_code=404)
        assert str(err) == "Not found"
        assert err.status_code == 404

    def test_without_status_code(self) -> None:
        err = OpenProjectError("Generic error")
        assert err.status_code is None
