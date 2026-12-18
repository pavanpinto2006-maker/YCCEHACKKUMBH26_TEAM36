
// =============================================
// MED04 - WEBRTC + SOCKET.IO VIDEO CONSULTATION
// =============================================

let socket = null;
let localStream = null;
let peerConnection = null;

let currentRoom = "";
let currentRole = "";

let pendingCandidates = [];

const servers = {
    iceServers: [
        {
            urls: "stun:stun.l.google.com:19302"
        }
    ]
};

// =============================================
// STATUS DISPLAY
// =============================================

function updateStatus(message) {
    const status = document.getElementById("callStatus");

    if (status) {
        status.textContent = message;
    }

    console.log("MED04:", message);
}


// =============================================
// START CAMERA AND MICROPHONE
// =============================================

async function startLocalStream() {

    try {

        if (localStream) {
            return localStream;
        }

        localStream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: true
        });

        const localVideo = document.getElementById("localVideo");

        if (localVideo) {
            localVideo.srcObject = localStream;
        }

        updateStatus("Camera and microphone are ready.");

        return localStream;

    } catch (error) {

        console.error("Camera error:", error);

        updateStatus("Camera access failed: " + error.message);

        throw error;
    }
}


// =============================================
// JOIN CONSULTATION ROOM
// =============================================

async function joinConsultation() {

    const roomInput = document.getElementById("roomId");
    const roleInput = document.getElementById("userRole");

    currentRoom = roomInput.value.trim();
    currentRole = roleInput.value;

    if (!currentRoom) {
        alert("Please enter a consultation room ID.");
        return;
    }

    try {

        await startLocalStream();

        if (socket && socket.connected) {
            updateStatus("Already connected. Please do not join again.");
            return;
        }

        updateStatus("Connecting to MED04 server...");

        socket = io();

        socket.on("connect", function() {

            updateStatus("Connected. Joining consultation room...");

            socket.emit("join-room", {
                room: currentRoom,
                role: currentRole
            });

        });

        // Successful room entry
        socket.on("room-joined", function(data) {

            updateStatus(
                "Joined room: " + data.room +
                " as " + data.role
            );

        });

        // Another participant joins
        socket.on("peer-joined", async function(data) {

            updateStatus(data.message);

            // Doctor initiates the call when patient joins.
            if (
                currentRole === "doctor" &&
                data.role === "patient"
            ) {
                await makeOffer();
            }

        });

        // Receive offer from doctor
        socket.on("receive-offer", async function(data) {

            try {

                updateStatus("Receiving video call...");

                await createPeerConnection();

                await peerConnection.setRemoteDescription(
                    new RTCSessionDescription(data.offer)
                );

                await processPendingCandidates();

                const answer = await peerConnection.createAnswer();

                await peerConnection.setLocalDescription(answer);

                socket.emit("answer", {
                    room: currentRoom,
                    answer: peerConnection.localDescription
                });

                updateStatus("Answer sent. Connecting video...");

            } catch (error) {

                console.error("Offer error:", error);
                updateStatus("Unable to accept video call.");

            }

        });

        // Receive answer from patient
        socket.on("receive-answer", async function(data) {

            try {

                if (!peerConnection) return;

                await peerConnection.setRemoteDescription(
                    new RTCSessionDescription(data.answer)
                );

                await processPendingCandidates();

                updateStatus("Video call connected.");

            } catch (error) {

                console.error("Answer error:", error);

            }

        });

        // Receive ICE candidates
        socket.on("receive-ice-candidate", async function(data) {

            try {

                if (!peerConnection || !peerConnection.remoteDescription) {

                    pendingCandidates.push(data.candidate);
                    return;
                }

                await peerConnection.addIceCandidate(
                    new RTCIceCandidate(data.candidate)
                );

            } catch (error) {

                console.error("ICE candidate error:", error);

            }

        });

        // Other participant leaves
        socket.on("peer-left", function(data) {

            updateStatus(data.message);

            const remoteVideo = document.getElementById("remoteVideo");

            if (remoteVideo) {
                remoteVideo.srcObject = null;
            }

        });

        socket.on("call-error", function(data) {
            updateStatus(data.message);
        });

        socket.on("connect_error", function(error) {
            updateStatus("Server connection failed: " + error.message);
        });

        socket.on("disconnect", function() {
            updateStatus("Disconnected from MED04 server.");
        });

    } catch (error) {

        console.error(error);

        updateStatus("Unable to join consultation: " + error.message);

    }
}


// =============================================
// CREATE PEER CONNECTION
// =============================================

async function createPeerConnection() {

    if (peerConnection) {
        return peerConnection;
    }

    peerConnection = new RTCPeerConnection(servers);

    // Add local camera and microphone
    if (localStream) {

        localStream.getTracks().forEach(track => {

            peerConnection.addTrack(track, localStream);

        });

    }

    // Receive remote video and audio
    peerConnection.ontrack = function(event) {

        const remoteVideo = document.getElementById("remoteVideo");

        if (remoteVideo) {

            remoteVideo.srcObject = event.streams[0];

            remoteVideo.play().catch(error => {
                console.log("Remote video autoplay:", error);
            });

        }

        updateStatus("Remote video received.");

    };

    // Send ICE candidates
    peerConnection.onicecandidate = function(event) {

        if (event.candidate && socket && socket.connected) {

            socket.emit("ice-candidate", {

                room: currentRoom,

                candidate: event.candidate

            });

        }

    };

    peerConnection.onconnectionstatechange = function() {

        updateStatus(
            "Connection state: " +
            peerConnection.connectionState
        );

    };

    return peerConnection;
}


// =============================================
// DOCTOR CREATES OFFER
// =============================================

async function makeOffer() {

    try {

        await createPeerConnection();

        const offer = await peerConnection.createOffer();

        await peerConnection.setLocalDescription(offer);

        socket.emit("offer", {

            room: currentRoom,

            offer: peerConnection.localDescription

        });

        updateStatus("Video call offer sent to patient.");

    } catch (error) {

        console.error("Offer creation failed:", error);

        updateStatus("Unable to create video call.");

    }

}


// =============================================
// PROCESS PENDING ICE CANDIDATES
// =============================================

async function processPendingCandidates() {

    if (!peerConnection || !peerConnection.remoteDescription) {
        return;
    }

    while (pendingCandidates.length > 0) {

        const candidate = pendingCandidates.shift();

        await peerConnection.addIceCandidate(
            new RTCIceCandidate(candidate)
        );

    }

}


// =============================================
// END VIDEO CONSULTATION
// =============================================

function endVideoCall() {

    if (socket && socket.connected) {

        socket.emit("leave-room", {
            room: currentRoom
        });

        socket.disconnect();

    }

    if (peerConnection) {

        peerConnection.close();
        peerConnection = null;

    }

    if (localStream) {

        localStream.getTracks().forEach(track => {
            track.stop();
        });

        localStream = null;

    }

    pendingCandidates = [];

    const localVideo = document.getElementById("localVideo");
    const remoteVideo = document.getElementById("remoteVideo");

    if (localVideo) {
        localVideo.srcObject = null;
    }

    if (remoteVideo) {
        remoteVideo.srcObject = null;
    }

    socket = null;

    updateStatus("Video consultation ended.");

}
