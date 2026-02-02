from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import speech_recognition as sr
import pyttsx3
import pywhatkit
import pyautogui
import webbrowser
import json
import os
import time
import threading
import subprocess
import socket

# ================== CONFIG ==================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.normpath(os.path.join(BASE_DIR, "..", "memory.json"))
FRONTEND_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "frontend"))
WAKE_WORD = "hey agent"

# ================== APP ==================
app = Flask(__name__)
CORS(app)

_engine = None
_recognizer = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = pyttsx3.init()
    return _engine

def get_recognizer():
    global _recognizer
    if _recognizer is None:
        _recognizer = sr.Recognizer()
    return _recognizer

automation_running = False

# ================== MEMORY ==================
def load_memory():
    if not os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "w") as f:
            json.dump({
                "history": [],
                "permissions": {
                    "shutdown": False
                }
            }, f, indent=2)
    with open(MEMORY_FILE, "r") as f:
        return json.load(f)

def save_memory(memory):
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=2)

# ================== VOICE ==================
def speak(text):
    try:
        e = get_engine()
        e.say(text)
        e.runAndWait()
    except Exception:
        print("TTS failed:", text)

def listen():
    try:
        with sr.Microphone() as source:
            get_recognizer().adjust_for_ambient_noise(source)
            audio = get_recognizer().listen(source)
            return get_recognizer().recognize_google(audio).lower()
    except OSError:
        raise

# ================== AI PLANNER ==================
def plan(command):
    steps = []

    if "open youtube" in command:
        steps.append(("open_url", "https://youtube.com"))

    if "play" in command:
        song = command.replace("play", "").replace("on youtube", "")
        steps.append(("play_youtube", song))

    if "open notepad" in command:
        steps.append(("open_app", "notepad"))

    if "type" in command:
        steps.append(("type_text", command.replace("type", "")))

    if "shutdown system" in command:
        steps.append(("shutdown", ""))

    if "grant shutdown permission" in command:
        steps.append(("grant_permission", "shutdown"))

    return steps

# ================== EXECUTOR ==================
def execute(steps, original_command):
    memory = load_memory()
    memory["history"].append(original_command)
    save_memory(memory)

    for step in steps:
        action, value = step

        if action == "open_url":
            speak("Opening YouTube")
            webbrowser.open(value)

        elif action == "play_youtube":
            speak(f"Playing {value}")
            pywhatkit.playonyt(value)

        elif action == "open_app":
            speak("Opening Notepad")
            subprocess.Popen("notepad.exe")

        elif action == "type_text":
            time.sleep(3)
            pyautogui.write(value)
            speak("Text typed")

        elif action == "grant_permission":
            memory["permissions"][value] = True
            save_memory(memory)
            speak("Permission granted")

        elif action == "shutdown":
            if memory["permissions"]["shutdown"]:
                speak("Shutting down system")
                os.system("shutdown /s /t 5")
            else:
                speak("Shutdown permission not granted")

# ================== AUTOMATION LOOP ==================
def automation_loop():
    global automation_running
    speak("Automation mode activated")

    while automation_running:
        try:
            heard = listen()
            if WAKE_WORD not in heard:
                continue

            speak("Listening")
            command = listen()

            if "stop automation" in command:
                speak("Automation stopped")
                automation_running = False
                break

            steps = plan(command)
            execute(steps, command)

        except:
            # If microphone is unavailable, stop automation to avoid tight loop crashes
            try:
                raise
            except OSError:
                speak("No input device available. Stopping automation.")
                automation_running = False
                break
            except:
                continue

# ================== API ==================
@app.route("/ping", methods=["GET"])
def ping():
    return jsonify({"ok": True, "message": "TSR AI server is running"})

def _local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@app.route("/ip", methods=["GET"])
def ip():
    port = 5001
    local_ip = _local_ip()
    return jsonify({
        "ip": local_ip,
        "port": port,
        "url": "http://%s:%s" % (local_ip, port),
        "hint": "On your phone (same WiFi), open this URL to use TSR AI"
    })

@app.route("/voice", methods=["GET"])
def voice():
    # Allow text fallback for environments without a microphone: /voice?text=your+command
    text = request.args.get("text")
    if text is not None and str(text).strip():
        command = str(text).strip().lower()
        steps = plan(command)
        execute(steps, command)
        return jsonify({"heard": command, "status": "done", "source": "text"})

    try:
        command = listen()
    except OSError as e:
        return jsonify({
            "error": "no_input_device",
            "message": "No default input device available",
            "hint": "Use /voice?text=your+command to send a text command instead",
            "details": str(e)
        }), 503

    steps = plan(command)
    execute(steps, command)
    return jsonify({"heard": command, "status": "done", "source": "microphone"})

@app.route("/automation", methods=["GET"])
def automation():
    global automation_running
    if not automation_running:
        automation_running = True
        threading.Thread(target=automation_loop).start()
        return jsonify({"status": "automation started"})
    return jsonify({"status": "already running"})

# ================== FRONTEND ==================
@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/<path:path>")
def frontend_static(path):
    return send_from_directory(FRONTEND_DIR, path)

# ================== RUN ==================
if __name__ == "__main__":
    PORT = 5001
    print("Starting TSR AI server at http://127.0.0.1:%s" % PORT)
    try:
        lip = _local_ip()
        if lip != "127.0.0.1":
            print("On your phone (same WiFi), open: http://%s:%s" % (lip, PORT))
    except Exception:
        pass
    print("Open the URL above in your browser.")
    app.run(host="0.0.0.0", port=PORT, debug=True)
