"""Tests for the duration parser."""

import pytest

from openproject_skill.client import parse_duration


class TestParseDurationISO:
    """ISO 8601 pass-through."""

    def test_pt8h(self) -> None:
        assert parse_duration("PT8H") == "PT8H"

    def test_p3d(self) -> None:
        assert parse_duration("P3D") == "P3D"

    def test_p1dt4h(self) -> None:
        assert parse_duration("P1DT4H") == "P1DT4H"

    def test_lowercase_passthrough(self) -> None:
        assert parse_duration("pt2h30m") == "PT2H30M"

    def test_pt0h(self) -> None:
        assert parse_duration("PT0H") == "PT0H"


class TestParseDurationHuman:
    """Human-friendly shorthand."""

    def test_hours_int(self) -> None:
        assert parse_duration("8h") == "PT8H"

    def test_hours_decimal(self) -> None:
        assert parse_duration("2.5h") == "PT2H30M"

    def test_days(self) -> None:
        assert parse_duration("3d") == "P3D"

    def test_minutes(self) -> None:
        assert parse_duration("30m") == "PT30M"

    def test_days_and_hours(self) -> None:
        assert parse_duration("1d4h") == "P1DT4H"

    def test_days_hours_minutes(self) -> None:
        assert parse_duration("1d2h30m") == "P1DT2H30M"

    def test_whitespace_handling(self) -> None:
        assert parse_duration("  8h  ") == "PT8H"

    def test_zero_gives_pt0h(self) -> None:
        assert parse_duration("0h") == "PT0H"

    def test_decimal_days(self) -> None:
        # 0.5d = 12 hours
        assert parse_duration("0.5d") == "PT12H"


class TestParseDurationEdgeCases:
    """Error cases."""

    def test_empty_string_raises(self) -> None:
        with pytest.raises(ValueError, match="Cannot parse duration"):
            parse_duration("")

    def test_garbage_raises(self) -> None:
        with pytest.raises(ValueError, match="Cannot parse duration"):
            parse_duration("foobar")
