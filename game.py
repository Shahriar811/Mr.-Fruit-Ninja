"""
game.py — Core game state manager.
Handles game states (MENU, PLAYING, GAME_OVER), fruit spawning,
collision detection, scoring, combos, and HUD rendering.
"""

import math
import random
import time

import pygame

from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    GRAVITY, FRUIT_MIN_VY, FRUIT_MAX_VY, FRUIT_MIN_VX, FRUIT_MAX_VX,
    SPAWN_INTERVAL_START, SPAWN_INTERVAL_MIN, SPAWN_RAMP_TIME,
    SPAWN_BATCH_MIN, SPAWN_BATCH_MAX_START, SPAWN_BATCH_MAX_END,
    BOMB_CHANCE_START, BOMB_CHANCE_MAX,
    MAX_LIVES, COMBO_WINDOW, MISS_ZONE_Y,
    SHAKE_SLICE_INTENSITY, SHAKE_SLICE_DURATION,
    SHAKE_BOMB_INTENSITY, SHAKE_BOMB_DURATION,
    BG_COLOR_TOP, BG_COLOR_BOTTOM,
    HUD_FONT_SIZE, HUD_COMBO_FONT_SIZE,
    HUD_COLOR, HUD_COMBO_COLOR, HUD_HEART_COLOR, HUD_HEART_LOST_COLOR,
    TITLE_FONT_SIZE, SUBTITLE_FONT_SIZE, GAMEOVER_FONT_SIZE,
)
import numpy as np
from fruit import Fruit, FruitHalf, Bomb, create_fruit_halves
from particles import ParticleSystem
from blade_trail import BladeTrail
from screen_shake import ScreenShake
from sounds import SoundManager


# Game states
STATE_MENU = 0
STATE_TIME_SELECT = 1
STATE_PLAYING = 2
STATE_GAME_OVER = 3


class Game:
    """Core game manager."""

    def __init__(self, screen: pygame.Surface, tracker=None, use_mouse: bool = True):
        self.screen = screen
        self.state = STATE_MENU
        self.tracker = tracker
        self.use_mouse = use_mouse

        # Create a render surface (we blit this with shake offset)
        self.render_surface = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )

        # Sub-systems
        self.particles = ParticleSystem()
        self.blade_trail = BladeTrail()
        self.screen_shake = ScreenShake()
        self.sounds = SoundManager()

        # Background surface (gradient, pre-rendered)
        self.bg_surface = self._create_gradient_bg()

        # Camera background surface (cached)
        self._camera_surface = None

        # Fonts
        self.font = pygame.font.SysFont("Segoe UI", HUD_FONT_SIZE, bold=True)
        self.combo_font = pygame.font.SysFont("Segoe UI", HUD_COMBO_FONT_SIZE, bold=True)
        self.title_font = pygame.font.SysFont("Segoe UI", TITLE_FONT_SIZE, bold=True)
        self.subtitle_font = pygame.font.SysFont("Segoe UI", SUBTITLE_FONT_SIZE)
        self.gameover_font = pygame.font.SysFont("Segoe UI", GAMEOVER_FONT_SIZE, bold=True)
        self.timer_font = pygame.font.SysFont("Segoe UI", 72, bold=True)
        self.time_option_font = pygame.font.SysFont("Segoe UI", 48, bold=True)
        self.time_label_font = pygame.font.SysFont("Segoe UI", 28)

        # Game state
        self.score = 0
        self.best_score = 0
        self.lives = MAX_LIVES
        self.combo = 0
        self.last_slice_time = 0.0
        self.game_start_time = 0.0
        self.game_over_time = 0.0

        # Timer settings
        self.game_duration = 30  # default 30 seconds
        self.time_remaining = 0.0
        self.time_options = [10, 20, 30]
        self.selected_time_index = 2  # default to 30s
        self._time_btn_rects = []  # clickable regions for time buttons
        self._time_hover_index = -1  # which button is hovered
        self._time_select_entered = 0.0  # when we entered time select

        # Fruit lists
        self.fruits: list[Fruit] = []
        self.fruit_halves: list[FruitHalf] = []

        # Spawner
        self.last_spawn_time = 0.0
        self.spawn_interval = SPAWN_INTERVAL_START

        # Finger tracking
        self.finger_pos = None
        self.prev_finger_pos = None

        # Visual state
        self._flash_alpha = 0
        self._menu_pulse = 0.0

        # Track if hand is detected (for menu)
        self._hand_detected = False
        self._hand_detect_time = 0.0

    def _create_gradient_bg(self) -> pygame.Surface:
        """Create a vertical gradient background."""
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT):
            t = y / SCREEN_HEIGHT
            r = int(BG_COLOR_TOP[0] + (BG_COLOR_BOTTOM[0] - BG_COLOR_TOP[0]) * t)
            g = int(BG_COLOR_TOP[1] + (BG_COLOR_BOTTOM[1] - BG_COLOR_TOP[1]) * t)
            b = int(BG_COLOR_TOP[2] + (BG_COLOR_BOTTOM[2] - BG_COLOR_TOP[2]) * t)
            pygame.draw.line(surf, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        return surf

    def start_game(self):
        """Transition from time select to playing."""
        self.state = STATE_PLAYING
        self.score = 0
        self.lives = MAX_LIVES
        self.combo = 0
        self.last_slice_time = 0.0
        self.game_start_time = time.time()
        self.time_remaining = self.game_duration
        self.fruits.clear()
        self.fruit_halves.clear()
        self.particles.particles.clear()
        self.blade_trail.clear()
        self.last_spawn_time = time.time()
        self.spawn_interval = SPAWN_INTERVAL_START

    def game_over(self):
        """Transition to game over state."""
        self.state = STATE_GAME_OVER
        self.game_over_time = time.time()
        if self.score > self.best_score:
            self.best_score = self.score
        self.sounds.play_gameover()
        self._flash_alpha = 255

    def update_finger(self, pos: tuple | None):
        """Update finger position from hand tracker or mouse."""
        self.prev_finger_pos = self.finger_pos

        if pos is not None:
            self.finger_pos = pos
            self.blade_trail.add_point(pos[0], pos[1])

            # Track hand detection for menu
            if not self._hand_detected:
                self._hand_detected = True
                self._hand_detect_time = time.time()
        else:
            # Don't immediately lose the finger — keep last known position
            pass

    def update(self, dt: float):
        """Main update tick."""
        # Update sub-systems
        self.blade_trail.update()
        self.particles.update(dt)
        self.screen_shake.update()

        # Update fruit halves
        for half in self.fruit_halves:
            half.update(dt)
        self.fruit_halves = [h for h in self.fruit_halves if h.alive]

        # Fade flash
        if self._flash_alpha > 0:
            self._flash_alpha = max(0, self._flash_alpha - 600 * dt)

        # Menu pulse animation
        self._menu_pulse += dt * 3.0

        if self.state == STATE_MENU:
            self._update_menu(dt)
        elif self.state == STATE_TIME_SELECT:
            self._update_time_select(dt)
        elif self.state == STATE_PLAYING:
            self._update_playing(dt)
        elif self.state == STATE_GAME_OVER:
            self._update_game_over(dt)

    def _update_menu(self, dt: float):
        """Menu state: wait for hand to trigger start."""
        if self._hand_detected and time.time() - self._hand_detect_time > 1.0:
            self.state = STATE_TIME_SELECT
            self._time_select_entered = time.time()
            self._hand_detected = False
            self._hand_detect_time = 0.0

    def _update_time_select(self, dt: float):
        """Time selection state: player hovers over a time option to select it."""
        if self.finger_pos is None:
            self._time_hover_index = -1
            return

        fx, fy = self.finger_pos
        self._time_hover_index = -1

        for i, rect in enumerate(self._time_btn_rects):
            if rect.collidepoint(fx, fy):
                self._time_hover_index = i
                break

        # If hovering on a button, select it and start after a brief dwell
        if self._time_hover_index >= 0:
            self.selected_time_index = self._time_hover_index
            self.game_duration = self.time_options[self.selected_time_index]
            # Start game after brief hover
            if not hasattr(self, '_hover_start_time') or self._last_hover_index != self._time_hover_index:
                self._hover_start_time = time.time()
                self._last_hover_index = self._time_hover_index
            elif time.time() - self._hover_start_time > 1.5:
                self.start_game()
        else:
            self._hover_start_time = time.time()
            self._last_hover_index = -1

    def _update_playing(self, dt: float):
        """Playing state: spawn fruits, check collisions, update score."""
        now = time.time()
        elapsed = now - self.game_start_time

        # ── Timer countdown ──
        self.time_remaining = max(0, self.game_duration - elapsed)
        if self.time_remaining <= 0:
            # Time's up — game over (not a death, just time ran out)
            self.game_over()
            return

        # ── Difficulty ramp (scaled to game duration) ──
        ramp_time = min(SPAWN_RAMP_TIME, self.game_duration * 2)
        difficulty = min(1.0, elapsed / ramp_time)
        self.spawn_interval = SPAWN_INTERVAL_START + \
            (SPAWN_INTERVAL_MIN - SPAWN_INTERVAL_START) * difficulty
        max_batch = int(SPAWN_BATCH_MAX_START +
                        (SPAWN_BATCH_MAX_END - SPAWN_BATCH_MAX_START) * difficulty)
        bomb_chance = BOMB_CHANCE_START + \
            (BOMB_CHANCE_MAX - BOMB_CHANCE_START) * difficulty

        # ── Spawn fruits ──
        if now - self.last_spawn_time >= self.spawn_interval:
            self.last_spawn_time = now
            batch = random.randint(SPAWN_BATCH_MIN, max_batch)
            for _ in range(batch):
                self._spawn_fruit(bomb_chance)

        # ── Update fruits ──
        for fruit in self.fruits:
            fruit.update(dt)

        # ── Check for missed fruits (just remove them, no life penalty in timed mode) ──
        for fruit in self.fruits:
            if not fruit.alive:
                continue
            if fruit.y > MISS_ZONE_Y and fruit.vy > 0:
                fruit.alive = False

        self.fruits = [f for f in self.fruits if f.alive]

        # ── Check slice collisions ──
        if self.blade_trail.has_points and self.finger_pos and self.prev_finger_pos:
            line = self.blade_trail.get_last_two()
            if line:
                p1, p2 = line
                sliced_any = False
                for fruit in self.fruits:
                    if fruit.check_collision(p1, p2):
                        self._slice_fruit(fruit, p1, p2)
                        sliced_any = True

                if sliced_any:
                    # Reset combo timer
                    if now - self.last_slice_time < COMBO_WINDOW:
                        self.combo += 1
                        if self.combo >= 3:
                            self.sounds.play_combo()
                    else:
                        self.combo = 1
                    self.last_slice_time = now

        # ── Decay combo ──
        if now - self.last_slice_time > COMBO_WINDOW:
            self.combo = 0

    def _spawn_fruit(self, bomb_chance: float):
        """Spawn a single fruit from the top of the screen."""
        # Random position along top
        x = random.uniform(SCREEN_WIDTH * 0.10, SCREEN_WIDTH * 0.90)
        y = -50

        # Fall velocity (downward)
        vx = random.uniform(FRUIT_MIN_VX, FRUIT_MAX_VX)
        vy = random.uniform(FRUIT_MIN_VY, FRUIT_MAX_VY)

        if random.random() < bomb_chance:
            self.fruits.append(Bomb(x, y, vx, vy))
        else:
            self.fruits.append(Fruit(x, y, vx, vy))

    def _slice_fruit(self, fruit: Fruit, p1: tuple, p2: tuple):
        """Handle a fruit being sliced."""
        fruit.sliced = True
        fruit.alive = False

        if fruit.is_bomb:
            # BOMB HIT — game over!
            self.screen_shake.trigger(SHAKE_BOMB_INTENSITY, SHAKE_BOMB_DURATION)
            self.sounds.play_bomb()
            self.particles.spawn_burst(fruit.x, fruit.y, (255, 100, 30), 30)
            self.particles.spawn_burst(fruit.x, fruit.y, (100, 100, 100), 20)
            self._flash_alpha = 255
            self.game_over()
            return

        # Score
        self.score += 1
        if self.combo >= 2:
            self.score += self.combo  # bonus points for combo

        # Effects
        self.screen_shake.trigger(SHAKE_SLICE_INTENSITY, SHAKE_SLICE_DURATION)
        self.sounds.play_slice()
        self.sounds.play_splat()

        # Juice particles
        juice_color = fruit.get_juice_color()
        self.particles.spawn_burst(fruit.x, fruit.y, juice_color)

        # Create halves
        direction = (p2[0] - p1[0], p2[1] - p1[1])
        halves = create_fruit_halves(fruit, direction)
        self.fruit_halves.extend(halves)

    def _update_game_over(self, dt: float):
        """Game over state: wait for hand gesture to restart."""
        if self._hand_detected:
            if time.time() - self.game_over_time > 2.0:
                # Allow restart after 2 seconds — go to time select
                if self.finger_pos:
                    self._hand_detected = False
                    self._hand_detect_time = 0.0
                    self.state = STATE_TIME_SELECT
                    self._time_select_entered = time.time()

    def draw(self):
        """Render everything to the screen."""
        surf = self.render_surface
        shake_offset = self.screen_shake.offset

        # Background
        surf.blit(self.bg_surface, (0, 0))

        if self.state == STATE_MENU:
            self._draw_menu(surf)
        elif self.state == STATE_TIME_SELECT:
            self._draw_camera_bg(surf)
            self._draw_time_select(surf)
        elif self.state == STATE_PLAYING:
            self._draw_camera_bg(surf)
            self._draw_playing(surf, shake_offset)
        elif self.state == STATE_GAME_OVER:
            self._draw_camera_bg(surf)
            self._draw_game_over(surf, shake_offset)

        # Flash overlay (bomb hit)
        if self._flash_alpha > 0:
            flash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            flash.fill((255, 200, 100, int(self._flash_alpha)))
            surf.blit(flash, (0, 0))

        # Blit render surface to screen
        self.screen.blit(surf, (0, 0))

    def _draw_menu(self, surf: pygame.Surface):
        """Draw the menu screen."""
        # Title with glow effect
        pulse = 0.5 + 0.5 * math.sin(self._menu_pulse)
        title_color = (
            int(255 * (0.8 + 0.2 * pulse)),
            int(200 * (0.6 + 0.4 * pulse)),
            int(50 + 50 * pulse),
        )

        title = self.title_font.render("FRUIT NINJA", True, title_color)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        surf.blit(title, title_rect)

        # Subtitle with hand tracking indicator
        sub_alpha = int(128 + 127 * math.sin(self._menu_pulse * 1.5))
        subtitle_text = "✋ Show your hand to the camera to start!"
        subtitle = self.subtitle_font.render(subtitle_text, True,
                                             (200, 200, 255))
        subtitle.set_alpha(sub_alpha)
        sub_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2,
                                             SCREEN_HEIGHT // 2 + 30))
        surf.blit(subtitle, sub_rect)

        # Controls info
        info_lines = [
            "Move your INDEX FINGER to slice fruits",
            "Avoid the BOMBS 💣",
            "Don't let fruits fall!",
        ]
        for i, line in enumerate(info_lines):
            info = self.subtitle_font.render(line, True, (150, 150, 180))
            info_rect = info.get_rect(center=(SCREEN_WIDTH // 2,
                                              SCREEN_HEIGHT // 2 + 100 + i * 40))
            surf.blit(info, info_rect)

        # Best score
        if self.best_score > 0:
            best = self.font.render(f"Best: {self.best_score}", True,
                                    HUD_COMBO_COLOR)
            best_rect = best.get_rect(center=(SCREEN_WIDTH // 2,
                                              SCREEN_HEIGHT - 80))
            surf.blit(best, best_rect)

        # Mouse fallback hint
        mouse_hint = self.subtitle_font.render(
            "Mouse also works if no camera detected", True, (100, 100, 120))
        mouse_rect = mouse_hint.get_rect(center=(SCREEN_WIDTH // 2,
                                                  SCREEN_HEIGHT - 35))
        surf.blit(mouse_hint, mouse_rect)

        # Draw blade trail on menu too
        self.blade_trail.draw(surf)

    def _draw_camera_bg(self, surf: pygame.Surface):
        """Draw the webcam feed as the background with a dark overlay."""
        frame = None
        if self.tracker and not self.use_mouse:
            frame = self.tracker.get_frame()

        if frame is not None:
            try:
                # frame is RGB numpy array (h, w, 3)
                # Transpose from (h, w, 3) to pygame surface
                cam_surf = pygame.surfarray.make_surface(
                    np.transpose(frame, (1, 0, 2))
                )
                # Scale to screen size
                cam_surf = pygame.transform.scale(
                    cam_surf, (SCREEN_WIDTH, SCREEN_HEIGHT)
                )
                surf.blit(cam_surf, (0, 0))
                self._camera_surface = cam_surf
            except Exception:
                surf.blit(self.bg_surface, (0, 0))
        elif self._camera_surface is not None:
            # Use last known frame
            surf.blit(self._camera_surface, (0, 0))
        else:
            surf.blit(self.bg_surface, (0, 0))

        # Dark semi-transparent overlay so game elements are visible
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        surf.blit(overlay, (0, 0))

    def _draw_time_select(self, surf: pygame.Surface):
        """Draw the time selection screen."""
        # Title
        title = self.title_font.render("SELECT TIME", True, (255, 220, 80))
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4))
        surf.blit(title, title_rect)

        # Subtitle
        sub = self.subtitle_font.render(
            "Hover over a time to select and start", True, (200, 200, 255)
        )
        pulse = int(128 + 127 * math.sin(self._menu_pulse * 1.5))
        sub.set_alpha(pulse)
        sub_rect = sub.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4 + 70))
        surf.blit(sub, sub_rect)

        # Time option buttons
        btn_width = 200
        btn_height = 120
        gap = 60
        total_width = len(self.time_options) * btn_width + (len(self.time_options) - 1) * gap
        start_x = (SCREEN_WIDTH - total_width) // 2
        btn_y = SCREEN_HEIGHT // 2 - btn_height // 2 + 20

        self._time_btn_rects = []

        for i, t in enumerate(self.time_options):
            bx = start_x + i * (btn_width + gap)
            rect = pygame.Rect(bx, btn_y, btn_width, btn_height)
            self._time_btn_rects.append(rect)

            is_hover = (i == self._time_hover_index)
            is_selected = (i == self.selected_time_index)

            # Button background with glassmorphism
            btn_surf = pygame.Surface((btn_width, btn_height), pygame.SRCALPHA)
            if is_hover:
                # Bright glow when hovered
                btn_surf.fill((255, 220, 80, 60))
                border_color = (255, 220, 80)
                text_color = (255, 255, 255)
                # Draw hover progress bar
                if hasattr(self, '_hover_start_time') and self._last_hover_index == i:
                    progress = min(1.0, (time.time() - self._hover_start_time) / 1.5)
                    bar_width = int(btn_width * progress)
                    pygame.draw.rect(btn_surf, (255, 220, 80, 100),
                                     (0, btn_height - 8, bar_width, 8))
            elif is_selected:
                btn_surf.fill((100, 180, 255, 40))
                border_color = (100, 180, 255)
                text_color = (200, 220, 255)
            else:
                btn_surf.fill((255, 255, 255, 20))
                border_color = (150, 150, 180)
                text_color = (180, 180, 200)

            surf.blit(btn_surf, rect)

            # Border
            pygame.draw.rect(surf, border_color, rect, 3, border_radius=15)

            # Time text
            time_text = self.time_option_font.render(f"{t}s", True, text_color)
            time_rect = time_text.get_rect(center=(rect.centerx, rect.centery - 10))
            surf.blit(time_text, time_rect)

            # Label
            label = self.time_label_font.render("seconds", True,
                                                (*text_color[:3],))
            label_rect = label.get_rect(center=(rect.centerx, rect.centery + 30))
            surf.blit(label, label_rect)

        # Finger cursor indicator
        if self.finger_pos:
            fx, fy = int(self.finger_pos[0]), int(self.finger_pos[1])
            pygame.draw.circle(surf, (255, 255, 255, 180), (fx, fy), 15, 3)
            pygame.draw.circle(surf, (255, 220, 80, 100), (fx, fy), 8)

        # Blade trail
        self.blade_trail.draw(surf)

    def _draw_playing(self, surf: pygame.Surface, offset: tuple):
        """Draw the playing state."""
        # Fruit halves (behind active fruits)
        for half in self.fruit_halves:
            half.draw(surf, offset)

        # Active fruits
        for fruit in self.fruits:
            fruit.draw(surf, offset)

        # Particles
        self.particles.draw(surf, offset)

        # Blade trail (on top)
        self.blade_trail.draw(surf)

        # HUD
        self._draw_hud(surf)

    def _draw_hud(self, surf: pygame.Surface):
        """Draw the heads-up display."""
        # Score (top-left)
        score_text = self.font.render(f"Score: {self.score}", True, HUD_COLOR)
        surf.blit(score_text, (20, 15))

        # Timer (top-center)
        secs = int(self.time_remaining)
        frac = self.time_remaining - secs

        # Timer color changes as time runs out
        if self.time_remaining <= 5:
            # Red pulsing when low
            pulse = 0.5 + 0.5 * math.sin(time.time() * 8)
            timer_color = (255, int(60 * pulse), int(60 * pulse))
            timer_scale = 1.0 + 0.08 * math.sin(time.time() * 8)
        elif self.time_remaining <= 10:
            timer_color = (255, 200, 50)
            timer_scale = 1.0
        else:
            timer_color = (255, 255, 255)
            timer_scale = 1.0

        timer_str = f"{secs}"
        timer_surf = self.timer_font.render(timer_str, True, timer_color)
        if timer_scale != 1.0:
            w = int(timer_surf.get_width() * timer_scale)
            h = int(timer_surf.get_height() * timer_scale)
            timer_surf = pygame.transform.scale(timer_surf, (w, h))
        timer_rect = timer_surf.get_rect(center=(SCREEN_WIDTH // 2, 40))
        surf.blit(timer_surf, timer_rect)

        # Timer bar underneath
        bar_width = 200
        bar_height = 6
        bar_x = SCREEN_WIDTH // 2 - bar_width // 2
        bar_y = 75
        fill_ratio = self.time_remaining / self.game_duration
        pygame.draw.rect(surf, (50, 50, 70), (bar_x, bar_y, bar_width, bar_height),
                         border_radius=3)
        fill_w = int(bar_width * fill_ratio)
        if fill_ratio > 0.5:
            bar_color = (80, 220, 120)
        elif fill_ratio > 0.2:
            bar_color = (255, 200, 50)
        else:
            bar_color = (255, 60, 60)
        pygame.draw.rect(surf, bar_color, (bar_x, bar_y, fill_w, bar_height),
                         border_radius=3)

        # Lives (top-right) — heart icons
        heart_x_start = SCREEN_WIDTH - 30
        for i in range(MAX_LIVES):
            hx = heart_x_start - i * 45
            if i < self.lives:
                color = HUD_HEART_COLOR
            else:
                color = HUD_HEART_LOST_COLOR
            self._draw_heart(surf, hx, 30, 15, color)

        # Combo counter (center-top, fades in/out)
        if self.combo >= 2:
            combo_text = f"×{self.combo} COMBO!"
            combo_surf = self.combo_font.render(combo_text, True, HUD_COMBO_COLOR)

            # Pulse effect
            scale = 1.0 + 0.1 * math.sin(time.time() * 10)
            w = int(combo_surf.get_width() * scale)
            h = int(combo_surf.get_height() * scale)
            combo_scaled = pygame.transform.scale(combo_surf, (w, h))

            rect = combo_scaled.get_rect(center=(SCREEN_WIDTH // 2, 55))
            surf.blit(combo_scaled, rect)

    def _draw_heart(self, surf: pygame.Surface, cx: int, cy: int,
                    size: int, color: tuple):
        """Draw a simple heart shape."""
        # Two circles and a triangle
        r = size // 2
        pygame.draw.circle(surf, color, (cx - r + 2, cy), r)
        pygame.draw.circle(surf, color, (cx + r - 2, cy), r)
        points = [
            (cx - size, cy + 2),
            (cx + size, cy + 2),
            (cx, cy + size + r),
        ]
        pygame.draw.polygon(surf, color, points)

    def _draw_game_over(self, surf: pygame.Surface, offset: tuple):
        """Draw the game over screen."""
        # Still show remaining elements
        for half in self.fruit_halves:
            half.draw(surf, offset)
        self.particles.draw(surf, offset)

        # Dark overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surf.blit(overlay, (0, 0))

        # GAME OVER text
        go_text = self.gameover_font.render("GAME OVER", True, (220, 50, 50))
        go_rect = go_text.get_rect(center=(SCREEN_WIDTH // 2,
                                           SCREEN_HEIGHT // 3))
        surf.blit(go_text, go_rect)

        # Final score
        score_text = self.title_font.render(f"{self.score}", True, HUD_COLOR)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2,
                                                 SCREEN_HEIGHT // 2))
        surf.blit(score_text, score_rect)

        score_label = self.font.render("FINAL SCORE", True, (180, 180, 200))
        label_rect = score_label.get_rect(center=(SCREEN_WIDTH // 2,
                                                  SCREEN_HEIGHT // 2 - 70))
        surf.blit(score_label, label_rect)

        # Best score
        if self.best_score > 0:
            best_text = self.font.render(f"Best: {self.best_score}", True,
                                         HUD_COMBO_COLOR)
            best_rect = best_text.get_rect(center=(SCREEN_WIDTH // 2,
                                                   SCREEN_HEIGHT // 2 + 70))
            surf.blit(best_text, best_rect)

        # Restart hint
        elapsed = time.time() - self.game_over_time
        if elapsed > 2.0:
            pulse = int(128 + 127 * math.sin(self._menu_pulse * 2))
            restart = self.subtitle_font.render(
                "✋ Show your hand to play again", True,
                (200, 200, 255))
            restart.set_alpha(pulse)
            restart_rect = restart.get_rect(center=(SCREEN_WIDTH // 2,
                                                    SCREEN_HEIGHT * 3 // 4))
            surf.blit(restart, restart_rect)

        # Blade trail
        self.blade_trail.draw(surf)
