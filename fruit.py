"""
fruit.py — Fruit, FruitHalf, and Bomb classes.
Handles physics (gravity, rotation), procedural rendering, and slicing logic.
"""

import math
import random
import time

import pygame

from constants import (
    GRAVITY, FRUIT_RADIUS, FRUIT_HIT_RADIUS,
    FRUIT_ROTATION_SPEED_MIN, FRUIT_ROTATION_SPEED_MAX,
    FRUIT_TYPES, BOMB_COLORS, SCREEN_HEIGHT,
)


class Fruit:
    """A whole fruit with physics, rotation, and procedural rendering."""

    def __init__(self, x: float, y: float, vx: float, vy: float,
                 fruit_type: str = None):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = FRUIT_RADIUS
        self.hit_radius = FRUIT_HIT_RADIUS
        self.angle = 0.0
        self.rotation_speed = random.uniform(
            FRUIT_ROTATION_SPEED_MIN, FRUIT_ROTATION_SPEED_MAX
        )

        # Pick a random fruit type if not specified
        if fruit_type is None:
            fruit_type = random.choice(list(FRUIT_TYPES.keys()))
        self.fruit_type = fruit_type
        self.colors = FRUIT_TYPES[fruit_type]

        self.alive = True
        self.sliced = False
        self.is_bomb = False

        # Pre-render the fruit surface
        self._surface = self._render_fruit()

    def _render_fruit(self) -> pygame.Surface:
        """Procedurally render the fruit onto a surface."""
        size = self.radius * 2 + 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        r = self.radius

        outer = self.colors["outer"]
        inner = self.colors["inner"]
        detail = self.colors["detail"]

        # Outer circle (rind/skin)
        pygame.draw.circle(surf, outer, center, r)

        # Inner circle (flesh)
        inner_r = int(r * 0.78)
        pygame.draw.circle(surf, inner, center, inner_r)

        # Fruit-specific details
        if self.fruit_type == "watermelon":
            self._draw_watermelon_details(surf, center, inner_r, detail)
        elif self.fruit_type == "orange":
            self._draw_orange_details(surf, center, inner_r, detail)
        elif self.fruit_type == "apple":
            self._draw_apple_details(surf, center, inner_r, detail)
        elif self.fruit_type == "banana":
            self._draw_banana_details(surf, center, r, detail)
        elif self.fruit_type == "kiwi":
            self._draw_kiwi_details(surf, center, inner_r, detail)

        # Highlight (glossy reflection)
        highlight_pos = (center[0] - r // 3, center[1] - r // 3)
        highlight_surf = pygame.Surface((r, r), pygame.SRCALPHA)
        pygame.draw.circle(highlight_surf, (255, 255, 255, 50),
                           (r // 3, r // 3), r // 4)
        surf.blit(highlight_surf, highlight_pos)

        return surf

    def _draw_watermelon_details(self, surf, center, inner_r, detail_color):
        """Draw black seeds on red flesh."""
        for _ in range(8):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(inner_r * 0.2, inner_r * 0.7)
            sx = int(center[0] + math.cos(angle) * dist)
            sy = int(center[1] + math.sin(angle) * dist)
            # Teardrop-shaped seed
            pygame.draw.ellipse(surf, detail_color,
                                (sx - 2, sy - 3, 4, 6))

    def _draw_orange_details(self, surf, center, inner_r, detail_color):
        """Draw segment lines."""
        for i in range(8):
            angle = i * math.pi / 4
            ex = int(center[0] + math.cos(angle) * inner_r * 0.9)
            ey = int(center[1] + math.sin(angle) * inner_r * 0.9)
            pygame.draw.line(surf, detail_color, center, (ex, ey), 1)
        # Center dot
        pygame.draw.circle(surf, detail_color, center, 3)

    def _draw_apple_details(self, surf, center, inner_r, detail_color):
        """Draw seed core in the center."""
        pygame.draw.ellipse(surf, detail_color,
                            (center[0] - 5, center[1] - 4, 10, 8))
        # Two seeds
        pygame.draw.ellipse(surf, (60, 40, 20),
                            (center[0] - 3, center[1] - 2, 3, 5))
        pygame.draw.ellipse(surf, (60, 40, 20),
                            (center[0] + 1, center[1] - 2, 3, 5))

    def _draw_banana_details(self, surf, center, r, detail_color):
        """Draw brown tips for banana."""
        # Top tip
        pygame.draw.circle(surf, detail_color,
                           (center[0], center[1] - r + 5), 5)
        # Bottom tip
        pygame.draw.circle(surf, detail_color,
                           (center[0], center[1] + r - 5), 4)

    def _draw_kiwi_details(self, surf, center, inner_r, detail_color):
        """Draw tiny seed dots in a radial pattern."""
        for ring in range(2, 4):
            ring_r = inner_r * ring / 5
            count = ring * 6
            for i in range(count):
                angle = i * 2 * math.pi / count + ring * 0.3
                sx = int(center[0] + math.cos(angle) * ring_r)
                sy = int(center[1] + math.sin(angle) * ring_r)
                pygame.draw.circle(surf, detail_color, (sx, sy), 1)
        # Center lighter spot
        pygame.draw.circle(surf, (200, 230, 180), center, 4)

    def update(self, dt: float):
        """Update physics: apply gravity, move, rotate."""
        if not self.alive:
            return

        self.vy += GRAVITY
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.angle += self.rotation_speed

        # Mark as dead if fallen way below screen
        if self.y > SCREEN_HEIGHT + 150:
            self.alive = False

    def draw(self, surface: pygame.Surface, offset: tuple = (0, 0)):
        """Draw the fruit with rotation."""
        if not self.alive:
            return

        rotated = pygame.transform.rotate(self._surface, self.angle)
        rect = rotated.get_rect(center=(int(self.x) + offset[0],
                                        int(self.y) + offset[1]))
        surface.blit(rotated, rect)

    def check_collision(self, p1: tuple, p2: tuple) -> bool:
        """Check if a line segment (p1→p2) intersects this fruit's hitbox."""
        if not self.alive or self.sliced:
            return False
        return _line_circle_intersect(p1, p2, (self.x, self.y), self.hit_radius)

    def get_juice_color(self) -> tuple:
        """Return the juice/particle color for this fruit."""
        return self.colors["juice"]


class FruitHalf:
    """A half of a sliced fruit — tumbles and fades away."""

    def __init__(self, x: float, y: float, vx: float, vy: float,
                 surface: pygame.Surface, rotation_speed: float):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.angle = 0.0
        self.rotation_speed = rotation_speed
        self._surface = surface
        self.birth_time = time.time()
        self.lifetime = 1.2
        self.alive = True

    def update(self, dt: float):
        """Update physics with gravity and check lifetime."""
        if not self.alive:
            return

        self.vy += GRAVITY * 0.8
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.angle += self.rotation_speed

        age = time.time() - self.birth_time
        if age > self.lifetime:
            self.alive = False

    def draw(self, surface: pygame.Surface, offset: tuple = (0, 0)):
        """Draw with rotation and fade."""
        if not self.alive:
            return

        age = time.time() - self.birth_time
        alpha = max(0, int(255 * (1.0 - age / self.lifetime)))

        rotated = pygame.transform.rotate(self._surface, self.angle)
        rotated.set_alpha(alpha)
        rect = rotated.get_rect(center=(int(self.x) + offset[0],
                                        int(self.y) + offset[1]))
        surface.blit(rotated, rect)


class Bomb(Fruit):
    """A bomb — slicing it ends the game."""

    def __init__(self, x: float, y: float, vx: float, vy: float):
        # We override __init__ instead of calling super with fruit_type
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = FRUIT_RADIUS
        self.hit_radius = FRUIT_HIT_RADIUS
        self.angle = 0.0
        self.rotation_speed = random.uniform(
            FRUIT_ROTATION_SPEED_MIN, FRUIT_ROTATION_SPEED_MAX
        )
        self.fruit_type = "bomb"
        self.colors = BOMB_COLORS
        self.alive = True
        self.sliced = False
        self.is_bomb = True

        self._fuse_particles: list[dict] = []
        self._surface = self._render_bomb()

    def _render_bomb(self) -> pygame.Surface:
        """Procedurally render the bomb."""
        size = self.radius * 2 + 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        r = self.radius

        # Dark body
        pygame.draw.circle(surf, BOMB_COLORS["outer"], center, r)
        pygame.draw.circle(surf, BOMB_COLORS["inner"], center, int(r * 0.85))

        # Fuse wick at top
        fuse_start = (center[0], center[1] - r + 4)
        fuse_end = (center[0] + 8, center[1] - r - 6)
        pygame.draw.line(surf, (100, 80, 50), fuse_start, fuse_end, 3)

        # Spark at fuse tip
        pygame.draw.circle(surf, BOMB_COLORS["spark"], fuse_end, 4)
        pygame.draw.circle(surf, BOMB_COLORS["fuse"], fuse_end, 3)

        # Skull icon (simple)
        pygame.draw.circle(surf, (80, 80, 80), center, int(r * 0.35))
        # Eyes
        pygame.draw.circle(surf, BOMB_COLORS["outer"],
                           (center[0] - 6, center[1] - 4), 4)
        pygame.draw.circle(surf, BOMB_COLORS["outer"],
                           (center[0] + 6, center[1] - 4), 4)

        # Metallic highlight
        highlight_surf = pygame.Surface((r, r), pygame.SRCALPHA)
        pygame.draw.circle(highlight_surf, (255, 255, 255, 30),
                           (r // 3, r // 3), r // 4)
        surf.blit(highlight_surf, (center[0] - r // 3, center[1] - r // 3))

        return surf

    def get_juice_color(self) -> tuple:
        return (100, 100, 100)


def create_fruit_halves(fruit: Fruit, slice_direction: tuple = None) -> list:
    """Create two FruitHalf objects from a sliced fruit."""
    # Determine split direction
    if slice_direction is not None:
        dx, dy = slice_direction
        mag = math.sqrt(dx * dx + dy * dy) if (dx != 0 or dy != 0) else 1.0
        # Perpendicular to slice direction
        perp_x = -dy / mag
        perp_y = dx / mag
    else:
        angle = random.uniform(0, math.pi)
        perp_x = math.cos(angle)
        perp_y = math.sin(angle)

    # Create two half surfaces by masking
    full_surf = fruit._surface.copy()
    size = full_surf.get_size()
    half_w = size[0] // 2

    # Left half
    left_surf = pygame.Surface(size, pygame.SRCALPHA)
    left_surf.blit(full_surf, (0, 0))
    pygame.draw.rect(left_surf, (0, 0, 0, 0),
                     (half_w, 0, half_w + 1, size[1]))

    # Right half
    right_surf = pygame.Surface(size, pygame.SRCALPHA)
    right_surf.blit(full_surf, (0, 0))
    pygame.draw.rect(right_surf, (0, 0, 0, 0),
                     (0, 0, half_w, size[1]))

    sep_speed = 2.5
    halves = [
        FruitHalf(
            fruit.x - 10, fruit.y,
            fruit.vx + perp_x * sep_speed,
            fruit.vy - 2.0,
            left_surf,
            fruit.rotation_speed + random.uniform(3, 8),
        ),
        FruitHalf(
            fruit.x + 10, fruit.y,
            fruit.vx - perp_x * sep_speed,
            fruit.vy - 2.0,
            right_surf,
            fruit.rotation_speed - random.uniform(3, 8),
        ),
    ]
    return halves


def _line_circle_intersect(p1: tuple, p2: tuple,
                           center: tuple, radius: float) -> bool:
    """Check if line segment p1→p2 intersects a circle at center with given radius."""
    # Vector from p1 to p2
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    # Vector from p1 to circle center
    fx = p1[0] - center[0]
    fy = p1[1] - center[1]

    a = dx * dx + dy * dy
    b = 2 * (fx * dx + fy * dy)
    c = fx * fx + fy * fy - radius * radius

    if a < 0.0001:
        # p1 and p2 are the same point
        return (fx * fx + fy * fy) <= radius * radius

    discriminant = b * b - 4 * a * c
    if discriminant < 0:
        return False

    discriminant = math.sqrt(discriminant)
    t1 = (-b - discriminant) / (2 * a)
    t2 = (-b + discriminant) / (2 * a)

    # Check if either intersection point is within the segment [0, 1]
    if 0 <= t1 <= 1:
        return True
    if 0 <= t2 <= 1:
        return True

    # Check if circle contains the segment
    if t1 < 0 and t2 > 1:
        return True

    return False
