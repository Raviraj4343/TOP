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
    if (!res.ok) throw new Error(`Server error ${res.status}`);
    const data = await res.json(); // { question, answer }
    thinking.textContent = data.answer;
  } catch (err) {
    thinking.textContent = `Something went wrong: ${err.message}`;
  }
});
