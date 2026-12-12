"""Confronto delle versioni firmware EP Cube ("V1.3.8")."""

import re


def _version_key(version):
    """"V1.3.8" -> (1, 3, 8); None se non contiene numeri."""
    numbers = re.findall(r"\d+", str(version or ""))
    return tuple(int(n) for n in numbers) if numbers else None


def is_newer(candidate, installed):
    """True solo se candidate è una versione più recente di installed."""
    new, old = _version_key(candidate), _version_key(installed)
    if new is None:
        return False
    if old is None:
        return True
    return new > old
