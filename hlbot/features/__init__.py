"""Pure per-bar feature/footprint computations (structure + modern-effort).

No I/O, no state, no look-ahead — every function reads a suffix/window ending at the
given (closed) bar index. Effort inputs (CVD/OI/funding) that are NaN degrade to
``None`` (neutral) so the caller scores structure-only rather than fabricating a zero.
"""
