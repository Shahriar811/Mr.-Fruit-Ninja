"""
screen_shake.py — Screen shake effect manager.
Provides visceral feedback on fruit slices and bomb hits.
"""

import random
import time


class ScreenShake:
    """Manages screen shake effect with decay."""

    def __init__(self):
        self._intensity = 0.0
        self._duration = 0.0
        self._start_time = 0.0
        self._offset_x = 0
        self._offset_y = 0

    def trigger(self, intensity: float, duration: float):
        """Start a new screen shake (overwrites any current shake)."""
        self._intensity = intensity
        self._duration = duration
        self._start_time = time.time()

    def update(self):
        """Update shake offset. Call once per frame."""
        if self._intensity <= 0:
            self._offset_x = 0
            self._offset_y = 0
            return

        elapsed = time.time() - self._start_time
        if elapsed >= self._duration:
            self._intensity = 0
            self._offset_x = 0
            self._offset_y = 0
            return

        # Decay factor: shake weakens over time
        progress = elapsed / self._duration
        decay = 1.0 - progress
        current_intensity = self._intensity * decay

        self._offset_x = int(random.uniform(-current_intensity, current_intensity))
        self._offset_y = int(random.uniform(-current_intensity, current_intensity))

    @property
    def offset(self) -> tuple:
        """Current (x, y) render offset."""
        return (self._offset_x, self._offset_y)

    @property
    def is_shaking(self) -> bool:
        return self._intensity > 0
