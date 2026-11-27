import pytest

from shelly_blu_clock import clock_is_set, local_time_as_utc, parse_args


@pytest.mark.parametrize(
    ("unix_time", "expected"),
    [
        (0, False),
        (294, False),  # a sensor a few minutes out of the box
        (1_000_000_000, False),
        (1_795_801_322, True),  # a clock set in 2026
    ],
)
def test_clock_is_set(unix_time: int, *, expected: bool) -> None:
    assert clock_is_set(unix_time) is expected


def test_local_time_as_utc_applies_negative_offset() -> None:
    # 2026-11-27 22:41:14 UTC is 17:41:14 at UTC-5; the sensor should display 17:41:14.
    assert local_time_as_utc(1_795_819_274.7, utc_offset_seconds=-300 * 60) == 1_795_801_274


def test_local_time_as_utc_applies_positive_offset() -> None:
    assert local_time_as_utc(1_000.0, utc_offset_seconds=3_600) == 4_600


@pytest.mark.parametrize("command", ["scan", "set", "resync"])
def test_parse_args_commands(command: str) -> None:
    assert parse_args([command]).command == command


def test_parse_args_mode() -> None:
    args = parse_args(["mode", "1"])
    assert (args.command, args.n) == ("mode", 1)


@pytest.mark.parametrize("argv", [[], ["sett"], ["mode"], ["mode", "2"]])
def test_parse_args_rejects_bad_input(argv: list[str]) -> None:
    with pytest.raises(SystemExit):
        parse_args(argv)
