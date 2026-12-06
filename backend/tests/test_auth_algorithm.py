"""Spec 011, Token check item 2: another algorithm is refused before any key is looked up."""

from collections.abc import Callable

import pytest
from auth_fakes import (
    ORIGIN,
    FakeClock,
    FakeKeySource,
    KeyRing,
    hs256_token_with_public_key,
    unsigned_token,
    valid_claims,
)

from tutor.adapters.auth_keys import KeySetCache
from tutor.adapters.auth_tokens import InvalidToken, NeonTokenVerifier

TOKEN_MAKERS: dict[str, Callable[[KeyRing, FakeClock], str]] = {
    "none": lambda ring, clock: unsigned_token("key-1", valid_claims(clock)),
    "HS256": lambda ring, clock: hs256_token_with_public_key(ring, "key-1", valid_claims(clock)),
}


@pytest.mark.parametrize("algorithm", sorted(TOKEN_MAKERS))
def test_another_algorithm_is_refused_before_any_key_is_looked_up(algorithm: str) -> None:
    # Nothing is cached yet, so looking up any key would fetch the key set. No fetch proves the
    # algorithm was refused first, not later by the signature check.
    clock = FakeClock()
    ring = KeyRing()
    source = FakeKeySource(ring=ring, published=["key-1"])
    verifier = NeonTokenVerifier(
        keys=KeySetCache(source=source, clock=clock), origin=ORIGIN, clock=clock
    )
    token = TOKEN_MAKERS[algorithm](ring, clock)

    with pytest.raises(InvalidToken):
        verifier.verify(token)
    assert source.fetch_count == 0
