const uploadForm = document.getElementById("upload-form");
const pdfFileInput = document.getElementById("pdf-file");
const uploadStatus = document.getElementById("upload-status");
const documentDetail = document.getElementById("document-detail");

async function loadDocument(documentId) {
  const response = await fetch(`/api/documents/${documentId}`);
  const document = await response.json();
  renderDocumentDetail(document);
}

function renderDocumentDetail(document) {
  documentDetail.classList.remove("empty");
  documentDetail.innerHTML = `
    <div class="detail-grid">
      <div>
        <h3>${document.file_name}</h3>
        <p>Status: <strong>${document.status}</strong></p>
      </div>
      <div>
        <h4>Extraction JSON</h4>
        <pre>${escapeHtml(JSON.stringify(document.extraction_json, null, 2))}</pre>
      </div>
      <div>
        <h4>Review Tasks</h4>
        <pre>${escapeHtml(JSON.stringify(document.review_tasks, null, 2))}</pre>
      </div>
    </div>
  `;
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = pdfFileInput.files[0];
  if (!file) {
    return;
  }

  uploadStatus.textContent = "Uploading and processing...";
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch("/api/documents/upload", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    uploadStatus.textContent = error.detail || "Upload failed.";
    return;
  }

  const result = await response.json();
  uploadStatus.textContent = `Processed ${result.file_name} with status ${result.status}.`;
  pdfFileInput.value = "";
  await loadDocument(result.id);
});

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}
