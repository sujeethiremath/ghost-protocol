# 👻 Ghost Protocol: Dreadnought
### AI-Driven Activity Simulation & Command Center

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Ollama](https://img.shields.io/badge/AI-Ollama-orange)
![Textual](https://img.shields.io/badge/UI-Textual-green)

**Ghost Protocol** is a sophisticated background automation tool designed to simulate realistic human computer interaction. Unlike standard "mouse jigglers," this system uses a local Large Language Model (LLM) to make context-aware decisions about what to do next (coding, scrolling, browsing, idling), ensuring the activity pattern is indistinguishable from a real user.

It features a high-fidelity **Cyberpunk TUI (Terminal User Interface)** for real-time telemetry, monitoring CPU/RAM usage, network traffic, and AI decision logic.

## 🚀 Features

* **🧠 AI Brain:** Uses `ollama` (Llama3/Phi3) to decide actions based on "fatigue" levels and session duration.
* **🖱️ Human Physics:** Mouse movements use `pytweening` for non-linear, human-like arcs and acceleration.
* **🖥️ Dreadnought Dashboard:** A `textual`-based TUI featuring live logs, status toggles, and resource monitoring.
* **📧 Remote Ops:** Engage or Disengage the protocol remotely via email triggers.
* **🛡️ Supervisor Logic:** Prevents repetitive actions (e.g., won't scroll twice in a row) to maintain realism.

## 🛠️ Prerequisites

* **macOS** (Required for `pyautogui` permissions and `say` commands).
* **Python 3.10+**
* **Ollama** installed and running.

## 📦 Installation

1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/YOUR_USERNAME/ghost-protocol.git](https://github.com/YOUR_USERNAME/ghost-protocol.git)
    cd ghost-protocol
    ```

2.  **Set up Virtual Environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Pull the AI Model:**
    This project uses `dolphin-llama3` by default for its unhinged/creative responses, but can be configured for others.
    ```bash
    ollama pull dolphin-llama3
    ```

## ⚙️ Configuration

Open `pulse_master.py` and configure the top section:

```python
EMAIL_USER = "your_email@gmail.com"
EMAIL_PASS = "your_app_password" # Use App Passwords, not your login password!
ALLOWED_SENDER = "your_phone_email@gmail.com"
MODEL = "dolphin-llama3"



Note: You must grant "Accessibility" permissions to your Terminal/VS Code in macOS System Settings for the mouse control to work.

🕹️ Usage
Activate the Environment:

Bash
source venv/bin/activate
Run the Command Center:

Bash
python3 pulse_master.py
Controls:

The system starts in STANDBY (Red).

To Engage: Send an email with subject "Engage Ghost Protocol" OR run echo "ENGAGE" > ghost.cmd in a separate terminal.

To Disengage: Send an email with subject "Disengage Ghost Protocol".

⚠️ Disclaimer
This software is for educational purposes only. The author is not responsible for any misuse of this tool. Use responsibly.