
import cv2
import mediapipe as mp
import csv
import os
import time

# Initialize MediaPipe
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
)

# Dataset folder
os.makedirs("dataset", exist_ok=True)

# CSV file
file_path = "dataset/isl_dataset.csv"

file_exists = os.path.isfile(file_path) and os.path.getsize(file_path) > 0
# Sign labels
labels = ["HELLO", "THANK_YOU", "YES", "NO", "HELP"]

print("Available signs:")
for i, label in enumerate(labels):
    print(i, ":", label)

choice = int(input("Enter sign number: "))
label = labels[choice]

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Camera not available")
    exit()

print("Press S to save a sample.")
print("Press Q to quit.")

with open(file_path, "a", newline="") as file:
    writer = csv.writer(file)

    if not file_exists:
        header = ["label"]
        for hand in range(2):
            for point in range(21):
                header += [
                    f"h{hand}_x{point}",
                    f"h{hand}_y{point}",
                    f"h{hand}_z{point}"
                ]
        writer.writerow(header)

    while True:
        success, frame = cap.read()

        if not success:
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        landmarks_data = [0.0] * 126

        if results.multi_hand_landmarks:
            for hand_index, hand_landmarks in enumerate(
                results.multi_hand_landmarks[:2]
            ):
                mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS
                )

                for point_index, point in enumerate(
                    hand_landmarks.landmark
                ):
                    base = hand_index * 63 + point_index * 3
                    landmarks_data[base:base+3] = [
                        point.x, point.y, point.z
                    ]

        cv2.putText(
            frame,
            f"Sign: {label} | Press S to save",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 0),
            2
        )

        cv2.imshow("MED04 ISL Dataset Collection", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("s"):
            if results.multi_hand_landmarks:
                writer.writerow([label] + landmarks_data)
                file.flush()
                print(f"Saved sample for {label}")
            else:
                print("No hand detected. Try again.")

        elif key == ord("q"):
            break

cap.release()
hands.close()
cv2.destroyAllWindows()

print("Dataset collection completed.")
