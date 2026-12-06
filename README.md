# AZ Agent Kit

Modular, provider-agnostic AI skills, agent profiles, workflows, memory, context management and evaluation for Codex, Claude, GPT, Grok, Gemini and local AI models.

[Русский](README.ru.md) · [Workflows](WORKFLOWS.md) · [Playbook](PLAYBOOK.md) · [Tool catalog](CATALOG.md) · [Architecture](docs/ARCHITECTURE.md) · [Install](docs/INSTALL.md) · [Providers](docs/PROVIDERS.md) · [Profiles](docs/PROFILES.md) · [Changelog](CHANGELOG.md)

One catalog of skills in the open [Agent Skills](https://agentskills.io) format (`SKILL.md`) plus a small engine, `azkit`, that picks the right skills for a task, fits them into the model's context window and delivers them to whichever AI you use. Nothing is tied to one vendor: the same skill works in Codex, Claude Code, Gemini CLI, ChatGPT, Grok, Claude.ai, Ollama, LM Studio, llama.cpp, vLLM and any OpenAI-compatible endpoint.

## What is inside

| Part | What it does | Where |
|---|---|---|
| Skills | 44 workflow skills in 10 categories, each a `SKILL.md` and a `manifest.yaml` | [`skills/`](skills) (mirrored in [`.agents/skills/`](.agents/skills)) |
| Router | Picks one primary skill per request and adds a follow-up only when needed; explains every choice | `azkit route` |
| Context manager | Assembles rules, task, skills, preferences and memory under a token budget at four levels | `azkit context` |
| Host adapters | Writes the right files for each host (skills folder, `GEMINI.md`, Modelfile, paste file, request JSON) | `azkit export` |
| Installer | Installs by profile or name with a lock file, dry run, update, rollback and uninstall | `azkit skills install` |
| Profiles | 21 profession profiles (combine several), project profiles, private personal settings | [`profiles/`](profiles), `~/.config/az-agent-kit` |
| Roles | 37 specialised agent roles; a role never grants extra permissions | [`agents/`](agents) |
| Memory | Local SQLite notes with scopes, lessons, export/import and a short brief for new sessions | `azkit memory` |
| Handoff | One portable format to pass a task between agents and providers | `azkit handoff` |
| Providers and models | 17 providers; claimed capabilities plus probes that record verified facts | `azkit providers`, `azkit models` |
| Evaluation | Compare a model with and without a skill under a call budget; mock runs never give a verdict | `azkit skills evaluate` |
| Security | Static scanner, status gating, pinned upstream sources, MCP registry without autostart | `azkit skills scan`, `azkit upstream` |

```mermaid
flowchart LR
  R[Request] --> RT[Router]
  P[Profiles] --> RT
  M[Model capabilities] --> RT
  RT --> D[Dependencies and conflicts]
  D --> C[Context manager]
  MEM[Memory brief] --> C
  PREF[Personal and project settings] --> C
  C --> A[Host adapter]
  A --> H1[Codex / Claude Code skills folder]
  A --> H2[Gemini CLI / Aider context file]
  A --> H3[ChatGPT / Grok / Claude.ai paste file]
  A --> H4[Ollama Modelfile / OpenAI-compatible JSON]
```

## Categories

`development` · `platforms` · `memory` · `design` · `business` · `agents` · `security` · `writing` · `ai-data` · `operations`. See the full list with `python3 scripts/azkit.py skills list` or [WORKFLOWS.md](WORKFLOWS.md).

## Quick start

Requirements: Git, Python 3.9 or later, PyYAML. No network access is needed after the clone.

```bash
git clone https://github.com/a-zcare/az-agent-kit.git
cd az-agent-kit
python3 -m pip install --user pyyaml==6.0.3
python3 scripts/azkit.py doctor
```

Install the skills for one or more professions into a project (Codex or Claude Code). Always start with a dry run:

```bash
scripts/install.sh --profile developer,designer --host codex --project /path/to/project --dry-run
scripts/install.sh --profile developer,designer --host codex --project /path/to/project
scripts/install.sh status --host codex --project /path/to/project
scripts/install.sh rollback --host codex --project /path/to/project
```

On Windows use `.\scripts\install.ps1` with the same arguments. Details: [docs/INSTALL.md](docs/INSTALL.md).

## Use it with any AI

```bash
# Which skills fit this request, and why?
python3 scripts/azkit.py route "review this pull request for regressions" --explain

# Instructions for a 16k-token local model
python3 scripts/azkit.py context --skills az-review --level compact --task "Review the diff" --report

# Files for a host
python3 scripts/azkit.py export --host chatgpt --profile developer --dest ./out        # paste into ChatGPT project instructions
python3 scripts/azkit.py export --host ollama --model qwen3:8b --skills az-delivery --dest ./out
python3 scripts/azkit.py export --host gemini-cli --profile designer --dest /path/to/project
```

| Host | Delivery |
|---|---|
| Codex, Claude Code | Skills folder (`.agents/skills`, `.claude/skills`) plus `AZ-CONTEXT.md` |
| Gemini CLI, Aider, generic agents | Context file (`GEMINI.md`, `CONVENTIONS.md`, `AZ-INSTRUCTIONS.md`) |
| Continue | Rules folder |
| ChatGPT, Claude.ai, Grok, Gemini web | File to paste into project or custom instructions |
| Ollama | `Modelfile` with a `SYSTEM` block |
| LM Studio, llama.cpp, vLLM, OpenAI-compatible APIs | System prompt file or request JSON |
| AZ AI Center | Git catalog source (see below) |

Full matrix with providers and model families: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Profiles and personal settings

Pick one or several professions: `minimal`, `developer`, `fullstack`, `frontend`, `backend`, `mobile`, `devops`, `cloud`, `architect`, `designer`, `business`, `marketing`, `product-manager`, `security`, `research`, `ai-engineer`, `data-analyst`, `technical-writer`, `personal-assistant`, `custom`, `full`. `full` means every reviewed skill in the catalog; it never installs external tools or services.

Your own preferences (language, style, autonomy, git rules, budget, allowed permissions, providers) live in `~/.config/az-agent-kit`, never in this repository:

```bash
python3 scripts/azkit.py profiles init
python3 scripts/azkit.py context --skills az-delivery --personal --task "..."
```

See [docs/PROFILES.md](docs/PROFILES.md).

## Memory and handoff

```bash
python3 scripts/azkit.py memory add --project my-app decision "Use SQLite for the cache"
python3 scripts/azkit.py memory add --project my-app lesson "Network tests were flaky" --do-instead "Mock the HTTP client"
python3 scripts/azkit.py memory brief --project my-app --budget 400
python3 scripts/azkit.py handoff create --project my-app --task "Login" --goal "Users sign in" --state "Form done" --next-action "API test"
```

The database is the same `~/.local/share/ai-teacher/memory.sqlite3` used by `scripts/memory.py`; it is upgraded in place with a backup. Private notes are not sent to cloud models unless your policy allows it. See [MEMORY.md](MEMORY.md).

## Use with AZ AI Center

AZ AI Center reads the catalog from a pinned Git commit:

```bash
az-agents skills add-source --name az-agent-kit --git https://github.com/a-zcare/az-agent-kit --ref main
az-agents skills enable
az-agents skills preview --provider codex --skill az-delivery
```

Use `az-agents skills update-source` and `az-agents skills rollback` to move or restore the pin, or the Agent Kit page of the AZ AI Center web launcher. To use the engine (routing, context budgets, profiles, memory, evaluation) from AZ AI Center, name a reviewed local checkout once: `az-agents kit configure ~/work/az-agent-kit`, then `az-agents kit route "…"`. Code in fetched Git sources is never executed. The web launcher does not show the engine features yet.

## Evaluation

```bash
python3 scripts/azkit.py skills evaluate az-review --provider mock --repeats 3
python3 scripts/azkit.py skills evaluate az-review --provider ollama --model <installed-model> --repeats 3 --max-calls 18 --save
```

Paid providers need `--allow-paid` and `--max-calls`. A verdict needs at least three repeats and three cases; mock runs only test the pipeline. Saved results are in [`evaluations/results`](evaluations/results) and explained in [docs/evaluation.md](docs/evaluation.md).

## Limitations

- Host loading itself (that Codex or Claude Code picks up an installed skill) is not tested in CI; the tests check the files and folders the hosts read.
- Model capabilities in the catalog are claimed by vendors until you run `azkit models probe`.
- Evaluation suites are small. Results describe one model on a few cases, not a general ranking.
- The scanner is pattern-based. A clean scan is not a security review.
- The kit has no graphical interface of its own; engine features are command-line only.

## Test and contribute

```bash
python3 -m unittest discover tests
python3 scripts/azkit.py skills validate
python3 scripts/validate_skills.py skills
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [THIRD_PARTY.md](THIRD_PARTY.md). Upstream decisions: [docs/UPSTREAM.md](docs/UPSTREAM.md). Roadmap: [docs/ROADMAP.md](docs/ROADMAP.md).

## License

[MIT](LICENSE). Third-party sources keep their own licenses; see [THIRD_PARTY.md](THIRD_PARTY.md) and the [upstream AI Design Skills README](UPSTREAM-README.md).
