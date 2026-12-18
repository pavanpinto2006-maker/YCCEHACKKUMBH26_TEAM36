
import json
import os

DATASET_PATH = "dataset"

print("\nMED04 JSON ERROR CHECK")
print("=" * 45)

for root, dirs, files in os.walk(DATASET_PATH):
    for filename in files:
        if filename.endswith(".json"):
            path = os.path.join(root, filename)

            print(f"\nChecking: {path}")

            try:
                with open(path, "r", encoding="utf-8-sig") as file:
                    content = file.read()

                if not content.strip():
                    print("ERROR: File is EMPTY")
                    continue

                data = json.loads(content)

                print("SUCCESS: Valid JSON")

                if "frames" not in data:
                    print("WARNING: frames field is missing")
                else:
                    print("Frames:", len(data["frames"]))

            except json.JSONDecodeError as error:
                print("ERROR:", error.msg)
                print("Line:", error.lineno)
                print("Column:", error.colno)

            except Exception as error:
                print("ERROR:", error)

print("\nJSON CHECK COMPLETED")
