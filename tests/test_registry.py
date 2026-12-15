"""Registry hygiene — every registered strategy must instantiate (import/init smoke).

Blanket protection so a registered-but-unused strategy (e.g. research-reference
SMC patterns kept in the registry) can't silently rot into import/init breakage on
a refactor. This is NOT a behavior test of any strategy — just that the registry
is internally consistent and `build_strategy` works for each name.
"""
from __future__ import annotations

import pytest

from hlbot.strategies import REGISTRY, build_strategy

# funding_fade is the one strategy that needs an injected provider (the runner's
# funding seam supplies it); everything else instantiates with defaults.
_NEEDS_PROVIDER = {"funding_fade"}


class _StubFunding:
    def funding_rate(self, symbol, ts):
        return 0.0


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_registered_strategy_instantiates(name):
    kwargs = {"funding_provider": _StubFunding()} if name in _NEEDS_PROVIDER else {}
    strat = build_strategy(name, **kwargs)
    assert strat is not None
    # warmup is part of the Strategy contract (per-symbol) or 0+ (portfolio)
    assert isinstance(getattr(strat, "warmup", 0), int)


def test_funding_fade_requires_provider_seam():
    # Pins the seam contract: funding_fade can't be built without a provider
    # (the runner injects one when the strategy declares needs_funding).
    with pytest.raises(Exception):
        build_strategy("funding_fade")


def test_unknown_strategy_raises_keyerror():
    with pytest.raises(KeyError):
        build_strategy("definitely_not_a_strategy")
