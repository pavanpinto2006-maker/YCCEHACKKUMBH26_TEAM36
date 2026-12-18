
import {
    FilesetResolver,
    HandLandmarker
} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14";

const video = document.getElementById("camera");
const canvas = document.getElementById("handCanvas");
const ctx = canvas.getContext("2d");

const startButton = document.getElementById("startCamera");
const stopButton = document.getElementById("stopCamera");
const status = document.getElementById("cameraStatus");

let stream = null;
let handLandmarker = null;
let animationId = null;
let running = false;
let lastVideoTime = -1;

async function loadModel() {
    status.textContent = "Loading MediaPipe AI model...";

    const vision = await FilesetResolver.forVisionTasks(
        "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
    );

    const options = {
        baseOptions: {
            modelAssetPath:
                "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
            delegate: "CPU"
        },
        runningMode: "VIDEO",
        numHands: 2
    };

    handLandmarker = await HandLandmarker.createFromOptions(
        vision,
        options
    );

    status.textContent = "AI model loaded successfully.";
}

function drawHands(results) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const hands = results.landmarks || [];

    if (hands.length === 0) {
        status.textContent = "AI running – show your hands.";
        return;
    }

    const connections = [
        [0,1],[1,2],[2,3],[3,4],
        [0,5],[5,6],[6,7],[7,8],
        [5,9],[9,10],[10,11],[11,12],
        [9,13],[13,14],[14,15],[15,16],
        [13,17],[17,18],[18,19],[19,20],
        [0,17]
    ];

    for (const hand of hands) {
        ctx.strokeStyle = "#00ff99";
        ctx.lineWidth = 3;

        for (const [a, b] of connections) {
            ctx.beginPath();
            ctx.moveTo(
                hand[a].x * canvas.width,
                hand[a].y * canvas.height
            );
            ctx.lineTo(
                hand[b].x * canvas.width,
                hand[b].y * canvas.height
            );
            ctx.stroke();
        }

        ctx.fillStyle = "#ffcc00";

        for (const point of hand) {
            ctx.beginPath();
            ctx.arc(
                point.x * canvas.width,
                point.y * canvas.height,
                5,
                0,
                Math.PI * 2
            );
            ctx.fill();
        }
    }

    status.textContent =
        `AI detected ${hands.length} hand(s).`;
}

function detectFrame() {
    if (!running) return;

    if (video.readyState >= 2 &&
        video.currentTime !== lastVideoTime) {

        lastVideoTime = video.currentTime;

        const results = handLandmarker.detectForVideo(
            video,
            performance.now()
        );

        window.dispatchEvent(
            new CustomEvent("med04:landmarks", {
                detail: {
                    timestamp: performance.now(),
                    landmarks: results.landmarks || [],
                    handedness: (results.handedness || []).map(
                        hand => hand[0]?.categoryName || "Unknown"
                    )
                }
            })
        );

        drawHands(results);
    }

    animationId = requestAnimationFrame(detectFrame);
}

startButton.addEventListener("click", async () => {
    try {
        startButton.disabled = true;

        if (!handLandmarker) {
            await loadModel();
        }

        stream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: 640,
                height: 480
            },
            audio: false
        });

        video.srcObject = stream;
        await video.play();

        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;

        running = true;
        lastVideoTime = -1;

        detectFrame();

    } catch (error) {
        console.error("MED04 AI error:", error);
        status.textContent = "Error: " + error.message;

        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            stream = null;
        }

        video.srcObject = null;
        startButton.disabled = false;
    }
});

stopButton.addEventListener("click", () => {
    running = false;

    if (animationId) {
        cancelAnimationFrame(animationId);
        animationId = null;
    }

    if (stream) {
        stream.getTracks().forEach(track => track.stop());
        stream = null;
    }

    video.srcObject = null;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    status.textContent = "AI hand detection stopped.";
    startButton.disabled = false;
});
