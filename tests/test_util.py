from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import pytest

from stratum_open.util import count, retry_after


def date_header(offset: timedelta, zone: str) -> str:
    """A `Retry-After` sent as an HTTP date, `offset` from now, in `zone`.
    `GMT` keeps a time zone; `-0000` means "unknown time zone" and comes back
    naive from `parsedate_to_datetime`."""
    when = datetime.now(timezone.utc) + offset
    if zone == "GMT":
        return format_datetime(when, usegmt=True)
    return format_datetime(when).replace("+0000", "-0000")


def test_count_is_singular_only_for_one():
    assert count(1, "file") == "1 file"
    assert [count(n, "serious finding") for n in (0, 2)] == ["0 serious findings", "2 serious findings"]


@pytest.mark.parametrize("value", [None, "", "   "])
def test_a_header_with_nothing_in_it_is_the_default(value):
    assert retry_after(value, 2.0) == 2.0


def test_seconds_are_seconds():
    assert retry_after("7", 2.0) == 7.0
    assert retry_after(" 7 ", 2.0) == 7.0


def test_a_wait_that_has_passed_is_no_wait():
    assert retry_after("0", 2.0) == 0.0
    assert retry_after("-3", 2.0) == 0.0


def test_a_header_that_is_not_a_number_or_a_date_is_the_default():
    assert retry_after("soon", 2.0) == 2.0


@pytest.mark.parametrize("zone", ["GMT", "-0000"])
def test_a_date_in_the_past_is_no_wait(zone):
    assert retry_after(date_header(timedelta(hours=-1), zone), 2.0) == 0.0


@pytest.mark.parametrize("zone", ["GMT", "-0000"])
def test_a_date_ahead_is_the_wait_until_then(zone):
    # A `-0000` date parses to a datetime with no time zone, and comparing it
    # with an aware one raises TypeError rather than answering, so the zone has
    # to be assumed before the subtraction.
    assert retry_after(date_header(timedelta(seconds=30), zone), 2.0) == pytest.approx(30, abs=2)
