from datetime import UTC, datetime, time

import pytest

from meridian import schedule

AT = time(23, 30)


@pytest.mark.parametrize("now, expected", [
    (datetime(2026, 12, 21, 12, 0, tzinfo=UTC), datetime(2026, 12, 21, 23, 30, tzinfo=UTC)),
    (datetime(2026, 12, 21, 23, 30, tzinfo=UTC), datetime(2026, 12, 22, 23, 30, tzinfo=UTC)),
    (datetime(2026, 12, 25, 23, 45, tzinfo=UTC), datetime(2026, 12, 28, 23, 30, tzinfo=UTC)),
    (datetime(2026, 12, 26, 9, 0, tzinfo=UTC), datetime(2026, 12, 28, 23, 30, tzinfo=UTC)),
])
def test_the_next_run_is_the_next_weekday_at_the_hour(now, expected):
    assert schedule.next_run(now, AT) == expected


def test_the_loop_waits_for_each_run_and_goes_on_after_a_failure(capsys):
    moments = iter([datetime(2026, 12, 25, 23, 0, tzinfo=UTC), datetime(2026, 12, 25, 23, 31, tzinfo=UTC)])
    waits, codes = [], iter([1, 0])
    schedule.run(AT, clock=lambda: next(moments), sleep=waits.append, job=lambda: next(codes), rounds=2)
    assert waits == [30 * 60, (datetime(2026, 12, 28, 23, 30) - datetime(2026, 12, 25, 23, 31)).total_seconds()]
    assert "refresh ended with code 1" in capsys.readouterr().err


def test_a_job_that_raises_does_not_stop_the_loop(capsys):
    moments = iter([datetime(2026, 12, 21, 23, 0, tzinfo=UTC)] * 2)

    def broken() -> int:
        raise RuntimeError("source down")

    schedule.run(AT, clock=lambda: next(moments), sleep=lambda seconds: None, job=broken, rounds=2)
    assert capsys.readouterr().err.count("refresh failed: RuntimeError") == 2


@pytest.mark.parametrize("value, expected", [(None, time(23, 30)), ("06:15", time(6, 15))])
def test_the_hour_comes_from_the_environment(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("MERIDIAN_REFRESH_AT", raising=False)
    else:
        monkeypatch.setenv("MERIDIAN_REFRESH_AT", value)
    assert schedule.refresh_time() == expected
