import argparse
import os
import pickle
import time

import cv2
import numpy as np

from recognition import detect_faces, get_face_encodings

FACES_DIR = os.path.join("data", "faces")
ENCODINGS_PATH = os.path.join(FACES_DIR, "encodings.pkl")


def enroll(name: str, count: int = 10, camera_index: int = 0):
    person_dir = os.path.join(FACES_DIR, name)
    os.makedirs(person_dir, exist_ok=True)

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print("Error: Cannot open camera")
        return

    print(f"Enrolling '{name}' — capturing {count} face images (headless mode).")
    print("Auto-capturing every 3 seconds when a face is detected.")
    print("Press Ctrl+C to quit early.")
    print("Position your face in front of the camera now...\n")

    # Let camera warm up
    time.sleep(2)

    captured = 0

    while captured < count:
        ret, frame = cap.read()
        if not ret:
            continue

        # Check that a face is visible before saving
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        faces = detect_faces(rgb)
        if faces:
            img_path = os.path.join(person_dir, f"{captured + 1:02d}.jpg")
            cv2.imwrite(img_path, frame)
            captured += 1
            print(f"  Captured {captured}/{count}: {img_path}")
        else:
            print("  No face detected — adjusting...")

        # Wait between captures to get varied angles
        if captured < count:
            print("  Move your head slightly for the next capture...")
            time.sleep(3)

    cap.release()

    if captured == 0:
        print("No images captured. Aborting.")
        return

    print(f"\nComputing face encodings for {captured} images...")
    build_encodings(name, person_dir)
    print("Done! Encodings saved.")


def build_encodings(name: str, person_dir: str):
    """Compute encodings for one person and merge into encodings.pkl."""
    all_encodings = {}
    if os.path.exists(ENCODINGS_PATH):
        with open(ENCODINGS_PATH, "rb") as f:
            all_encodings = pickle.load(f)

    person_encodings = []
    for img_file in sorted(os.listdir(person_dir)):
        if not img_file.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        img_path = os.path.join(person_dir, img_file)
        image = cv2.imread(img_path)
        if image is None:
            print(f"  Could not read {img_file}, skipping.")
            continue
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        encs = get_face_encodings(rgb)
        if encs:
            person_encodings.append(encs[0])
            print(f"  Encoded: {img_file}")
        else:
            print(f"  No face found in {img_file}, skipping.")

    if person_encodings:
        all_encodings[name] = person_encodings
        os.makedirs(os.path.dirname(ENCODINGS_PATH), exist_ok=True)
        with open(ENCODINGS_PATH, "wb") as f:
            pickle.dump(all_encodings, f)
        print(f"  Saved {len(person_encodings)} encodings for '{name}'.")
    else:
        print(f"  Warning: No valid face encodings for '{name}'.")


def rebuild_all():
    """Rebuild encodings.pkl from all person directories."""
    if not os.path.exists(FACES_DIR):
        print("No faces directory found.")
        return

    all_encodings = {}
    for name in sorted(os.listdir(FACES_DIR)):
        person_dir = os.path.join(FACES_DIR, name)
        if not os.path.isdir(person_dir):
            continue
        print(f"Processing {name}...")
        person_encodings = []
        for img_file in sorted(os.listdir(person_dir)):
            if not img_file.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            img_path = os.path.join(person_dir, img_file)
            image = cv2.imread(img_path)
            if image is None:
                continue
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            encs = get_face_encodings(rgb)
            if encs:
                person_encodings.append(encs[0])
        if person_encodings:
            all_encodings[name] = person_encodings
            print(f"  {len(person_encodings)} encodings")

    with open(ENCODINGS_PATH, "wb") as f:
        pickle.dump(all_encodings, f)
    print(f"\nRebuilt encodings for {len(all_encodings)} people.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Enroll faces for the welcome camera")
    parser.add_argument("--name", type=str, help="Person's name (matches family_config.yaml key)")
    parser.add_argument("--count", type=int, default=10, help="Number of images to capture (default: 10)")
    parser.add_argument("--camera", type=int, default=0, help="Camera index (default: 0)")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild encodings from existing images")

    args = parser.parse_args()

    if args.rebuild:
        rebuild_all()
    elif args.name:
        enroll(args.name, args.count, args.camera)
    else:
        parser.print_help()
