const conversation = document.querySelector("#conversation");
const welcome = document.querySelector("#welcome");
const form = document.querySelector("#chatForm");
const messageInput = document.querySelector("#message");
const sendButton = document.querySelector("#sendButton");
const voiceButton = document.querySelector("#voiceButton");
const profileDialog = document.querySelector("#profileDialog");
const sidebar = document.querySelector("#sidebar");
const overlay = document.querySelector("#overlay");

const storedProfile = JSON.parse(localStorage.getItem("ultron-profile") || "{}");
let profile = { name: storedProfile.name || "", context: storedProfile.context || "" };
let history = JSON.parse(localStorage.getItem("ultron-history") || "[]");
let voiceAvailable = false;

function escapeHtml(value) {
  const element = document.createElement("div");
  element.textContent = value;
  return element.innerHTML;
}

function saveState() {
  localStorage.setItem("ultron-profile", JSON.stringify(profile));
  localStorage.setItem("ultron-history", JSON.stringify(history));
}

function updateProfileUI() {
  const initial = (profile.name || "U").trim().charAt(0).toUpperCase();
  document.querySelector("#avatar").textContent = initial;
  document.querySelector("#sidebarName").textContent = profile.name || "Personal AI";
  document.querySelector("#sidebarStatus").textContent = profile.context ? "Profile personalized" : "Configure profile";
  document.querySelector("#welcomeTitle").textContent = profile.name ? `How can I help, ${profile.name}?` : "How can I help?";
  document.querySelector("#profileName").value = profile.name;
  document.querySelector("#profileContext").value = profile.context;
}

function renderHistory() {
  conversation.querySelectorAll(".message-row").forEach((node) => node.remove());
  if (history.length) welcome.style.display = "none";
  history.forEach((item) => addMessage(item.role, item.content, false));
}

function addMessage(role, content, scroll = true) {
  welcome.style.display = "none";
  const row = document.createElement("div");
  row.className = `message-row ${role === "user" ? "user" : "assistant"}`;
  const bubble = document.createElement("div");
  bubble.className = "message";
  bubble.innerHTML = escapeHtml(content).replace(/\n/g, "<br>");
  row.appendChild(bubble);
  conversation.appendChild(row);
  if (scroll) conversation.scrollTop = conversation.scrollHeight;
}

function addTyping() {
  const row = document.createElement("div");
  row.id = "typing";
  row.className = "message-row assistant";
  row.innerHTML = '<div class="message typing"><span></span><span></span><span></span></div>';
  conversation.appendChild(row);
  conversation.scrollTop = conversation.scrollHeight;
}

async function sendMessage(text) {
  const content = text.trim();
  if (!content || sendButton.disabled) return;
  history.push({ role: "user", content });
  addMessage("user", content);
  saveState();
  messageInput.value = "";
  resizeInput();
  sendButton.disabled = true;
  addTyping();

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ history, profile }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed.");
    document.querySelector("#typing")?.remove();
    history.push({ role: "assistant", content: data.answer });
    addMessage("assistant", data.answer);
    saveState();
    speakAnswer(data.answer);
  } catch (error) {
    document.querySelector("#typing")?.remove();
    addMessage("assistant", `I couldn't reach the AI service. ${error.message}`);
  } finally {
    sendButton.disabled = false;
    messageInput.focus();
  }
}

function resizeInput() {
  messageInput.style.height = "auto";
  messageInput.style.height = `${Math.min(messageInput.scrollHeight, 160)}px`;
}

async function speakAnswer(text) {
  if (!voiceAvailable) return;
  try {
    const response = await fetch("/api/voice", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) return;
    const audio = new Audio(URL.createObjectURL(await response.blob()));
    audio.addEventListener("ended", () => URL.revokeObjectURL(audio.src), { once: true });
    await audio.play();
  } catch {
    // Voice is optional; the text response remains available.
  }
}

function closeMobileMenu() {
  sidebar.classList.remove("open");
  overlay.classList.remove("open");
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(messageInput.value);
});

messageInput.addEventListener("input", resizeInput);
messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage(messageInput.value);
  }
});

document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt));
});

document.querySelector("#newChat").addEventListener("click", () => {
  history = [];
  saveState();
  conversation.querySelectorAll(".message-row").forEach((node) => node.remove());
  welcome.style.display = "";
  closeMobileMenu();
  messageInput.focus();
});

document.querySelector("#openProfile").addEventListener("click", () => {
  closeMobileMenu();
  profileDialog.showModal();
});
document.querySelector("#topProfile").addEventListener("click", () => profileDialog.showModal());

document.querySelector("#profileForm").addEventListener("submit", (event) => {
  if (event.submitter?.value !== "cancel") {
    profile = {
      name: document.querySelector("#profileName").value.trim(),
      context: document.querySelector("#profileContext").value.trim(),
    };
    saveState();
    updateProfileUI();
  }
});

document.querySelector("#menuButton").addEventListener("click", () => {
  sidebar.classList.toggle("open");
  overlay.classList.toggle("open");
});
overlay.addEventListener("click", closeMobileMenu);

voiceButton.addEventListener("click", () => {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    addMessage("assistant", "Voice input is not supported by this browser. Try Chrome or Edge.");
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.addEventListener("start", () => voiceButton.classList.add("listening"));
  recognition.addEventListener("end", () => voiceButton.classList.remove("listening"));
  recognition.addEventListener("result", (event) => {
    messageInput.value = event.results[0][0].transcript;
    resizeInput();
    sendMessage(messageInput.value);
  });
  recognition.addEventListener("error", (event) => {
    addMessage("assistant", `Voice input stopped: ${event.error}.`);
  });
  recognition.start();
});

async function loadStatus() {
  try {
    const response = await fetch("/api/status");
    const status = await response.json();
    voiceAvailable = status.voice;
    document.querySelector("#statusText").textContent = status.ready
      ? "Ultron is online"
      : "Add ANTHROPIC_API_KEY";
  } catch {
    document.querySelector("#statusText").textContent = "Ultron is offline";
  }
}

updateProfileUI();
renderHistory();
resizeInput();
loadStatus();
