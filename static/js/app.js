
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


checkServer();
