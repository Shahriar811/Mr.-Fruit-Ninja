"""
main.py — Entry point for Hand-Tracked Fruit Ninja.
Initializes all systems, runs the main game loop at 60 FPS,
and handles clean shutdown.
"""

import sys
import time

import pygame

from constants import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, WINDOW_TITLE
from hand_tracker import HandTracker
from game import Game


def main():
    # ── Initialize Pygame ──────────────────────────────────────
    pygame.init()
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    pygame.display.set_caption(WINDOW_TITLE)

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    # ── Initialize Hand Tracker ────────────────────────────────
    tracker = HandTracker()
    camera_ok = tracker.start()
    use_mouse = not camera_ok

    if camera_ok:
        print("[main] Camera detected - using hand tracking!")
    else:
        print("[main] No camera - using mouse input.")

    # ── Initialize Game ────────────────────────────────────────
    game = Game(screen, tracker, use_mouse)

    # ── Fullscreen toggle state ────────────────────────────────
    fullscreen = False

    # ── Main Loop ──────────────────────────────────────────────
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0  # Delta time in seconds
        dt = min(dt, 0.05)  # Clamp to avoid spiral of death

        # ── Events ─────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    if fullscreen:
                        screen = pygame.display.set_mode(
                            (SCREEN_WIDTH, SCREEN_HEIGHT),
                            pygame.FULLSCREEN
                        )
                    else:
                        screen = pygame.display.set_mode(
                            (SCREEN_WIDTH, SCREEN_HEIGHT)
                        )
                    game.screen = screen

        # ── Get Finger Position ────────────────────────────
        finger_pos = None
        if use_mouse:
            # Mouse fallback
            buttons = pygame.mouse.get_pressed()
            if buttons[0]:  # Left click held
                mx, my = pygame.mouse.get_pos()
                finger_pos = (mx, my)
            else:
                # Still track position for menu (hover to start)
                mx, my = pygame.mouse.get_pos()
                # Only use mouse position if it has moved recently
                finger_pos = (mx, my)
        else:
            finger_pos = tracker.get_position()

        # ── Update ─────────────────────────────────────────
        game.update_finger(finger_pos)
        game.update(dt)

        # ── Draw ───────────────────────────────────────────
        game.draw()
        pygame.display.flip()

    # ── Cleanup ────────────────────────────────────────────────
    print("[main] Shutting down...")
    tracker.stop()
    pygame.mixer.quit()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
