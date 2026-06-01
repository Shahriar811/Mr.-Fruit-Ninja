"""
hand_tracker.py — Threaded webcam hand tracking with MediaPipe Tasks API.
Runs camera capture and hand detection in a separate daemon thread,
pushing index finger coordinates to a queue for the game loop.
Falls back to mouse input if no camera is available.
"""

import os
import queue
import threading
import time
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    CAMERA_INDEX, HAND_DETECTION_CONFIDENCE,
    HAND_TRACKING_CONFIDENCE, HAND_MAX_HANDS,
)

# Model file name
MODEL_FILENAME = "hand_landmarker.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task"


def _ensure_model():
    """Download the hand landmarker model if not present."""
    if os.path.exists(MODEL_FILENAME):
        return True
    print(f"[HandTracker] Downloading hand landmarker model...")
    try:
        urllib.request.urlretrieve(MODEL_URL, MODEL_FILENAME)
        print(f"[HandTracker] Model downloaded successfully.")
        return True
    except Exception as e:
        print(f"[HandTracker] Failed to download model: {e}")
        return False


class HandTracker:
    """Threaded hand tracker using MediaPipe Tasks API."""

    def __init__(self):
        self._queue = queue.Queue(maxsize=2)
        self._thread = None
        self._running = False
        self._camera_available = False
        self._lock = threading.Lock()
        self._last_position = None
        self._last_frame = None  # latest camera frame (BGR numpy array)

    def start(self) -> bool:
        """Start the hand tracking thread. Returns True if camera is available."""
        # Ensure model is downloaded
        if not _ensure_model():
            print("[HandTracker] No model available — falling back to mouse input.")
            self._camera_available = False
            return False

        # Test camera availability
        cap = cv2.VideoCapture(CAMERA_INDEX)
        if cap.isOpened():
            cap.release()
            self._camera_available = True
            self._running = True
            self._thread = threading.Thread(target=self._tracking_loop, daemon=True)
            self._thread.start()
            return True
        else:
            cap.release()
            self._camera_available = False
            print("[HandTracker] No camera detected — falling back to mouse input.")
            return False

    def _tracking_loop(self):
        """Main tracking loop — runs in a daemon thread."""
        cap = cv2.VideoCapture(CAMERA_INDEX)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Create HandLandmarker using the Tasks API (VIDEO mode for frame-by-frame)
        base_options = mp_python.BaseOptions(
            model_asset_path=MODEL_FILENAME
        )
        options = mp_vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=HAND_MAX_HANDS,
            min_hand_detection_confidence=HAND_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=HAND_TRACKING_CONFIDENCE,
            min_tracking_confidence=HAND_TRACKING_CONFIDENCE,
        )
        landmarker = mp_vision.HandLandmarker.create_from_options(options)

        frame_timestamp_ms = 0

        while self._running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.01)
                continue

            # Mirror the frame horizontally so it feels like a mirror
            frame = cv2.flip(frame, 1)

            # Convert BGR → RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Store the latest frame for rendering
            with self._lock:
                self._last_frame = rgb_frame

            # Create MediaPipe Image
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

            # Detect with increasing timestamp
            frame_timestamp_ms += 33  # ~30 fps
            try:
                results = landmarker.detect_for_video(mp_image, frame_timestamp_ms)
            except Exception:
                continue

            if results.hand_landmarks:
                hand = results.hand_landmarks[0]
                # Landmark 8 = INDEX_FINGER_TIP
                tip = hand[8]

                # Since we already flipped the frame, use tip.x directly
                x = tip.x * SCREEN_WIDTH
                y = tip.y * SCREEN_HEIGHT

                # Push to queue (non-blocking, drop old if full)
                try:
                    self._queue.put_nowait((x, y, time.time()))
                except queue.Full:
                    try:
                        self._queue.get_nowait()
                    except queue.Empty:
                        pass
                    try:
                        self._queue.put_nowait((x, y, time.time()))
                    except queue.Full:
                        pass

        cap.release()
        landmarker.close()

    def get_position(self) -> tuple | None:
        """
        Get the latest finger position.
        Returns (x, y) or None if no hand detected.
        Non-blocking — returns the most recent position.
        """
        pos = None
        # Drain queue to get the latest position
        while True:
            try:
                data = self._queue.get_nowait()
                pos = (data[0], data[1])
            except queue.Empty:
                break

        if pos is not None:
            with self._lock:
                self._last_position = pos

        with self._lock:
            return self._last_position

    def get_frame(self):
        """
        Get the latest camera frame as an RGB numpy array.
        Returns None if no frame is available.
        """
        with self._lock:
            return self._last_frame

    def stop(self):
        """Stop the tracking thread."""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    @property
    def camera_available(self) -> bool:
        return self._camera_available
