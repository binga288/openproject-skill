"""Tests for config module."""

import os
from unittest.mock import patch

import pytest

from openproject_skill.config import Config, get_config, reset_config


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_config()
    yield
    reset_config()


def _no_dotenv():
    """Patch load_dotenv to prevent .env file interference."""
    return patch("openproject_skill.config.load_dotenv")


class TestConfig:
    def test_valid_config(self) -> None:
        env = {
            "OP_HOST": "https://op.example.com",
            "OP_API_TOKEN": "test-token-123",
            "OP_DEFAULT_PROJECT": "demo",
            "OP_MAX_RESULTS": "100",
        }
        with _no_dotenv(), patch.dict(os.environ, env, clear=False):
            cfg = get_config()
            assert cfg.host == "https://op.example.com"
            assert cfg.api_token == "test-token-123"
            assert cfg.default_project == "demo"
            assert cfg.max_results == 100
            assert cfg.max_file_size == 52_428_800

    def test_base_url_with_trailing_slash(self) -> None:
        env = {"OP_HOST": "https://op.example.com/", "OP_API_TOKEN": "tok"}
        with _no_dotenv(), patch.dict(os.environ, env, clear=False):
            cfg = get_config()
            assert cfg.base_url == "https://op.example.com/api/v3"

    def test_base_url_without_scheme(self) -> None:
        env = {"OP_HOST": "op.example.com", "OP_API_TOKEN": "tok"}
        with _no_dotenv(), patch.dict(os.environ, env, clear=False):
            cfg = get_config()
            assert cfg.base_url == "https://op.example.com/api/v3"

    def test_missing_host_exits(self) -> None:
        clean = {k: v for k, v in os.environ.items() if not k.startswith("OP_")}
        clean["OP_API_TOKEN"] = "tok"
        with _no_dotenv(), patch.dict(os.environ, clean, clear=True):
            with pytest.raises(SystemExit):
                get_config()

    def test_missing_token_exits(self) -> None:
        clean = {k: v for k, v in os.environ.items() if not k.startswith("OP_")}
        clean["OP_HOST"] = "https://op.example.com"
        with _no_dotenv(), patch.dict(os.environ, clean, clear=True):
            with pytest.raises(SystemExit):
                get_config()

    def test_singleton_returns_same_instance(self) -> None:
        env = {"OP_HOST": "https://op.example.com", "OP_API_TOKEN": "tok"}
        with _no_dotenv(), patch.dict(os.environ, env, clear=False):
            c1 = get_config()
            c2 = get_config()
            assert c1 is c2

    def test_defaults(self) -> None:
        clean = {k: v for k, v in os.environ.items() if not k.startswith("OP_")}
        clean.update({"OP_HOST": "https://op.example.com", "OP_API_TOKEN": "tok"})
        with _no_dotenv(), patch.dict(os.environ, clean, clear=True):
            cfg = get_config()
            assert cfg.default_project == ""
            assert cfg.max_results == 50
            assert cfg.max_file_size == 52_428_800
