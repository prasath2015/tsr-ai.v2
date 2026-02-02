let automationOn = false;
// Use same host when opened from browser (works on phone); fallback for file://
const API_BASE = (window.location.protocol === "http:" || window.location.protocol === "https:")
    ? "" : "http://127.0.0.1:5001";

const chatMessages = document.getElementById("chatMessages");
const hintEl = document.getElementById("hint");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const sendBtn = document.getElementById("sendBtn");

function setStatus(text, active = false) {
    const status = document.getElementById("status");
    status.innerText = text;
    status.className = "status " + (active ? "active" : "idle");
}

function addChatMessage(text, isUser) {
    if (hintEl && hintEl.parentNode) {
        hintEl.remove();
    }
    const wrap = document.createElement("div");
    wrap.className = "msg-wrap " + (isUser ? "user" : "ai");
    const p = document.createElement("p");
    p.className = "msg " + (isUser ? "user" : "ai");
    p.textContent = text;
    wrap.appendChild(p);
    chatMessages.appendChild(wrap);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function logMessage(msg) {
    addChatMessage(msg, false);
}

function setHint(html) {
    if (!hintEl) return;
    hintEl.innerHTML = html;
    hintEl.style.display = "block";
}

// Check server on load + phone URL
fetch(API_BASE + "/ping")
    .then(r => r.json())
    .then(d => {
        if (d.ok) setHint('Server connected. Type a command below or tap 🎙️ Speak.');
    })
    .catch(() => {
        setHint('Server not running. Run <b>Start Server.bat</b>, then open <b>http://127.0.0.1:5001</b> (or the URL shown there for phone).');
    });

fetch(API_BASE + "/ip")
    .then(r => r.json())
    .then(d => {
        const ph = document.getElementById("phoneHint");
        if (ph && d.url) ph.textContent = "On phone (same WiFi): " + d.url;
    })
    .catch(() => {});

function sendText(event) {
    event.preventDefault();
    const text = (chatInput.value || "").trim();
    if (!text) return false;
    chatInput.value = "";
    sendBtn.disabled = true;
    addChatMessage(text, true);
    setStatus("Processing…", true);

    const url = API_BASE + "/voice?text=" + encodeURIComponent(text);
    fetch(url)
        .then(res => res.json().then(data => ({ ok: res.ok, data })))
        .then(({ ok, data }) => {
            if (ok) {
                addChatMessage("✓ " + (data.heard ? "Done: " + data.heard : "Command processed"), false);
            } else {
                addChatMessage("❌ " + (data.message || data.error || "Error"), false);
                if (data.hint) addChatMessage("💡 " + data.hint, false);
            }
            setStatus("Idle");
            sendBtn.disabled = false;
            chatInput.focus();
        })
        .catch(() => {
            addChatMessage("❌ Cannot reach server. Run Start Server.bat and open the app URL.", false);
            setStatus("Idle");
            sendBtn.disabled = false;
            chatInput.focus();
        });
    return false;
}

function voiceCommand() {
    setStatus("Listening…", true);
    addChatMessage("🎙️ Listening for your command…", false);

    fetch(API_BASE + "/voice")
        .then(res => res.json().then(data => ({ ok: res.ok, data })))
        .then(({ ok, data }) => {
            if (ok) {
                addChatMessage("✓ " + (data.heard ? "Heard: " + data.heard : "Command processed"), false);
            } else {
                addChatMessage("❌ " + (data.message || data.error || "Error"), false);
                if (data.hint) addChatMessage("💡 " + data.hint, false);
            }
            setStatus("Idle");
        })
        .catch(() => {
            addChatMessage("❌ Cannot reach server. Run Start Server.bat then open the app URL.", false);
            setStatus("Idle");
        });
}

function toggleAutomation() {
    if (!automationOn) {
        automationOn = true;
        setStatus("Automation Active", true);
        addChatMessage("🤖 Automation started. Say \"Hey Agent\" then your command.", false);
        fetch(API_BASE + "/automation");
    } else {
        addChatMessage("🛑 Say \"stop automation\" to stop.", false);
    }
}
