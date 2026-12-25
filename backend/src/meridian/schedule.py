import os
import sys
import time as clock_time
from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta

from meridian import refresh

# After the US close (22:00 UTC in winter, 21:00 in summer) and once the daily bars are published.
DEFAULT_AT = "23:30"


def refresh_time() -> time:
    return time.fromisoformat(os.environ.get("MERIDIAN_REFRESH_AT", DEFAULT_AT))


def next_run(now: datetime, at: time) -> datetime:
    candidate = datetime.combine(now.date(), at, tzinfo=UTC)
    if candidate <= now:
        candidate += timedelta(days=1)
    while candidate.weekday() >= 5:
        candidate += timedelta(days=1)
    return candidate


def run(at: time, clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] = clock_time.sleep, job: Callable[[], int] = refresh.main,
        rounds: int | None = None) -> None:
    done = 0
    while rounds is None or done < rounds:
        now = clock()
        due = next_run(now, at)
        print(f"next refresh at {due.isoformat()}", file=sys.stderr, flush=True)
        sleep((due - now).total_seconds())
        try:
            code = job()
            if code:
                print(f"refresh ended with code {code}", file=sys.stderr, flush=True)
        except Exception as error:  # a broken source must not stop the next days
            print(f"refresh failed: {type(error).__name__}: {error}", file=sys.stderr, flush=True)
        done += 1


def main() -> int:
    run(refresh_time())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
