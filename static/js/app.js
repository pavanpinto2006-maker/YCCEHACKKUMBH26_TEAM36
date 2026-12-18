
const serverStatus = document.getElementById("serverStatus");
const messageInput = document.getElementById("patientMessage");
const messageResult = document.getElementById("messageResult");

let cameraStream = null;


// Check backend connection
async function checkServer() {
    try {
        const response = await fetch("/api/health");
        const data = await response.json();

        serverStatus.textContent =
            data.status === "running"
                ? "Server connected"
                : "Server unavailable";

    } catch (error) {
        serverStatus.textContent = "Server connection failed";
    }
}


// Send demonstration message
document.getElementById("sendMessage").addEventListener("click", async () => {
    const message = messageInput.value.trim();

    if (!message) {
        messageResult.textContent = "Please enter a message.";
        return;
    }

    try {
        const response = await fetch("/api/consultation", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message })
        });

        const data = await response.json();

        messageResult.textContent = data.success
            ? "Message received: " + data.received_message
            : data.message;

    } catch (error) {
        messageResult.textContent = "Unable to contact server.";
    }
});


// Start camera preview
document.getElementById("startCamera").addEventListener("click", async () => {
    const camera = document.getElementById("camera");
    const status = document.getElementById("cameraStatus");

    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: false
        });

        camera.srcObject = cameraStream;
        status.textContent = "Camera preview is running.";

    } catch (error) {
        status.textContent = "Camera access failed: " + error.message;
    }
});


// Stop camera preview
document.getElementById("stopCamera").addEventListener("click", () => {
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }

    document.getElementById("camera").srcObject = null;
    document.getElementById("cameraStatus").textContent =
        "Camera is currently stopped.";
});


// Stop camera when leaving page
window.addEventListener("pagehide", () => {
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
    }
});

checkServer();
