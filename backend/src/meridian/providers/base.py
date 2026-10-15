from collections.abc import Iterable
from typing import Protocol

from meridian.domain.models import FetchRequest, NormalizedRecord


class Provider(Protocol):
    name: str
    publishes_exact_dates: bool

    def fetch(self, request: FetchRequest) -> Iterable[NormalizedRecord]: ...
