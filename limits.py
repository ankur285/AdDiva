"""
Usage caps for the public demo, so a shared link can't quietly burn through
paid API credits.

Two layers:
- per-visitor (by IP): soft, since IPs can be shared or spoofed via headers
- global per-day: the hard backstop on total spend

In-memory only: resets when the server restarts or Render spins it down.
That's acceptable for a portfolio demo, not real abuse resistance.
"""
from datetime import datetime, timezone
from typing import Callable, Optional


class LimitExceeded(Exception):
    pass


def _utc_today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class UsageLimiter:
    def __init__(self, per_ip: int, per_day: int, today: Callable[[], str] = _utc_today):
        self.per_ip = per_ip
        self.per_day = per_day
        self._today = today
        self._day: Optional[str] = None
        self._day_count = 0
        self._ip_counts: dict = {}

    def _roll_day(self):
        today = self._today()
        if today != self._day:
            self._day = today
            self._day_count = 0
            self._ip_counts = {}

    def remaining(self, ip: str) -> int:
        self._roll_day()
        return max(0, min(self.per_ip - self._ip_counts.get(ip, 0), self.per_day - self._day_count))

    def consume(self, ip: str):
        """Raise LimitExceeded with a user-facing message, or record one use."""
        self._roll_day()
        if self._day_count >= self.per_day:
            raise LimitExceeded(
                "The demo has hit today's limit for live runs. Browse the examples, "
                "or come back tomorrow."
            )
        if self._ip_counts.get(ip, 0) >= self.per_ip:
            raise LimitExceeded(
                f"You've used your {self.per_ip} live run{'s' if self.per_ip != 1 else ''} "
                "for today. Browse the examples, or come back tomorrow."
            )
        self._day_count += 1
        self._ip_counts[ip] = self._ip_counts.get(ip, 0) + 1

    def refund(self, ip: str):
        """Give back one use, e.g. when a run failed. A refund after the day
        rolled over is dropped: the counts already reset."""
        self._roll_day()
        if self._ip_counts.get(ip, 0) > 0:
            self._ip_counts[ip] -= 1
            self._day_count = max(0, self._day_count - 1)
