import os
import subprocess
import sys
import time
import webbrowser
from flask import Flask, render_template_string

app = Flask(__name__)

VERSIONS = [
    {
        "id": "V1",
        "port": 5001,
        "folder": "CIUX_Birthday_Assistant_V1",
        "title": "V1 — Deterministic Rule-Based",
        "pipeline": "Utterance → Explicit Keyword Rules (rules.py) → Excel Filter → Template",
        "details": "No ML, no LLM, no memory. Works only on exact phrased rules; fails on paraphrasing.",
        "test_query": "What are the upcoming birthdays?"
    },
    {
        "id": "V2",
        "port": 5002,
        "folder": "CIUX_Birthday_Assistant_V2",
        "title": "V2 — Modular NLU + Service",
        "pipeline": "Utterance → NLU Parser (nlu.py) → Structured JSON → Query Service (service.py)",
        "details": "Separates language understanding from Excel data querying. Stateless (forgets previous turn).",
        "test_query": "Count nephew birthdays in September."
    },
    {
        "id": "V3",
        "port": 5003,
        "folder": "CIUX_Birthday_Assistant_V3",
        "title": "V3 — Dialogue State & Clarification",
        "pipeline": "Utterance → NLU → Dialogue State (dialogue.py) → Clarification / Query Service",
        "details": "Remembers context across turns ('What about October?') and asks clarification when ambiguous ('When is my nephew's birthday?').",
        "test_query": "When is my nephew's birthday?"
    },
    {
        "id": "V4",
        "port": 5004,
        "folder": "CIUX_Birthday_Assistant_V4",
        "title": "V4 — LLM-Assisted NLU + Dataset Grounding",
        "pipeline": "Utterance → LLM JSON Parser (llm_nlu.py) → Strict Excel ID Grounding → Service",
        "details": "LLM extracts structured JSON only; never touches Excel directly. Prevents hallucinated dates/names.",
        "test_query": "Where does Rahul Patil stay?"
    },
    {
        "id": "V5",
        "port": 5005,
        "folder": "CIUX_Birthday_Assistant_V5",
        "title": "V5 — Voice Conversational Interface (VUI)",
        "pipeline": "Speech Input (STT) → NLU & State → Grounded Service → Spoken Output (TTS)",
        "details": "Adds hands-free Web Speech API microphone input, speech synthesis output, and barge-in ('Stop Speaking') control.",
        "test_query": "Count nephew birthdays in September."
    }
]

HTML_PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>CIUX Birthday Assistant — Master Live Demo (V1–V5)</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #f4f6fb; color: #1e293b; margin: 0; padding: 32px; }
    .container { max-width: 1050px; margin: 0 auto; }
    .header { background: #0f172a; color: white; padding: 24px 32px; border-radius: 14px; margin-bottom: 24px; }
    .header h1 { margin: 0 0 6px 0; font-size: 26px; }
    .header p { margin: 0; color: #cbd5e1; font-size: 14px; }
    .grid { display: grid; gap: 16px; }
    .card { background: white; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px 24px; display: flex; justify-content: space-between; align-items: center; gap: 20px; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }
    .card h2 { margin: 0 0 6px 0; font-size: 18px; color: #0f172a; }
    .pipeline { font-family: monospace; background: #eff6ff; color: #1d4ed8; padding: 4px 8px; border-radius: 6px; font-size: 13px; display: inline-block; margin-bottom: 8px; }
    .desc { margin: 0 0 8px 0; font-size: 14px; color: #475569; }
    .sample { font-size: 13px; color: #0f766e; font-weight: 500; }
    .btn { background: #2563eb; color: white; text-decoration: none; padding: 12px 20px; border-radius: 8px; font-weight: 600; white-space: nowrap; }
    .btn:hover { background: #1d4ed8; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>CIUX Birthday Assistant — Live Demo Control Panel (V1 to V5)</h1>
      <p>GM University · UE24CS3540 Conversational Interfaces &amp; UX · All 5 Versions Running Live Simultaneously</p>
    </div>
    <div class="grid">
      {% for v in versions %}
      <div class="card">
        <div>
          <h2>{{ v.title }}</h2>
          <div class="pipeline">{{ v.pipeline }}</div>
          <p class="desc">{{ v.details }}</p>
          <div class="sample">Live Demo Query: "{{ v.test_query }}"</div>
        </div>
        <a class="btn" href="http://127.0.0.1:{{ v.port }}" target="_blank">Launch {{ v.id }} Live ↗</a>
      </div>
      {% endfor %}
    </div>
  </div>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML_PAGE, versions=VERSIONS)

def start_all_servers():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    processes = []
    for v in VERSIONS:
        folder_path = os.path.join(base_dir, v["folder"])
        venv_python = os.path.join(folder_path, ".venv", "Scripts", "python.exe")
        py_exec = venv_python if os.path.exists(venv_python) else sys.executable

        # Run each Flask app on its own port
        code = (
            f"import sys; sys.path.insert(0, r'{folder_path}'); "
            f"import app; app.app.run(host='127.0.0.1', port={v['port']}, debug=False)"
        )
        p = subprocess.Popen([py_exec, "-c", code], cwd=folder_path)
        processes.append(p)
        print(f"[STARTED] {v['title']} -> http://127.0.0.1:{v['port']}")
    return processes

if __name__ == "__main__":
    procs = start_all_servers()
    time.sleep(2)
    webbrowser.open("http://127.0.0.1:5000")
    try:
        app.run(host="127.0.0.1", port=5000, debug=False)
    finally:
        for p in procs:
            p.terminate()