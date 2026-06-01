"""
blade_trail.py — Glowing blade trail renderer.
Draws a trailing line that follows the player's finger, giving the
sensation of a luminous sword cutting through the air.
"""

import math
import time

import pygame

from constants import (
    TRAIL_MAX_LENGTH, TRAIL_MAX_WIDTH, TRAIL_MIN_WIDTH,
    TRAIL_MIN_SPEED, TRAIL_COLOR_CORE, TRAIL_COLOR_GLOW,
    TRAIL_GLOW_WIDTH_EXTRA,
)


class BladeTrail:
    """Renders a glowing blade trail following finger movement."""

    def __init__(self):
        self.points: list[tuple] = []  # (x, y, timestamp)
        self._last_pos = None

    def add_point(self, x: float, y: float):
        """Add a new point to the trail."""
        now = time.time()

        # Check speed threshold
        if self._last_pos is not None:
            dx = x - self._last_pos[0]
            dy = y - self._last_pos[1]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < TRAIL_MIN_SPEED:
                # Finger is too slow — let trail fade
                self._last_pos = (x, y)
                return

        self._last_pos = (x, y)
        self.points.append((x, y, now))

        # Trim to max length
        if len(self.points) > TRAIL_MAX_LENGTH:
            self.points = self.points[-TRAIL_MAX_LENGTH:]

    def update(self):
        """Remove old points (older than ~0.3 seconds)."""
        now = time.time()
        cutoff = now - 0.3
        self.points = [(x, y, t) for x, y, t in self.points if t > cutoff]

    def draw(self, surface: pygame.Surface, offset: tuple = (0, 0)):
        """Draw the blade trail with glow effect."""
        if len(self.points) < 2:
            return

        now = time.time()
        ox, oy = offset

        # Draw glow layer (wider, colored, semi-transparent)
        for i in range(1, len(self.points)):
            x1, y1, t1 = self.points[i - 1]
            x2, y2, t2 = self.points[i]

            # Progress: 0 = oldest, 1 = newest
            progress = i / (len(self.points) - 1)
            age = now - t2
            alpha = max(0, min(255, int(255 * (1.0 - age / 0.3) * progress)))

            if alpha < 10:
                continue

            width = int(TRAIL_MIN_WIDTH + (TRAIL_MAX_WIDTH - TRAIL_MIN_WIDTH) * progress)
            glow_width = width + TRAIL_GLOW_WIDTH_EXTRA

            p1 = (int(x1) + ox, int(y1) + oy)
            p2 = (int(x2) + ox, int(y2) + oy)

            # Glow pass (outer, colored)
            glow_alpha = max(0, alpha // 2)
            if glow_width > 1 and glow_alpha > 5:
                glow_color = (*TRAIL_COLOR_GLOW, glow_alpha)
                _draw_thick_line_alpha(surface, glow_color, p1, p2, glow_width)

            # Core pass (inner, white)
            if width > 0 and alpha > 10:
                core_color = (*TRAIL_COLOR_CORE, alpha)
                _draw_thick_line_alpha(surface, core_color, p1, p2, width)

    def clear(self):
        """Clear all trail points."""
        self.points.clear()
        self._last_pos = None

    @property
    def has_points(self) -> bool:
        return len(self.points) >= 2

    def get_last_two(self) -> tuple | None:
        """Return the last two positions for slice detection, or None."""
        if len(self.points) < 2:
            return None
        return (
            (self.points[-2][0], self.points[-2][1]),
            (self.points[-1][0], self.points[-1][1]),
        )


def _draw_thick_line_alpha(surface: pygame.Surface, color: tuple,
                           p1: tuple, p2: tuple, width: int):
    """Draw a thick line with alpha transparency."""
    # Calculate bounding box
    min_x = min(p1[0], p2[0]) - width
    min_y = min(p1[1], p2[1]) - width
    max_x = max(p1[0], p2[0]) + width
    max_y = max(p1[1], p2[1]) + width

    w = max_x - min_x + 1
    h = max_y - min_y + 1

    if w < 1 or h < 1 or w > 2000 or h > 2000:
        return

    temp = pygame.Surface((w, h), pygame.SRCALPHA)
    local_p1 = (p1[0] - min_x, p1[1] - min_y)
    local_p2 = (p2[0] - min_x, p2[1] - min_y)

    pygame.draw.line(temp, color, local_p1, local_p2, max(1, width))
    # Also draw circles at endpoints for smooth joints
    r = max(1, width // 2)
    pygame.draw.circle(temp, color, local_p1, r)
    pygame.draw.circle(temp, color, local_p2, r)

    surface.blit(temp, (min_x, min_y))
