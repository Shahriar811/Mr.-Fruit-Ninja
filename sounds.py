"""
sounds.py — Procedural sound effect generation using NumPy + Pygame mixer.
All sounds are synthesized at startup — no audio files needed.
"""

import numpy as np
import pygame


SAMPLE_RATE = 44100


def _make_sound(samples: np.ndarray) -> pygame.mixer.Sound:
    """Convert a float64 numpy array (-1..1) into a pygame Sound object."""
    # Clip and convert to 16-bit signed integers
    samples = np.clip(samples, -1.0, 1.0)
    audio = (samples * 32767).astype(np.int16)
    # Pygame mixer expects a 2D array (N, channels) for stereo
    # Duplicate mono signal into both channels
    stereo = np.column_stack((audio, audio))
    return pygame.sndarray.make_sound(stereo)


def _envelope(length: int, attack: float = 0.01, release: float = 0.8) -> np.ndarray:
    """Create an amplitude envelope with attack and release phases."""
    env = np.ones(length, dtype=np.float64)
    attack_len = int(length * attack)
    release_len = int(length * release)
    if attack_len > 0:
        env[:attack_len] = np.linspace(0, 1, attack_len)
    if release_len > 0:
        env[-release_len:] = np.linspace(1, 0, release_len)
    return env


def _sine(freq: float, duration: float) -> np.ndarray:
    """Generate a sine wave."""
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    return np.sin(2 * np.pi * freq * t)


def _noise(duration: float) -> np.ndarray:
    """Generate white noise."""
    length = int(SAMPLE_RATE * duration)
    return np.random.uniform(-1, 1, length)


def _sweep(freq_start: float, freq_end: float, duration: float) -> np.ndarray:
    """Generate a frequency sweep (chirp)."""
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    freqs = np.linspace(freq_start, freq_end, len(t))
    phase = 2 * np.pi * np.cumsum(freqs) / SAMPLE_RATE
    return np.sin(phase)


def generate_slice_sound() -> pygame.mixer.Sound:
    """Short bright sweep — the satisfying 'slice' sound."""
    duration = 0.12
    wave = _sweep(800, 1400, duration) * 0.6
    wave += _noise(duration) * 0.15
    wave *= _envelope(len(wave), attack=0.01, release=0.6)
    return _make_sound(wave)


def generate_splat_sound() -> pygame.mixer.Sound:
    """Wet splat — noise burst with quick decay."""
    duration = 0.1
    wave = _noise(duration) * 0.7
    # Simple low-pass feel: average adjacent samples
    wave = np.convolve(wave, np.ones(5) / 5, mode='same')
    wave *= _envelope(len(wave), attack=0.005, release=0.85)
    return _make_sound(wave)


def generate_whoosh_sound() -> pygame.mixer.Sound:
    """Blade movement whoosh."""
    duration = 0.18
    wave = _noise(duration) * 0.3
    wave *= _sweep(200, 600, duration) * 0.5
    wave *= _envelope(len(wave), attack=0.1, release=0.7)
    return _make_sound(wave)


def generate_bomb_sound() -> pygame.mixer.Sound:
    """Deep boom explosion."""
    duration = 0.45
    wave = _sine(80, duration) * 0.8
    wave += _sine(50, duration) * 0.5
    wave += _noise(duration) * 0.4
    wave *= _envelope(len(wave), attack=0.01, release=0.9)
    return _make_sound(wave)


def generate_combo_sound() -> pygame.mixer.Sound:
    """Rising arpeggio for combo hits."""
    notes = [523, 659, 784]  # C5, E5, G5
    note_dur = 0.07
    segments = []
    for freq in notes:
        seg = _sine(freq, note_dur) * 0.5
        seg *= _envelope(len(seg), attack=0.05, release=0.5)
        segments.append(seg)
    wave = np.concatenate(segments)
    return _make_sound(wave)


def generate_miss_sound() -> pygame.mixer.Sound:
    """Sad descending tone for losing a life."""
    duration = 0.3
    wave = _sweep(400, 150, duration) * 0.5
    wave *= _envelope(len(wave), attack=0.01, release=0.8)
    return _make_sound(wave)


def generate_gameover_sound() -> pygame.mixer.Sound:
    """Dramatic descending sequence for game over."""
    notes = [523, 440, 349, 262]  # C5, A4, F4, C4
    note_dur = 0.2
    segments = []
    for freq in notes:
        seg = _sine(freq, note_dur) * 0.5
        seg += _sine(freq * 0.5, note_dur) * 0.3  # octave below
        seg *= _envelope(len(seg), attack=0.02, release=0.7)
        segments.append(seg)
    wave = np.concatenate(segments)
    return _make_sound(wave)


class SoundManager:
    """Pre-generates and manages all game sounds."""

    def __init__(self):
        self.slice = generate_slice_sound()
        self.splat = generate_splat_sound()
        self.whoosh = generate_whoosh_sound()
        self.bomb = generate_bomb_sound()
        self.combo = generate_combo_sound()
        self.miss = generate_miss_sound()
        self.gameover = generate_gameover_sound()

        # Set volumes
        self.slice.set_volume(0.6)
        self.splat.set_volume(0.5)
        self.whoosh.set_volume(0.3)
        self.bomb.set_volume(0.8)
        self.combo.set_volume(0.5)
        self.miss.set_volume(0.6)
        self.gameover.set_volume(0.7)

    def play_slice(self):
        self.slice.play()

    def play_splat(self):
        self.splat.play()

    def play_whoosh(self):
        self.whoosh.play()

    def play_bomb(self):
        self.bomb.play()

    def play_combo(self):
        self.combo.play()

    def play_miss(self):
        self.miss.play()

    def play_gameover(self):
        self.gameover.play()
