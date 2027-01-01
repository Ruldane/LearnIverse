"""Why a file is not kept."""

from typing import Literal

Reason = Literal["not_that_type", "unreadable", "too_many_points"]


class Refused(Exception):
    def __init__(self, code: Reason) -> None:
        super().__init__(code)
        self.code: Reason = code
