"""
particles.py — Juice splatter particle system.
Spawns colorful particles when fruits are sliced for satisfying visual feedback.
"""

import math
import random
import time

import pygame

from constants import (
    PARTICLE_COUNT_MIN, PARTICLE_COUNT_MAX,
    PARTICLE_SPEED_MIN, PARTICLE_SPEED_MAX,
    PARTICLE_LIFETIME_MIN, PARTICLE_LIFETIME_MAX,
    PARTICLE_RADIUS_MIN, PARTICLE_RADIUS_MAX,
)


class Particle:
    """A single juice particle."""

    __slots__ = ('x', 'y', 'vx', 'vy', 'color', 'radius', 'max_radius',
                 'lifetime', 'birth_time', 'alive')

    def __init__(self, x: float, y: float, vx: float, vy: float,
                 color: tuple, radius: float, lifetime: float):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.radius = radius
        self.max_radius = radius
        self.lifetime = lifetime
        self.birth_time = time.time()
        self.alive = True

    def update(self, dt: float):
        """Update particle position and check lifetime."""
        if not self.alive:
            return

        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.vy += 0.15  # slight gravity on particles

        age = time.time() - self.birth_time
        progress = age / self.lifetime

        if progress >= 1.0:
            self.alive = False
            return

        # Shrink over lifetime
        self.radius = self.max_radius * (1.0 - progress)

    def draw(self, surface: pygame.Surface, offset: tuple = (0, 0)):
        """Draw the particle."""
        if not self.alive or self.radius < 1:
            return

        alpha = max(0, min(255, int(255 * (1.0 - (time.time() - self.birth_time) / self.lifetime))))

        # Draw with alpha using a temporary surface
        px = int(self.x) + offset[0]
        py = int(self.y) + offset[1]
        r = max(1, int(self.radius))

        if alpha > 200:
            # Fully opaque — draw directly for performance
            pygame.draw.circle(surface, self.color, (px, py), r)
        else:
            # Semi-transparent — use temp surface
            size = r * 2 + 2
            temp = pygame.Surface((size, size), pygame.SRCALPHA)
            c = (*self.color[:3], alpha)
            pygame.draw.circle(temp, c, (r + 1, r + 1), r)
            surface.blit(temp, (px - r - 1, py - r - 1))


class ParticleSystem:
    """Manages all active particles."""

    def __init__(self):
        self.particles: list[Particle] = []

    def spawn_burst(self, x: float, y: float, color: tuple, count: int = 0):
        """Spawn a burst of particles at the given position."""
        if count <= 0:
            count = random.randint(PARTICLE_COUNT_MIN, PARTICLE_COUNT_MAX)

        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(PARTICLE_SPEED_MIN, PARTICLE_SPEED_MAX)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            radius = random.uniform(PARTICLE_RADIUS_MIN, PARTICLE_RADIUS_MAX)
            lifetime = random.uniform(PARTICLE_LIFETIME_MIN, PARTICLE_LIFETIME_MAX)

            # Slightly vary the color for visual richness
            r = min(255, max(0, color[0] + random.randint(-30, 30)))
            g = min(255, max(0, color[1] + random.randint(-30, 30)))
            b = min(255, max(0, color[2] + random.randint(-30, 30)))

            self.particles.append(
                Particle(x, y, vx, vy, (r, g, b), radius, lifetime)
            )

    def update(self, dt: float):
        """Update all particles and remove dead ones."""
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]

    def draw(self, surface: pygame.Surface, offset: tuple = (0, 0)):
        """Draw all particles."""
        for p in self.particles:
            p.draw(surface, offset)

    @property
    def count(self) -> int:
        return len(self.particles)
