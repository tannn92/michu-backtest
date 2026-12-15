"""The 50 detectors of `PREREG.md` §5 — re-exported from the shipped module.

The engine lives in `hlbot/signals/confluence.py` so the campaign and the production
`ConfluenceModel` run the *same* code and can never drift. Nothing is redefined here;
`scratch/detectors_asrun.py` keeps a byte copy of the standalone version this campaign's
`out_run.txt` was produced with, and `scratch/verify_shim.py` asserts the two are identical.
"""
from hlbot.signals.confluence import (  # noqa: F401
    BY_ID,
    CHAIN_STAGES,
    IDS,
    MAX_SCORE,
    SPECS,
    WEIGHTS,
    Fired,
    Spec,
    compute,
    family_score,
    ordered_chain,
    score,
    zone_distance,
)

__all__ = ["SPECS", "BY_ID", "IDS", "WEIGHTS", "MAX_SCORE", "CHAIN_STAGES", "Spec", "Fired",
           "compute", "score", "family_score", "ordered_chain", "zone_distance"]
