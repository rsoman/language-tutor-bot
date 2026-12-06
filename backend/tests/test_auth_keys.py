"""Spec 011, key set handling: what the feature file does not reach through GET /me."""

import pytest
from auth_fakes import FakeClock, FakeKeySource, KeyRing

from tutor.adapters.auth_keys import KeySetCache, KeysUnavailable

ONE_HOUR = 60 * 60


def test_old_keys_stay_in_use_when_the_hourly_refresh_fails() -> None:
    # Spec 011: "If the refresh fails, the cached keys stay in use, so a Neon outage does not
    # sign everyone out."
    clock = FakeClock()
    source = FakeKeySource(ring=KeyRing(), published=["key-1"])
    cache = KeySetCache(source=source, clock=clock)
    assert cache.key_for("key-1") is not None

    clock.advance(ONE_HOUR + 1)
    source.reachable = False

    assert cache.key_for("key-1") is not None
    assert source.fetch_count == 2, "the cache should have tried to refresh once"


def test_keys_are_fetched_once_while_they_are_fresh() -> None:
    clock = FakeClock()
    source = FakeKeySource(ring=KeyRing(), published=["key-1"])
    cache = KeySetCache(source=source, clock=clock)

    for _ in range(3):
        assert cache.key_for("key-1") is not None
        clock.advance(10 * 60)

    assert source.fetch_count == 1


def test_a_failed_first_fetch_is_tried_again_after_10_seconds() -> None:
    # Spec 011: the first-fetch retry is throttled, but only briefly, so sign-in recovers soon
    # after a short blip.
    clock = FakeClock()
    source = FakeKeySource(ring=KeyRing(), published=["key-1"], reachable=False)
    cache = KeySetCache(source=source, clock=clock)
    with pytest.raises(KeysUnavailable):
        cache.key_for("key-1")

    source.reachable = True
    clock.advance(11)

    assert cache.key_for("key-1") is not None
    assert source.fetch_count == 2
