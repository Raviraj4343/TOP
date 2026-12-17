// Grab the elements we need from index.html
const form = document.getElementById("ask-form");
const input = document.getElementById("question");
const messages = document.getElementById("messages");

// Add one chat bubble. textContent (not innerHTML) = safe: text is never run as HTML.
function addMessage(text, who) {
  const div = document.createElement("div");
  div.className = `msg ${who}`; // "msg user" or "msg bot" -> styled in style.css
  div.textContent = text;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight; // keep newest message in view
  return div;
}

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
      body: JSON.stringify({ question }),
    });
    const data = await res.json(); // success: { question, answer } | error: { detail }
    if (!res.ok) throw new Error(data.detail || `Server error ${res.status}`); // show server's message
    thinking.textContent = data.answer;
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
  } catch (err) {
    uploadStatus.textContent = `❌ ${err.message}`;
  } finally {
    uploadButton.disabled = false; // runs on success AND error
  }
});
