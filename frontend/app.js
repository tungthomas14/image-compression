const form = document.querySelector("#compress-form");
const imageInput = document.querySelector("#image-input");
const fileName = document.querySelector("#file-name");
const originalPreview = document.querySelector("#original-preview");
const compressedPreview = document.querySelector("#compressed-preview");
const originalSize = document.querySelector("#original-size");
const compressedSize = document.querySelector("#compressed-size");
const ratio = document.querySelector("#ratio");
const statusText = document.querySelector("#status");
const button = document.querySelector("#compress-button");
const downloadLink = document.querySelector("#download-link");

let originalObjectUrl = null;

function formatBytes(bytes) {
  if (!bytes) return "-";
  const units = ["B", "KB", "MB"];
  let value = bytes;
  let unitIndex = 0;

  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }

  return `${value.toFixed(value >= 10 || unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
}

function setStatus(message, isError = false) {
  statusText.textContent = message;
  statusText.classList.toggle("error", isError);
}

function setImage(img, src) {
  img.src = src;
  img.classList.add("has-image");
}

function resetOutput() {
  compressedPreview.removeAttribute("src");
  compressedPreview.classList.remove("has-image");
  compressedSize.textContent = "-";
  ratio.textContent = "-";
  downloadLink.href = "#";
  downloadLink.classList.add("disabled");
}

imageInput.addEventListener("change", () => {
  const file = imageInput.files[0];
  resetOutput();

  if (!file) {
    fileName.textContent = "No file selected";
    originalPreview.removeAttribute("src");
    originalPreview.classList.remove("has-image");
    originalSize.textContent = "-";
    return;
  }

  fileName.textContent = file.name;
  originalSize.textContent = formatBytes(file.size);

  if (originalObjectUrl) {
    URL.revokeObjectURL(originalObjectUrl);
  }

  originalObjectUrl = URL.createObjectURL(file);
  setImage(originalPreview, originalObjectUrl);
  setStatus("");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const file = imageInput.files[0];
  if (!file) {
    setStatus("Please choose an image first.", true);
    return;
  }

  const formData = new FormData(form);

  button.disabled = true;
  button.textContent = "Compressing";
  setStatus("Running K-means...");
  resetOutput();

  try {
    const response = await fetch("/api/compress", {
      method: "POST",
      body: formData,
    });

    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.error || "Compression failed.");
    }

    setImage(compressedPreview, payload.imageDataUrl);
    compressedSize.textContent = formatBytes(payload.compressedSize);
    ratio.textContent = `${payload.ratio.toFixed(2)}x`;

    downloadLink.href = payload.imageDataUrl;
    downloadLink.download = payload.filename || "kmeans-compressed.png";
    downloadLink.classList.remove("disabled");

    const saved = payload.originalSize - payload.compressedSize;
    const savedText = saved > 0 ? `${formatBytes(saved)} smaller` : `${formatBytes(Math.abs(saved))} larger`;
    setStatus(`${payload.width} x ${payload.height}px, ${savedText}.`);
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = "Compress";
  }
});
