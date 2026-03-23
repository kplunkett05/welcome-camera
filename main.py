#!/usr/bin/env python3
"""Welcome Camera — detects family members and greets them personally."""

import sys
import time

import cv2

from config import load_config, get_person
from motion import MotionDetector
from recognition import load_encodings, identify_faces
from info_fetcher import fetch_all
from greeter import build_greeting, build_unknown_greeting
from speaker import Speaker


def main():
    config = load_config()
    settings = config.settings

    encodings = load_encodings()
    if not encodings:
        print("WARNING: No face encodings found. Run enroll.py first to register faces.")
        print("The system will still detect motion but cannot identify anyone.")

    cap = cv2.VideoCapture(settings.camera_index)
    if not cap.isOpened():
        print(f"Error: Cannot open camera {settings.camera_index}")
        sys.exit(1)

    motion_detector = MotionDetector(threshold=settings.motion_threshold)
    speaker = Speaker(rate=settings.tts_rate, volume=settings.tts_volume)

    # Track last-seen time per person (persists across cooldowns)
    last_seen: dict[str, float] = {}
    # Cooldown to avoid re-greeting within a short window
    cooldowns: dict[str, float] = {}

    print("=" * 50)
    print("Welcome Camera System")
    print(f"  Registered faces: {list(encodings.keys()) if encodings else 'none'}")
    print(f"  Family members in config: {list(config.family.keys())}")
    print(f"  Cooldown: {settings.cooldown_seconds}s")
    print("=" * 50)
    print("Running... Press Ctrl+C to stop.\n")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[main] Frame read failed, retrying...")
                time.sleep(1)
                continue

            if not motion_detector.detect(frame):
                time.sleep(0.1)
                continue

            names = identify_faces(
                frame,
                encodings,
                resize_factor=settings.frame_resize_factor,
                tolerance=settings.face_tolerance,
            )

            if not names:
                time.sleep(0.1)
                continue

            now = time.time()
            for name in names:
                # Check cooldown
                last_greeted = cooldowns.get(name, 0)
                if now - last_greeted < settings.cooldown_seconds:
                    continue

                if name == "unknown":
                    if config.unknown.speak:
                        greeting = build_unknown_greeting()
                        print(f"[greeting] Unknown: {greeting}")
                        speaker.speak(greeting)
                        cooldowns[name] = now
                else:
                    person = get_person(config, name)
                    if not person:
                        print(f"[main] Face '{name}' recognized but not in config, skipping.")
                        continue

                    # Calculate how long they've been gone
                    minutes_gone = None
                    if name in last_seen:
                        minutes_gone = (now - last_seen[name]) / 60.0

                    print(f"[main] Recognized: {person.display_name} (gone {minutes_gone:.0f} min)" if minutes_gone else f"[main] Recognized: {person.display_name} (first today)")
                    info = fetch_all(person)
                    greeting = build_greeting(person.display_name, info, minutes_gone=minutes_gone)
                    print(f"[greeting] {greeting}")
                    speaker.speak(greeting)

                    last_seen[name] = now
                    cooldowns[name] = now

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        cap.release()
        print("Camera released. Goodbye!")


if __name__ == "__main__":
    main()
