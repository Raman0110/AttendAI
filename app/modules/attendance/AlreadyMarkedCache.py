"""
In-memory cache to suppress duplicate `already_marked` popups.

`show once` per student per active session: first time a student who is
already marked is detected, we return `already_marked` (frontend shows toast).
Subsequent detections for same (program, semester, subject, date, user) while
the same class session is active are suppressed (no result), avoiding spam.

Cache key = (program_id, semester_id, subject_id, date)
Value = set(user_id)
Cleared when ClassSession is started/ended or date changes.
"""
import threading
from typing import Dict, Set, Tuple
from uuid import UUID
from datetime import date

_lock = threading.Lock()
_cache: Dict[Tuple[UUID, UUID, UUID, date], Set[UUID]] = {}


def _key(program_id: UUID, semester_id: UUID, subject_id: UUID, d: date) -> Tuple[UUID, UUID, UUID, date]:
    return (program_id, semester_id, subject_id, d)


def should_suppress(program_id: UUID, semester_id: UUID, subject_id: UUID, d: date, user_id: UUID) -> bool:
    """Return True if this user already notified for this session (should suppress)."""
    k = _key(program_id, semester_id, subject_id, d)
    with _lock:
        s = _cache.get(k)
        return s is not None and user_id in s


def mark_notified(program_id: UUID, semester_id: UUID, subject_id: UUID, d: date, user_id: UUID) -> None:
    """Record that we have already notified about this user for this session."""
    k = _key(program_id, semester_id, subject_id, d)
    with _lock:
        s = _cache.get(k)
        if s is None:
            _cache[k] = {user_id}
        else:
            s.add(user_id)


def clear(program_id: UUID, semester_id: UUID, subject_id: UUID, d: date) -> None:
    """Clear cache for a specific session (called on start/end)."""
    k = _key(program_id, semester_id, subject_id, d)
    with _lock:
        _cache.pop(k, None)


def clear_all() -> None:
    with _lock:
        _cache.clear()
