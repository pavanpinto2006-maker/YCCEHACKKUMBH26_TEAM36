
let recording = false;
let frames = [];
let sequenceNumber = 0;

const signerInput = document.getElementById("signerId");
const glossInput = document.getElementById("glossLabel");

const startBtn = document.getElementById("recordSequence");
const stopBtn = document.getElementById("stopRecording");
const downloadBtn = document.getElementById("downloadSequence");
const status = document.getElementById("recordingStatus");

window.addEventListener("med04:landmarks", (event) => {
    if (!recording) return;

    const data = event.detail;

    frames.push({
        timestamp: data.timestamp,
        landmarks: data.landmarks,
        handedness: data.handedness
    });

    status.textContent =
        `Recording... ${frames.length} frames`;
});

startBtn.addEventListener("click", () => {
    if (!signerInput.value.trim() ||
        !glossInput.value.trim()) {
        status.textContent =
            "Enter signer ID and verified gloss sequence.";
        return;
    }

    frames = [];
    recording = true;

    startBtn.disabled = true;
    stopBtn.disabled = false;
    downloadBtn.disabled = true;

    status.textContent = "Recording started.";
});

stopBtn.addEventListener("click", () => {
    recording = false;

    startBtn.disabled = false;
    stopBtn.disabled = true;
    downloadBtn.disabled = frames.length === 0;

    status.textContent =
        `Recording complete: ${frames.length} frames.`;
});

downloadBtn.addEventListener("click", () => {
    if (frames.length === 0) return;

    const dataset = {
        project: "MED04",
        sequence_id: `sequence_${++sequenceNumber}`,
        signer_id: signerInput.value.trim(),
        gloss_sequence: glossInput.value.trim(),
        recorded_at: new Date().toISOString(),
        frames: frames
    };

    const blob = new Blob(
        [JSON.stringify(dataset, null, 2)],
        { type: "application/json" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = `${dataset.sequence_id}.json`;

    link.click();
    URL.revokeObjectURL(url);

    status.textContent =
        "Dataset downloaded successfully.";
});
