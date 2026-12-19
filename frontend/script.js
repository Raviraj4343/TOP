// Grab the elements we need from index.html
const form = document.getElementById("ask-form");
const input = document.getElementById("question");
const messages = document.getElementById("messages");
const docSelect = document.getElementById("doc-select");

// ---------- Document dropdown ----------
// Ask the server which files exist, then rebuild the <select> options.
// selectName (optional) = pre-select that file, e.g. right after uploading it.
async function loadDocuments(selectName) {
  try {
    const res = await fetch("/documents");
    const data = await res.json(); // { documents: ["Sample.pdf", ...] }
    const keep = selectName ?? docSelect.value; // ?? = "use the right side if left is null/undefined"

    docSelect.length = 1; // remove all options except the first ("All documents")
    for (const name of data.documents) {
      docSelect.add(new Option(name, name)); // new Option(visible text, value)
    }
    // Restore the choice only if that file still exists; otherwise fall back to "All documents"
    docSelect.value = data.documents.includes(keep) ? keep : "";
  } catch (err) {
    console.error("Could not load documents:", err); // dropdown just stays at "All documents"
  }
  updateDeleteButton(); // the selection may have changed
}

// ---------- Delete a document ----------
const deleteButton = document.getElementById("delete-doc");

// Delete only makes sense for ONE file, never for "All documents" (value "")
function updateDeleteButton() {
  deleteButton.disabled = docSelect.value === "";
}
docSelect.addEventListener("change", () => {
  updateDeleteButton();
  // New document = new topic: forget the old conversation so "it" can't point at the wrong file
  history = [];
  addMessage(`Now chatting with: ${docSelect.value || "All documents"} (new conversation)`, "bot");
});

deleteButton.addEventListener("click", async () => {
  const name = docSelect.value;
  if (!name) return;
  // Deleting can't be undone -> ask first (confirm() returns true for OK, false for Cancel)
  if (!confirm(`Delete "${name}"? You would need to upload it again to chat with it.`)) return;

  deleteButton.disabled = true;
  try {
    // encodeURIComponent: names with spaces/# etc. become URL-safe ("my file.pdf" -> "my%20file.pdf")
    const res = await fetch(`/documents/${encodeURIComponent(name)}`, { method: "DELETE" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `Server error ${res.status}`);
    addMessage(`🗑️ Deleted ${data.deleted}`, "bot");
  } catch (err) {
    addMessage(`Could not delete: ${err.message}`, "bot");
  }
  loadDocuments(); // refresh the list; falls back to "All documents"
});

loadDocuments(); // fill the dropdown once when the page opens

// Add one chat bubble. textContent (not innerHTML) = safe: text is never run as HTML.
function addMessage(text, who) {
  const div = document.createElement("div");
  div.className = `msg ${who}`; // "msg user" or "msg bot" -> styled in style.css
  div.textContent = text;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight; // keep newest message in view
  return div;
}

// Chat memory: earlier messages of THIS conversation, oldest first.
// Only lives in the page -> refreshing the page starts a fresh chat.
let history = []; // [{ role: "user" | "assistant", content: "..." }]

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // stop the form's default full-page reload

  const question = input.value.trim();
  if (!question) return;

  addMessage(question, "user");
  input.value = "";
  const thinking = addMessage("Thinking...", "bot");

  try {
    // Same server serves this page AND the API -> a relative URL "/ask" just works
    const res = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      // "" (All documents) -> null -> server searches every file
      // history.slice(-6) = only the last 6 messages (the server uses no more than that anyway)
      body: JSON.stringify({ question, source: docSelect.value || null, history: history.slice(-6) }),
    });
    const data = await res.json(); // success: { question, answer } | error: { detail }
    if (!res.ok) throw new Error(data.detail || `Server error ${res.status}`); // show server's message
    thinking.textContent = data.answer;
    // Remember this exchange ONLY when it worked (error messages aren't useful context)
    history.push({ role: "user", content: question }, { role: "assistant", content: data.answer });
  } catch (err) {
    thinking.textContent = `Something went wrong: ${err.message}`;
  }
});

// ---------- Upload a document ----------
const uploadForm = document.getElementById("upload-form");
const fileInput = document.getElementById("file");
const uploadStatus = document.getElementById("upload-status");
const uploadButton = uploadForm.querySelector("button");

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault(); // same reason as the ask form: no page reload

  const file = fileInput.files[0]; // the file the user picked
  if (!file) return;

  // FormData = "multipart/form-data" body, the format browsers use to send files.
  // The key "file" MUST match the parameter name in main.py: upload(file: ...)
  const body = new FormData();
  body.append("file", file);

  uploadButton.disabled = true; // stop double-clicks while it's working
  uploadStatus.textContent = `Uploading ${file.name}... (reading + embedding can take a bit)`;

  try {
    // No Content-Type header here: the browser sets it (with a "boundary") for FormData
    const res = await fetch("/upload", { method: "POST", body });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `Server error ${res.status}`); // e.g. our 400 message
    uploadStatus.textContent = `✅ ${data.filename}: ${data.chunks_stored} chunks stored`;
    uploadForm.reset(); // clear the file picker
    loadDocuments(data.filename); // refresh dropdown + select the file just uploaded
  } catch (err) {
    uploadStatus.textContent = `❌ ${err.message}`;
  } finally {
    uploadButton.disabled = false; // runs on success AND error
  }
});
