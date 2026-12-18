
import json

# Load recorded sequence
with open("sequence_2.json", "r") as file:
    data = json.load(file)

valid_frames = []
empty_frames = 0

for frame in data["frames"]:
    landmarks = frame.get("landmarks", [])

    if landmarks and len(landmarks[0]) == 21:
        valid_frames.append(frame)
    else:
        empty_frames += 1

print("MED04 DATA VALIDATION")
print("---------------------")
print("Total frames:", len(data["frames"]))
print("Valid frames:", len(valid_frames))
print("Empty frames:", empty_frames)

if len(valid_frames) >= 5:
    print("Status: READY FOR NEXT PROCESSING STEP")
else:
    print("Status: RECORD MORE FRAMES")

# Save cleaned sequence
data["frames"] = valid_frames

with open("clean_sequence_2.json", "w") as file:
    json.dump(data, file, indent=2)

print("Clean sequence saved successfully.")
