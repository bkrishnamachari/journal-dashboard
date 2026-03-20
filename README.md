# Project Journal Dashboard

A local dashboard for people who use [Claude Code](https://docs.anthropic.com/en/docs/claude-code) to work on multiple projects and want a single place to see where everything stands.

Each project you work on gets a **card** showing its current status, what changed last session, and what to do next — all pulled automatically from `.claude-journal.md` files in each project directory.

## What it does

- **Project cards** — Each registered project gets a card showing its name, priority level, last activity date, and a preview of the most recent journal entry (what changed, what's next).
- **Priority levels** — Organize projects as *focus*, *active*, *low*, or *inactive*. Cards are color-coded and sorted by priority.
- **Drag-and-drop** — Reorder cards within the same priority group by dragging them.
- **Journal viewer** — Click any card to open a side panel with the full journal rendered as Markdown.
- **Quick notes** — Add timestamped notes to any project's journal directly from the dashboard.
- **Timeline** — See a chronological feed of journal entries across all your projects.
- **Search** — Full-text search across all journals.
- **AI chat** — Ask questions about your projects using Claude (requires Claude Code CLI). It reads all your journals and can suggest priority changes, surface stale projects, and spot connections.
- **Dark/light mode** — Toggle between themes; your preference is saved.
- **Desktop shortcut** — One-click launcher that starts the server and opens your browser.

## Prerequisites

- **Python 3.8+** with `pip`
- **Claude Code CLI** — needed for the AI chat feature and for generating journal entries. Install it from the [Claude Code docs](https://docs.anthropic.com/en/docs/claude-code).

## Setup

### 1. Clone this repo

```bash
git clone https://github.com/bkrishnamachari/journal-dashboard.git
cd journal-dashboard
```

### 2. Install the Python dependency

```bash
pip install -r requirements.txt
```

That's it — the only dependency is Flask.

### 3. Start the dashboard

```bash
python dashboard.py
```

Then open [http://localhost:5555](http://localhost:5555) in your browser.

### 4. (Optional) Create a desktop shortcut

On Windows, double-click `create-shortcut.bat` (or run it from a terminal). This places a **"Project Dashboard"** shortcut on your Desktop that:

1. Starts the server if it's not already running
2. Opens the dashboard in your default browser

You can also run `start-dashboard.bat` directly from this folder at any time.

## Populating your project cards

The dashboard reads `.claude-journal.md` files from each project directory you register. To generate these journals, install the **Project Journal skill** for Claude Code:

**https://github.com/bkrishnamachari/project-journal-skill**

Once the skill is installed, say **"wrap up"** at the end of a Claude Code session in any project, and it will write a structured journal entry capturing what changed, what you learned, and what to do next. Say **"resume"** or **"pick up where I left off"** at the start of a session to get a briefing.

The dashboard picks up these journal files automatically — just register the project directory and the card will show the latest entry.

### Registering projects

1. Click **"+ Add Project"** in the dashboard
2. Browse to (or paste the path of) any project directory on your machine
3. The dashboard reads the `.claude-journal.md` in that directory and creates a card

You can register as many projects as you like. Project data is stored in `~/.project-dashboard.json`.

## How it works

```
~/.project-dashboard.json          Dashboard config (list of registered projects)
    |
    v
[dashboard.py]                     Local Flask server on port 5555
    |
    +-- reads .claude-journal.md   From each registered project directory
    |
    +-- serves index.html          Single-file frontend (no build step)
    |
    +-- calls `claude` CLI         For the AI chat feature
```

- **No cloud, no database.** Everything runs locally. Your journals stay on your machine.
- **No build step.** The frontend is a single HTML file with inline CSS and JS.
- **No API keys needed.** The AI chat feature piggybacks on your existing Claude Code CLI authentication.

## Privacy note

The dashboard runs entirely on your machine. Your journals and project data never leave localhost — with one exception: when you use the **AI chat** feature, your journal contents and project directory paths are passed to the Claude Code CLI, which sends them to Anthropic's API. If your journals contain sensitive information, be aware of this before using the chat panel.

## File overview

| File | Purpose |
|---|---|
| `dashboard.py` | Flask server — reads journals, serves the UI, handles API calls |
| `index.html` | The entire frontend — cards, panels, timeline, search, chat |
| `start-dashboard.bat` | Windows launcher script (starts server + opens browser) |
| `create-shortcut.bat` | One-time script to create a Desktop shortcut (Windows) |
| `requirements.txt` | Python dependencies (just Flask) |

## License

[PolyForm Noncommercial 1.0.0](LICENSE.md)
