"""Detects configuration keys missing in the target environment."""

from __future__ import annotations

from comparator._detector_utils import _BaseKeyPresenceDetector


class MissingKeyDetector(_BaseKeyPresenceDetector):
    """Identifies settings present in the base configuration that are absent in the target."""

    presence_status = "missing"
