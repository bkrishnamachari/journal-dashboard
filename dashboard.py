#!/usr/bin/env python3
"""
Project Journal Dashboard — local server
Run: python dashboard.py
Then open: http://localhost:5555
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from flask import Flask, jsonify, request, send_from_directory
import json, os, uuid, re, subprocess, shutil
from datetime import datetime, date
from pathlib import Path

app = Flask(__name__, static_folder=".")
CONFIG_PATH = Path.home() / ".project-dashboard.json"

# ── Config helpers ─────────────────────────────────────────────────────────────

def load_cfg():
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    else:
        cfg = {"projects": []}
    # backfill position for existing projects that lack it
    changed = False
    for i, p in enumerate(cfg["projects"]):
        if "position" not in p:
            p["position"] = i
            changed = True
    if changed:
        save_cfg(cfg)
    return cfg

def save_cfg(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

# ── Journal helpers ────────────────────────────────────────────────────────────

def journal_path(proj_path):
    return Path(proj_path) / ".claude-journal.md"

def read_journal(proj_path):
    p = journal_path(proj_path)
    return p.read_text(encoding="utf-8") if p.exists() else None

def last_entry_date(journal):
    if not journal:
        return None
    m = re.search(r"## (\d{4}-\d{2}-\d{2})", journal)
    return m.group(1) if m else None

def days_since(date_str):
    if not date_str:
        return None
    try:
        d = date.fromisoformat(date_str)
        return (date.today() - d).days
    except Exception:
        return None

def extract_preview(journal):
    if not journal:
        return {}
    out = {}
    for field in ["Next probe", "Remember on return", "What changed", "What we learned"]:
        m = re.search(rf"\*\*{field}:\*\* (.+)", journal)
        if m:
            out[field] = m.group(1).strip()
    return out

def infer_name(path, journal):
    if journal:
        m = re.search(r"# Project Journal — (.+)", journal)
        if m:
            return m.group(1).strip()
    return Path(path).name

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/api/browse-directory", methods=["POST"])
def browse_directory():
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    folder = filedialog.askdirectory(title="Select project directory")
    root.destroy()
    if not folder:
        return jsonify({"path": ""})
    return jsonify({"path": folder})

@app.route("/api/projects", methods=["GET", "POST"])
def projects_route():
    cfg = load_cfg()

    if request.method == "POST":
        data = request.json or {}
        path = str(data.get("path", "")).strip().rstrip("/")
        # expand ~ and env vars
        path = os.path.expanduser(os.path.expandvars(path))
        if not os.path.isdir(path):
            return jsonify({"error": f"Directory not found: {path}"}), 400
        # check for duplicates
        if any(p["path"] == path for p in cfg["projects"]):
            return jsonify({"error": "Project already registered"}), 400
        journal = read_journal(path)
        proj = {
            "id": str(uuid.uuid4()),
            "name": infer_name(path, journal),
            "path": path,
            "priority": "active",
            "added": date.today().isoformat(),
            "position": len(cfg["projects"]),
        }
        cfg["projects"].append(proj)
        save_cfg(cfg)
        return jsonify(_enrich(proj))

    return jsonify([_enrich(p) for p in cfg["projects"]])

def _enrich(p):
    journal = read_journal(p["path"])
    led = last_entry_date(journal)
    return {
        **p,
        "has_journal": journal is not None,
        "last_entry": led,
        "days_stale": days_since(led),
        "preview": extract_preview(journal),
    }

@app.route("/api/projects/reorder", methods=["POST"])
def reorder_projects():
    data = request.json or {}
    ids = data.get("ids", [])
    if not ids:
        return jsonify({"error": "Missing ids"}), 400
    cfg = load_cfg()
    lookup = {p["id"]: p for p in cfg["projects"]}
    for i, pid in enumerate(ids):
        if pid in lookup:
            lookup[pid]["position"] = i
    save_cfg(cfg)
    return jsonify({"ok": True})

@app.route("/api/projects/<pid>", methods=["GET", "PUT", "DELETE"])
def project_route(pid):
    cfg = load_cfg()
    proj = next((p for p in cfg["projects"] if p["id"] == pid), None)
    if not proj:
        return jsonify({"error": "Not found"}), 404

    if request.method == "DELETE":
        cfg["projects"] = [p for p in cfg["projects"] if p["id"] != pid]
        save_cfg(cfg)
        return jsonify({"ok": True})

    if request.method == "PUT":
        data = request.json or {}
        for k in ["name", "priority"]:
            if k in data:
                proj[k] = data[k]
        save_cfg(cfg)
        return jsonify(_enrich(proj))

    # GET — include full journal
    journal = read_journal(proj["path"])
    return jsonify({**_enrich(proj), "journal": journal or ""})

@app.route("/api/projects/<pid>/note", methods=["POST"])
def add_note(pid):
    cfg = load_cfg()
    proj = next((p for p in cfg["projects"] if p["id"] == pid), None)
    if not proj:
        return jsonify({"error": "Not found"}), 404

    note = (request.json or {}).get("note", "").strip()
    if not note:
        return jsonify({"error": "Empty note"}), 400

    jp = journal_path(proj["path"])
    today = date.today().isoformat()
    entry = f"\n## {today} (note)\n\n**Note:** {note}\n"

    if jp.exists():
        content = jp.read_text(encoding="utf-8")
        # insert after the header separator
        if "\n---\n" in content:
            idx = content.index("\n---\n") + 5
            content = content[:idx] + entry + content[idx:]
        else:
            content = entry + "\n" + content
    else:
        content = f"# Project Journal — {proj['name']}\n\n---\n{entry}"

    jp.write_text(content, encoding="utf-8")
    return jsonify({"ok": True})

@app.route("/api/search")
def search_route():
    q = request.args.get("q", "").strip().lower()
    if not q:
        return jsonify([])
    cfg = load_cfg()
    results = []
    for p in cfg["projects"]:
        journal = read_journal(p["path"])
        if not journal:
            continue
        if q in journal.lower():
            matches = [
                line.strip()
                for line in journal.splitlines()
                if q in line.lower() and line.strip() and not line.startswith("#")
            ][:3]
            results.append({
                "project_id": p["id"],
                "project_name": p["name"],
                "priority": p["priority"],
                "matches": matches,
            })
    return jsonify(results)

@app.route("/api/timeline")
def timeline_route():
    cfg = load_cfg()
    events = []
    for p in cfg["projects"]:
        journal = read_journal(p["path"])
        if not journal:
            continue
        pattern = re.compile(
            r"## (\d{4}-\d{2}-\d{2}[^\n]*)\n(.*?)(?=\n## |\Z)", re.DOTALL
        )
        for m in pattern.finditer(journal):
            header = m.group(1).strip()
            body = m.group(2).strip()
            date_str = header[:10]
            changed = re.search(r"\*\*What changed:\*\* (.+)", body)
            probe = re.search(r"\*\*Next probe:\*\* (.+)", body)
            events.append({
                "date": date_str,
                "label": header,
                "project_id": p["id"],
                "project_name": p["name"],
                "priority": p["priority"],
                "changed": changed.group(1) if changed else None,
                "probe": probe.group(1) if probe else None,
                "is_note": "(note)" in header,
            })
    events.sort(key=lambda x: x["date"], reverse=True)
    return jsonify(events[:80])

@app.route("/api/chat", methods=["POST"])
def chat_route():
    claude_cmd = shutil.which("claude")
    if not claude_cmd:
        return jsonify({"error": "Claude CLI not found. Install it first."}), 500

    cfg = load_cfg()
    data = request.json or {}
    messages = data.get("messages", [])

    # Build journal context
    ctx = ""
    for p in cfg["projects"]:
        journal = read_journal(p["path"])
        ctx += f"\n\n### {p['name']}  [priority: {p['priority']}]  [path: {p['path']}]\n"
        ctx += (journal[:2500] if journal else "(no journal yet)")

    system = f"""You are a project intelligence assistant embedded in a research dashboard.
You have read-only access to the user's project journals and can suggest actions.

Today: {date.today().isoformat()}

=== PROJECT JOURNALS ===
{ctx}
========================

Answer questions about any project concisely. When asked to take action, respond with
a structured action block after your text explanation, like:

To change priority:
<action>{{"type":"update_priority","project_name":"...","priority":"focus|active|low|inactive"}}</action>

To rename a project:
<action>{{"type":"rename","project_name":"...","new_name":"..."}}</action>

To add a note:
<action>{{"type":"add_note","project_name":"...","note":"..."}}</action>

Be concise. Prioritize insight over summary. Surface risks, stale projects, and hidden connections."""

    # Format multi-turn history as Human:/Assistant: blocks
    history = ""
    for msg in messages:
        role = "Human" if msg["role"] == "user" else "Assistant"
        history += f"\n\n{role}: {msg['content']}"

    prompt = f"{system}\n{history}"

    try:
        result = subprocess.run(
            [claude_cmd, "-p", "--output-format", "text", "--model", "sonnet"],
            input=prompt, capture_output=True, text=True, timeout=120, encoding="utf-8",
        )
        if result.returncode != 0:
            err = result.stderr.strip()[:200] if result.stderr else "Unknown error"
            return jsonify({"error": f"Claude CLI error: {err}"}), 500
        return jsonify({"text": result.stdout.strip()})
    except subprocess.TimeoutExpired:
        return jsonify({"error": "Request timed out (120s)."}), 504
    except Exception as e:
        return jsonify({"error": str(e)[:200]}), 500

# ── Main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print()
    print("  Project Dashboard")
    print("  \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500")
    print("  http://localhost:5555")
    print()
    print("  Press Ctrl+C to stop")
    print()
    app.run(port=5555, debug=False)
