const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const form = document.getElementById("uploadForm");
const statusDiv = document.getElementById("status");

dropZone.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
  if (fileInput.files.length) {
    dropZone.textContent = fileInput.files[0].name;
  }
});

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("dragover");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");
  if (e.dataTransfer.files.length) {
    fileInput.files = e.dataTransfer.files;
    dropZone.textContent = e.dataTransfer.files[0].name;
  }
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!fileInput.files.length) {
    alert("Please select or drop a file before translating.");
    return;
  }
  const formData = new FormData();
  formData.append("document", fileInput.files[0]);
  formData.append("target_lang", document.getElementById("langSelect").value);
  formData.append("output_format", document.querySelector('input[name="output_format"]:checked').value);

  statusDiv.textContent = "Uploading and translating…";

  try {
    const response = await fetch("/translate-ui", {
      method: "POST",
      body: formData
    });
    if (response.redirected) {
      window.location.href = response.url;
    } else {
      const html = await response.text();
      document.open();
      document.write(html);
      document.close();
    }
  } catch (err) {
    statusDiv.textContent = "Error: " + err;
  }
});
