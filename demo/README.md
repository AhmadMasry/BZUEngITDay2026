# Self-Hosted AI Coding Assistant — Demo

A hands-on tutorial for the **BZU Engineering & IT Open Day 2026** showing how to run an AI coding assistant entirely on your own machine — no cloud account, no API key — using **Ollama**, **OpenCode**, and **VS Code**.

By the end you will have:

1. A local LLM running through Ollama.
2. The OpenCode CLI talking to that local model.
3. VS Code wired to the same model for in-editor completions and chat.
4. A small Flask app you can extend with the assistant's help.

---

## 0. Prerequisites

- **macOS, Linux, or Windows**.
- A terminal you are comfortable with.
- At least **8 GB of RAM** (more is better — see the model picker below).

---

## 1. Install Ollama and pick a coding model

Ollama is the runtime that downloads and serves LLMs locally.

### Install

- **macOS / Windows:** download the installer from <https://ollama.com/download> and run it.
- **Linux:**
  ```bash
  curl -fsSL https://ollama.com/install.sh | sh
  ```

Once installed, verify it's running:

```bash
ollama --version
ollama list        # should print an empty table at first
```

Ollama exposes a local HTTP API at `http://localhost:11434` — that's the endpoint OpenCode and VS Code will talk to.

### Pick a model that fits your laptop

The models below are picked by tag. Each tag bundles multiple quantizations under the hood (q4_K_M, q8_0, bf16, mlx, …); Ollama selects the one best suited to your hardware. On Apple Silicon, inference is GPU-accelerated through Metal.

We mix two model families:

- **`qwen3.5`** — newest general-purpose generation, 256K context, very capable on coding tasks.
- **`qwen3-coder`** / **`qwen3.5:*-coding-*`** — coder-fine-tuned MoE models with ~3B active params (fast despite the size).

| Your RAM / GPU | Recommended model | Size on disk | Command |
|---|---|---|---|
| **< 8 GB** | `qwen3.5:4b` *(or `:2b` on very tight RAM)* | ~3.4 GB / ~2.7 GB | `ollama pull qwen3.5:4b` |
| **~ 16 GB** | `qwen3.5:9b` | ~6.6 GB | `ollama pull qwen3.5:9b` |
| **32 GB +**, generic hardware (Apple Silicon, older NVIDIA, AMD, CPU) | `qwen3-coder:30b` *(MoE, ~3B active)* | ~19 GB | `ollama pull qwen3-coder:30b` |
| **32 GB +**, RTX 50-series / Blackwell GPU | `qwen3.5:35b-a3b-coding-nvfp4` *(MoE, ~3B active, FP4)* | ~22 GB | `ollama pull qwen3.5:35b-a3b-coding-nvfp4` |

> **Why two top-tier options?** `qwen3-coder:30b` ships with broadly-portable `q4_K_M` weights — great on Apple Silicon and any NVIDIA card. `qwen3.5:35b-a3b-coding-nvfp4` is newer and coder-tuned, but its FP4 quantization is designed for NVIDIA Blackwell GPUs (RTX 50-series and up); it will still run elsewhere, just without the hardware speedup.

> **Other alternatives** worth a look once you're set up: `qwen2.5-coder:7b` (older but still excellent, especially for fill-in-middle autocomplete) and `deepseek-coder-v2:16b` (strong reasoning on 24 GB+).

Test the model from the terminal:

```bash
ollama run qwen3.5:9b "Write a Python function that reverses a string."
```

If you get a response, you have a fully working local LLM.

---

## 2. Install OpenCode and point it at Ollama

[OpenCode](https://opencode.ai/) is an open-source, terminal-first AI coding agent. We'll configure it to use the Ollama model you just pulled — no API key required.

### Install

Pick one:

```bash
# Recommended — official installer
curl -fsSL https://opencode.ai/install | bash

# Or via npm
npm install -g opencode-ai

# Or via Homebrew (macOS)
brew install sst/tap/opencode
```

Verify:

```bash
opencode --version
```

### Configure Ollama as a provider

Create (or edit) `~/.config/opencode/opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "ollama": {
      "npm": "@ai-sdk/openai-compatible",
      "options": {
        "baseURL": "http://localhost:11434/v1"
      },
      "models": {
        "qwen3.5:9b": { "name": "Qwen 3.5 9B (local)" }
      }
    }
  },
  "model": "ollama/qwen3.5:9b"
}
```

Replace the model id with whichever tag you pulled in step 1. Launch OpenCode from any project directory:

```bash
cd /path/to/your/project
opencode
```

You should see Ollama listed as the active provider in the status bar.

---

## 3. Use the model from VS Code

You have two good options — pick whichever fits your workflow.

### Option A — Continue (direct Ollama integration)

[Continue](https://www.continue.dev/) is a free, open-source VS Code extension that talks to Ollama natively.

1. Install **Continue** from the VS Code Marketplace (search "Continue").
2. Open the Continue side panel, click the model dropdown → **Add Chat Model**.
3. Choose **Ollama** as the provider, then select your pulled model (e.g. `qwen3.5:9b`).
4. (Optional but recommended) Add a separate **tab-completion** model. For fill-in-middle autocomplete the older coder-tuned series still wins — pull `qwen2.5-coder:1.5b` or `:3b` and assign it to Continue's autocomplete slot. Reserve `qwen3.5` for chat and edits.

You now have inline chat (`Cmd/Ctrl + L`), edit-in-place (`Cmd/Ctrl + I`), and autocomplete — all powered locally.

### Option B — Use OpenCode inside VS Code's terminal

If you prefer the OpenCode agent experience (multi-step tool use, file edits, planning):

1. Open VS Code's integrated terminal (`` Ctrl + ` ``).
2. Run `opencode` in your project root.
3. Drive everything from the terminal panel — file edits OpenCode makes will refresh in VS Code automatically.

You can run both options at once: Continue for quick autocomplete, OpenCode for larger refactors.

---

## 4. Run the demo Flask app

The repo includes a tiny Flask app (`app.py`) — a one-page "Items" list backed by SQLite — that we'll use as the codebase to experiment with the assistant.

### 4.1 Install Python 3.14

The project pins `requires-python = ">=3.14"`. If you don't have it, the easiest path is to let `uv` install it for you in the next step — `uv` can manage Python versions automatically.

Alternatively, install Python yourself:

- **macOS:** `brew install python@3.14`
- **Linux:** use your distro's package manager or [pyenv](https://github.com/pyenv/pyenv).
- **Windows:** download from <https://www.python.org/downloads/>.

### 4.2 Install `uv`

[`uv`](https://github.com/astral-sh/uv) is an extremely fast Python package and project manager from Astral. We use it to create the virtual environment, install dependencies, and run the app.

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or via Homebrew
brew install uv
```

Verify:

```bash
uv --version
```

### 4.3 Install dependencies and run the app

From the `demo/` folder:

```bash
cd demo

# Pull a matching Python interpreter if you don't have 3.14 yet
uv python install 3.14

# Add Flask to the project (writes it into pyproject.toml + lockfile)
uv add flask

# Run the app
uv run app.py
```

Open <http://127.0.0.1:5000> in your browser. You should see the **My Items** page — add a few entries and watch them persist in `items.db`.

### 4.4 Now use the AI assistant on this code

Some things to try:

- **In Continue:** highlight the `add()` route in `app.py` and ask *"Add input validation that rejects empty names and names longer than 100 characters."*
- **In OpenCode:** run `opencode` from the `demo/` folder and prompt *"Add a delete-item button to the index page and the corresponding Flask route."*
- Ask the model to write tests for `app.py`, or to swap SQLite for an in-memory dict for easier testing.

Compare results between the 4B, 9B, and 30B-class models — you'll feel the quality/speed tradeoff first-hand. That tradeoff is the whole point of the demo: **good engineering with AI doesn't require giving away your code to a cloud provider.**

---

## Troubleshooting

- **`ollama: command not found`** — restart your terminal after install, or add Ollama to your `PATH`.
- **OpenCode can't reach Ollama** — confirm `curl http://localhost:11434/api/tags` returns JSON. If not, start Ollama (`ollama serve` on Linux; on macOS/Windows the desktop app must be running).
- **Model is slow or your fan spins up** — drop to the next smaller tag (e.g. `qwen3.5:9b` → `qwen3.5:4b` → `qwen3.5:2b`).
- **`uv add flask` fails with a Python version error** — run `uv python install 3.14` first.

---

## What's next

- Browse the OpenCode docs: <https://opencode.ai/docs>
- Explore the Ollama model library: <https://ollama.com/library>
- Slides from the talk: see [`../AI-Proof-Engineer.pptx`](../AI-Proof-Engineer.pptx)
