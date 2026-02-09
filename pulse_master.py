#!/usr/bin/env python3
import time
import threading
import os
import json
import random
import imaplib
import email
import smtplib
import psutil
import re
from datetime import datetime
from email.header import decode_header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from textual.containers import Container, Horizontal, Grid  # <--- Ensure 'Grid' is added here!

# --- ENGINE IMPORTS ---
import ollama
import pyautogui
import pytweening

# --- UI IMPORTS (TEXTUAL) ---
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal
from textual.widgets import Header, Footer, Static, Log, DataTable, ProgressBar
from textual.coordinate import Coordinate

# --- CONFIGURATION (EDIT THESE) ---
EMAIL_USER = "" #<---- Email to listen to
EMAIL_PASS = "" # <--- Update this!
ALLOWED_SENDER = "" #<--- Sender Email
MODEL = "dolphin-llama3"

# --- PATHS ---
BASE_DIR = os.path.expanduser("~/Documents/Projects/ghost-protocol")
LOG_FILE = os.path.join(BASE_DIR, "ghost.log")
CMD_FILE = os.path.join(BASE_DIR, "ghost.cmd")

# --- GLOBAL STATE ---
STATE = {
    "status": "STANDBY",
    "current_action": "Waiting...",
    "last_action": "None",
    "duration": 0,
    "action_start_time": 0,
    "fatigue": 0,
    "session_start": None,
    "action_count": 0,
    "log_queue": [],
}

# --- HELPER: AGGRESSIVE JSON EXTRACTION (THE FIX) ---
def extract_clean_json(text):
    """
    Finds the largest substring bounded by { and } and tries to parse it.
    Handles Markdown, conversational filler, and single-quote errors.
    """
    try:
        # 1. Remove Markdown code blocks entirely
        text = re.sub(r'```json\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'```', '', text)
        
        # 2. Find the very first '{' and the very last '}'
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        
        if start_idx == -1 or end_idx == -1:
            return None

        # 3. Extract the candidate string
        candidate = text[start_idx : end_idx+1]
        
        # 4. Attempt Standard Parse
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            # 5. Fallback: Fix Single Quotes (Common Llama3 error)
            # This is risky but effective for simple AI responses
            fixed_candidate = candidate.replace("'", '"')
            return json.loads(fixed_candidate)
            
    except Exception:
        return None

# --- LOGGING UTILS ---
def add_log(msg):
    timestamp = datetime.now().strftime("%H:%M:%S")
    clean_msg = f"[{timestamp}] {msg}"
    try:
        if not os.path.exists(BASE_DIR): os.makedirs(BASE_DIR)
        with open(LOG_FILE, "a") as f: f.write(clean_msg + "\n")
    except: pass
    STATE["log_queue"].append(clean_msg)

def speak(text):
    safe_text = text.replace("'", "")
    os.system(f"say -v Samantha '{safe_text}' &")

def send_email_report(subject, body):
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USER
        msg['To'] = ALLOWED_SENDER
        msg['Subject'] = f"👻 GHOST REPORT: {subject}"
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASS)
        text = msg.as_string()
        server.sendmail(EMAIL_USER, ALLOWED_SENDER, text)
        server.quit()
        add_log(f"REPORT SENT: {subject}")
    except Exception as e:
        add_log(f"EMAIL ERROR: {e}")

# --- ACTIONS (PHYSICS) ---
def check_brake():
    return STATE["status"] != "ENGAGED"

def action_micro_jitter(duration):
    end = time.time() + duration
    while time.time() < end:
        if check_brake(): break
        x, y = pyautogui.position()
        pyautogui.moveTo(x + random.randint(-4, 4), y + random.randint(-4, 4), 0.2)
        time.sleep(random.uniform(1.0, 4.0))

def action_reading_scroll(duration):
    end = time.time() + duration
    while time.time() < end:
        if check_brake(): break
        pyautogui.scroll(random.randint(-10, -2))
        time.sleep(random.uniform(0.5, 2.5))
        if random.random() < 0.15: 
            pyautogui.scroll(random.randint(2, 5))
            time.sleep(1)

def action_typing_burst(duration):
    vocabulary = [
        "public async Task", "await _repo.SaveAsync()", "Console.WriteLine", 
        "var response = await client.Get()", "dotnet build", "git commit", 
        "Azure trigger", "SQL connection", "DependencyInjection", 
        "try { } catch (Exception ex)", "logger.LogInfo", "return Ok(res);"
    ]
    end = time.time() + duration
    while time.time() < end:
        if check_brake(): break
        word = random.choice(vocabulary)
        pyautogui.write(word + " ", interval=random.uniform(0.05, 0.15))
        time.sleep(random.uniform(0.5, 2.0))
        if random.random() < 0.3: pyautogui.press('enter')

def action_mouse_path():
    screen_w, screen_h = pyautogui.size()
    margin = 100
    dest_x = random.randint(margin, screen_w - margin)
    dest_y = random.randint(margin, screen_h - margin)
    if check_brake(): return
    pyautogui.moveTo(dest_x, dest_y, random.uniform(0.8, 2.0), tween=pytweening.easeInOutQuad)

def action_text_select():
    if check_brake(): return
    pyautogui.dragRel(random.randint(-100, 100), 0, duration=0.5, button='left')
    time.sleep(0.5)
    pyautogui.click()

def action_tab_switch():
    time.sleep(1)

# --- AI BRAIN ---
def ghost_loop():
    while True:
        if STATE["status"] != "ENGAGED":
            time.sleep(1)
            continue
            
        if STATE["session_start"] is None: STATE["session_start"] = time.time()
        elapsed_min = int((time.time() - STATE["session_start"]) / 60)
        fatigue = min(10, int(elapsed_min / 30) + 1)
        STATE["fatigue"] = fatigue

        # STRICT PROMPT
        SYSTEM_PROMPT = f"""
        You are a background process.
        Local time: {datetime.now().strftime("%H:%M")}
        
        Task: Output a JSON object for the next simulated mouse/keyboard action.
        Actions: TYPING_BURST, READING_SCROLL, TEXT_SELECT, MOUSE_PATH, TAB_SWITCH, MICRO_JITTER, IDLE_THINK.
        
        RULES:
        1. Output valid JSON only.
        2. Do NOT write explanations.
        3. Do NOT use Markdown.
        
        Example: {{"action": "MOUSE_PATH", "duration_seconds": 3, "reasoning": "Navigating"}}
        """
        
        try:
            response = ollama.chat(model=MODEL, messages=[{'role': 'system', 'content': SYSTEM_PROMPT}])
            content = response['message']['content']
            
            # Use Aggressive Extractor
            data = extract_clean_json(content)
            
            if data:
                action = data.get("action", "MICRO_JITTER")
                duration = data.get("duration_seconds", 10)
                reason = data.get("reasoning", "Working")

                # --- SUPERVISOR LOGIC (NO REPEATS) ---
                if action == STATE["last_action"]:
                    if action == "TYPING_BURST":
                        action = "READING_SCROLL"
                        reason = "Reviewing code (Auto-Switch)"
                    elif action == "READING_SCROLL":
                        action = "TEXT_SELECT"
                        reason = "Highlighting text (Auto-Switch)"
                    else:
                        action = "MICRO_JITTER"
                        reason = "Subconscious move (Auto-Switch)"
                
                if action == "IDLE_THINK" and duration > 15: duration = 15

                STATE["last_action"] = action
                STATE["current_action"] = f"{action}"
                STATE["duration"] = duration
                STATE["action_start_time"] = time.time()
                STATE["action_count"] += 1
                add_log(f"AI: {action} ({reason})")

                if action == "MICRO_JITTER": action_micro_jitter(duration)
                elif action == "READING_SCROLL": action_reading_scroll(duration)
                elif action == "MOUSE_PATH": action_mouse_path()
                elif action == "TEXT_SELECT": action_text_select()
                elif action == "TAB_SWITCH": action_tab_switch()
                elif action == "IDLE_THINK": time.sleep(duration)
                elif action == "TYPING_BURST": action_typing_burst(duration)
            else:
                # Log raw content length to help debug if it fails again
                add_log(f"AI Error: No JSON found (Raw len: {len(content)})")

        except Exception as e:
            add_log(f"AI Glitch: {e}")
            time.sleep(5)

# --- LISTENERS ---
def local_listener():
    if not os.path.exists(CMD_FILE): open(CMD_FILE, 'w').close()
    while True:
        try:
            with open(CMD_FILE, "r+") as f:
                cmd = f.read().strip().upper()
                if cmd:
                    if "DISENGAGE" in cmd:
                        STATE["status"] = "STANDBY"
                        add_log("CMD: DISENGAGED")
                        speak("Disengaged")
                    elif "ENGAGE" in cmd:
                        STATE["status"] = "ENGAGED"
                        STATE["session_start"] = time.time()
                        add_log("CMD: ENGAGED")
                        speak("Engaged")
                    f.seek(0); f.truncate()
        except: pass
        time.sleep(0.5)

def email_listener():
    while True:
        try:
            mail = imaplib.IMAP4_SSL("imap.gmail.com")
            mail.login(EMAIL_USER, EMAIL_PASS)
            mail.select("inbox")
            status, messages = mail.search(None, f'(UNSEEN FROM "{ALLOWED_SENDER}")')
            
            if messages[0]:
                for e_id in messages[0].split():
                    _, msg_data = mail.fetch(e_id, "(RFC822)")
                    for response_part in msg_data:
                        if isinstance(response_part, tuple):
                            msg = email.message_from_bytes(response_part[1])
                            subject = decode_header(msg["Subject"])[0][0]
                            if isinstance(subject, bytes): subject = subject.decode()
                            
                            add_log(f"EMAIL: {subject}")
                            if "Engage Ghost" in subject:
                                STATE["status"] = "ENGAGED"
                                STATE["session_start"] = time.time()
                                speak("Remote Engage")
                            elif "Disengage Ghost" in subject:
                                STATE["status"] = "STANDBY"
                                speak("Remote Disengage")
                    mail.store(e_id, '+FLAGS', '\\Deleted')
            mail.logout()
        except: pass
        time.sleep(10)

def reporter_loop():
    last_status = "STANDBY"
    last_report = time.time()
    while True:
        curr = STATE["status"]
        now = time.time()
        if curr != last_status:
            send_email_report(f"Protocol {curr}", f"State changed to {curr}")
            last_status = curr
            last_report = now
        if curr == "ENGAGE" and (now - last_report) > 1800:
            send_email_report("30-Min Log", "System Active")
            last_report = now
        time.sleep(5)

# --- NEW UI (COMMAND CENTER V3) ---
from textual.containers import Grid, Vertical, Horizontal

class PulseApp(App):
    TITLE = "GHOST PROTOCOL: DREADNOUGHT"
    
    CSS = """
    /* --- THEME COLORS --- */
    $bg: #050505;
    $panel-bg: #0a0a0a;
    $matrix-green: #00ff00;
    $alert-red: #ff0000;
    
    Screen { background: $bg; }
    
    /* --- 1. STATUS BANNER (The Big Top Box) --- */
    #status_container {
        height: 5;
        dock: top;
        margin-bottom: 1;
    }
    
    .status_box {
        height: 100%;
        width: 100%;
        align: center middle;
        border: heavy $matrix-green;
        background: #001100;
        color: $matrix-green;
        text-style: bold;
        content-align: center middle; /* Centers text vertically/horizontally */
        text-opacity: 100%;
    }
    
    .status_disengaged {
        border: heavy $alert-red;
        background: #220000;
        color: $alert-red;
    }

    #status_text {
        width: 100%;
        text-align: center;
    }

    /* --- 2. MIDDLE DASHBOARD (Split View) --- */
    #dashboard_middle {
        height: 14; /* Fixed height for stats area */
        layout: grid;
        grid-size: 2; /* 2 Columns: Stats Left, Progress Right */
        grid-columns: 1fr 1fr; /* Equal width */
        grid-gutter: 1;
        margin-bottom: 1;
    }

    /* LEFT: The 6-Card Stat Grid */
    #stats_grid {
        layout: grid;
        grid-size: 2;
        grid-gutter: 1;
        height: 100%;
    }

    .stat_card {
        background: $panel-bg;
        border: solid #333;
        height: 100%; 
        width: 100%;
        padding: 0 1;
        align: center middle; /* Center content inside card */
    }
    
    .stat_label { color: #666; text-style: bold; }
    .stat_value { color: #fff; text-style: bold; }

    /* RIGHT: The Action/Progress Panel */
    #action_panel {
        background: $panel-bg;
        border: solid #333;
        height: 100%;
        padding: 1 2;
        align: center middle;
    }

    ProgressBar {
        width: 100%;
        margin-top: 1;
        margin-bottom: 1;
        tint: $matrix-green;
    }

    /* --- 3. LOGS --- */
    Log {
        border: heavy #333;
        background: #000;
        color: #0f0;
        height: 1fr; /* Takes all remaining space */
    }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        
        # 1. STATUS BANNER
        with Container(id="status_container"):
            with Container(id="status_box", classes="status_box status_disengaged"):
                yield Static("🛑 SYSTEM DISENGAGED", id="status_text")

        # 2. MIDDLE DASHBOARD
        with Container(id="dashboard_middle"):
            
            # LEFT COL: Stats Grid
            with Container(id="stats_grid"):
                # Row 1
                with Vertical(classes="stat_card"):
                    yield Static("🧠 FATIGUE", classes="stat_label")
                    yield Static("0/10", id="val_fatigue", classes="stat_value")
                with Vertical(classes="stat_card"):
                    yield Static("⚡ CPU LOAD", classes="stat_label")
                    yield Static("0%", id="val_cpu", classes="stat_value")
                # Row 2
                with Vertical(classes="stat_card"):
                    yield Static("🤖 ACTIONS", classes="stat_label")
                    yield Static("0", id="val_actions", classes="stat_value")
                with Vertical(classes="stat_card"):
                    yield Static("⏱️ SESSION", classes="stat_label")
                    yield Static("00:00", id="val_session", classes="stat_value")
                # Row 3
                with Vertical(classes="stat_card"):
                    yield Static("⬆️ UPLOAD", classes="stat_label")
                    yield Static("0 MB", id="val_up", classes="stat_value")
                with Vertical(classes="stat_card"):
                    yield Static("⬇️ DOWNLOAD", classes="stat_label")
                    yield Static("0 MB", id="val_down", classes="stat_value")

            # RIGHT COL: Action Panel
            with Vertical(id="action_panel"):
                yield Static("CURRENT OPERATION:", classes="stat_label")
                yield Static("WAITING...", id="lbl_action", classes="stat_value")
                yield ProgressBar(total=100, show_eta=True, id="action_timer")
                yield Static("IDLE", id="lbl_timer_text", classes="stat_label")

        # 3. LOGS
        yield Log(id="logs", highlight=True, max_lines=1000)
        yield Footer()

    def on_mount(self):
        self.set_interval(0.1, self.update_ui)

    def update_ui(self):
        # A. LOGS
        log_widget = self.query_one(Log)
        while STATE["log_queue"]:
            log_widget.write_line(STATE["log_queue"].pop(0))

        # B. STATUS TOGGLE (Red/Green)
        box = self.query_one("#status_box")
        txt = self.query_one("#status_text")
        
        if STATE["status"] == "ENGAGED":
            txt.update("👻 GHOST PROTOCOL ENGAGED")
            if "status_disengaged" in box.classes:
                box.remove_class("status_disengaged")
        else:
            txt.update("🛑 SYSTEM DISENGAGED")
            if "status_disengaged" not in box.classes:
                box.add_class("status_disengaged")

        # C. STATS UPDATE
        session_time = "00:00"
        if STATE["session_start"]:
            s = int(time.time() - STATE["session_start"])
            session_time = f"{s//3600:02}:{(s%3600)//60:02}:{s%60:02}"
        
        net = psutil.net_io_counters()
        
        self.query_one("#val_fatigue", Static).update(f"{STATE['fatigue']}/10")
        self.query_one("#val_cpu", Static).update(f"{psutil.cpu_percent()}%")
        self.query_one("#val_actions", Static).update(str(STATE["action_count"]))
        self.query_one("#val_session", Static).update(session_time)
        self.query_one("#val_up", Static).update(f"{net.bytes_sent/1024/1024:.1f} MB")
        self.query_one("#val_down", Static).update(f"{net.bytes_recv/1024/1024:.1f} MB")

        # D. PROGRESS BAR
        bar = self.query_one(ProgressBar)
        lbl_action = self.query_one("#lbl_action")
        lbl_text = self.query_one("#lbl_timer_text")

        if STATE["status"] == "ENGAGED" and STATE["action_start_time"] > 0:
            elapsed = time.time() - STATE["action_start_time"]
            total = max(1, STATE["duration"])
            remaining = max(0, total - elapsed)
            pct = min(100, (elapsed / total) * 100)
            
            bar.update(progress=pct, total=100)
            lbl_action.update(str(STATE['current_action']))
            lbl_text.update(f"{int(remaining)}s remaining")
        else:
            bar.update(progress=0)
            lbl_action.update("WAITING...")
            lbl_text.update("System Standby")
# --- MAIN ENTRY ---
if __name__ == "__main__":
    for t in [ghost_loop, email_listener, local_listener, reporter_loop]:
        threading.Thread(target=t, daemon=True).start()
    app = PulseApp()
    app.run()