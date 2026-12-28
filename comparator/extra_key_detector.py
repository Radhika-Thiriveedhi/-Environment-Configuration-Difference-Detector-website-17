"""Detects unexpected or additional keys present only in the target configuration."""

from __future__ import annotations

from comparator._detector_utils import _BaseKeyPresenceDetector


class ExtraKeyDetector(_BaseKeyPresenceDetector):
    """Identifies settings added in the target environment that do not exist in the base."""

    presence_status = "extra"
