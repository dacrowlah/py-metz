import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class Limits:
    file: int
    function: int
    params: int


PRODUCTION_LIMITS = Limits(file=100, function=5, params=4)
TEST_LIMITS = Limits(file=150, function=10, params=4)
BAG_SUFFIX = re.compile(r"(Props|Options|Opts|Params|Args)$")
WAIVER_MARKER = "WAIVER:"
MIN_REASON_LENGTH = 20
