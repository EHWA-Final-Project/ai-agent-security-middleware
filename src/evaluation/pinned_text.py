"""Explicit newline contract for reviewed repository text, not arbitrary Evidence.

Pins retain their historical byte representation. Only LF/CRLF transport changes
are accepted; bare CR, encoding, whitespace and content changes remain distinct.
"""
from hashlib import sha256


def pinned_text_digest(raw: bytes, *, newline: str) -> str:
    if newline not in {"LF", "CRLF"}:
        raise ValueError("Explicit pinned newline representation required")
    lf = raw.replace(b"\r\n", b"\n")
    if b"\r" in lf:
        raise ValueError("Bare CR is outside the pinned text contract")
    representation = lf if newline == "LF" else lf.replace(b"\n", b"\r\n")
    return sha256(representation).hexdigest()
