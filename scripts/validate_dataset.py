
import json
import os

DATASET_PATH = "dataset"

signs = ["HELLO", "THANK_YOU", "YES", "NO", "HELP"]

print("\nMED04 AI DATASET VALIDATION")
print("=" * 40)

total_files = 0
total_valid = 0

for sign in signs:
    folder = os.path.join(DATASET_PATH, sign)

    if not os.path.isdir(folder):
        print(f"{sign}: Folder missing")
        continue

    files = [f for f in os.listdir(folder) if f.endswith(".json")]

    valid_files = 0

    for filename in files:
        path = os.path.join(folder, filename)

        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)

            frames = data.get("frames", [])

            valid_frames = 0

            for frame in frames:
                hands = frame.get("landmarks", [])

                if any(
                    isinstance(hand, list) and len(hand) == 21
                    for hand in hands
                ):
                    valid_frames += 1

            if valid_frames >= 5:
                valid_files += 1

        except (json.JSONDecodeError, OSError, TypeError):
            print(f"Invalid JSON: {filename}")

    total_files += len(files)
    total_valid += valid_files

    print(f"{sign}: {valid_files}/{len(files)} valid recordings")

print("=" * 40)
print("Total recordings:", total_files)
print("Valid recordings:", total_valid)

if total_valid > 0:
    print("Status: DATA PROCESSING CAN BEGIN")
else:
    print("Status: RECORD VALID SIGN DATA")
