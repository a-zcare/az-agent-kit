# Providers, hosts and models

Catalog date: 2026-12-06. Generated from `catalog/providers/providers.yaml`, `catalog/hosts/hosts.yaml` and `catalog/models/families.yaml`. Capabilities in the catalog are **claimed** (from vendor documentation). `azkit models probe <provider>` records **verified** facts for the models you actually have; the router uses verified facts first. Model names are examples, never fixed requirements.

## Providers

| ID | Name | Kind | API | Key variable | Probe | Works with hosts |
|---|---|---|---|---|---|---|
| `openai` | OpenAI API | api | openai | `OPENAI_API_KEY` | openai-models | codex, chatgpt, openai-compatible |
| `anthropic` | Anthropic API (Claude) | api | anthropic | `ANTHROPIC_API_KEY` | anthropic-models | claude-code, claude-web |
| `xai` | xAI API (Grok) | api | openai | `XAI_API_KEY` | openai-models | grok-web, openai-compatible |
| `gemini` | Google Gemini API | api | gemini | `GEMINI_API_KEY` | gemini-models | gemini-cli, gemini-web |
| `openrouter` | OpenRouter | api | openai | `OPENROUTER_API_KEY` | openrouter-models | openai-compatible |
| `deepseek` | DeepSeek API | api | openai | `DEEPSEEK_API_KEY` | openai-models | openai-compatible |
| `mistral` | Mistral API | api | openai | `MISTRAL_API_KEY` | openai-models | openai-compatible |
| `groq` | Groq | api | openai | `GROQ_API_KEY` | openai-models | openai-compatible |
| `together` | Together AI | api | openai | `TOGETHER_API_KEY` | openai-models | openai-compatible |
| `azure-openai` | Azure OpenAI | api | openai | `AZURE_OPENAI_API_KEY` | openai-models | openai-compatible |
| `ollama` | Ollama (local) | local | ollama | — | ollama | ollama, openai-compatible |
| `az-local-ai` | AZ Local AI (Ollama managed by AZ AI Center) | local | ollama | — | ollama | ollama, az-ai-center |
| `lmstudio` | LM Studio (local server) | local | openai | — | lmstudio | lmstudio, openai-compatible |
| `llamacpp` | llama.cpp server | local | openai | — | llamacpp | llamacpp, openai-compatible |
| `vllm` | vLLM | local | openai | — | vllm | openai-compatible |
| `localai` | LocalAI | local | openai | — | openai-models | openai-compatible |
| `generic` | Any OpenAI-compatible endpoint | api | openai | `OPENAI_COMPATIBLE_API_KEY` | openai-models | openai-compatible |

Keys are read from the named environment variable at call time. They are never stored in the kit, in exports or in memory.

Configure a provider:

```bash
python3 scripts/azkit.py providers configure openrouter --key-env OPENROUTER_API_KEY
python3 scripts/azkit.py providers test ollama
```

## Hosts

| Host | Vendor | How instructions are delivered | What is verified |
|---|---|---|---|
| `codex` | OpenAI | skills-dir | installer writes the folder layout (tests); Codex loading itself is not tested in CI |
| `claude-code` | Anthropic | skills-dir | installer writes the folder layout (tests); Claude Code loading itself is not tested in CI |
| `gemini-cli` | Google | context-file | export format only |
| `aider` |  | context-file | export format only |
| `continue` |  | rules-dir | same rule format as AZ AI Center apply-continue |
| `chatgpt` | OpenAI | manual-paste | Apps have no skill installer. Paste the exported file; long text goes into project files. |
| `claude-web` | Anthropic | manual-paste |  |
| `grok-web` | xAI | manual-paste |  |
| `gemini-web` | Google | manual-paste |  |
| `ollama` |  | modelfile | Modelfile export tested against a local Ollama when available (see benchmarks/) |
| `lmstudio` |  | system-prompt |  |
| `llamacpp` |  | system-prompt |  |
| `openai-compatible` |  | request-json |  |
| `az-ai-center` |  | catalog-source | Register this repository with az-agents skills add-source; AI Center reads the SKILL.md files from a pinned commit. |
| `azella` |  | mcp | Azella exposes its tools through azella-automation mcp; see catalog/mcp. Azella's own assistant prompt is configured in Azella. |
| `generic` |  | context-file |  |

Web chats (ChatGPT, Claude, Grok, Gemini) get a file to paste into project instructions or custom instructions. The kit does not automate web chats.

## Model families (claimed)

| Family | Vendor | Claimed capabilities | Notes |
|---|---|---|---|
| gpt | OpenAI | tool_calling, structured_output, vision, streaming, parallel_tool_calls, reasoning (some-models), embeddings (separate-models), audio (some-models) | cloud; [docs](https://platform.openai.com/docs/models) |
| claude | Anthropic | tool_calling, structured_output (via-tools-or-json-mode), vision, streaming, parallel_tool_calls, reasoning (some-models) | cloud; [docs](https://docs.anthropic.com/en/docs/about-claude/models) |
| grok | xAI | tool_calling, structured_output, vision (some-models), streaming, reasoning (some-models) | cloud; [docs](https://docs.x.ai/docs/models) |
| gemini | Google | tool_calling, structured_output, vision, audio, streaming, reasoning (some-models) | cloud; [docs](https://ai.google.dev/gemini-api/docs/models) |
| gemma | Google (open weights) | tool_calling (depends-on-runtime-template), vision (some-sizes), streaming | local; [docs]() |
| qwen | Alibaba (open weights and API) | tool_calling (most-recent-models), structured_output (runtime-dependent), vision (vl-models), streaming, reasoning (some-models) | local; [docs]() |
| llama | Meta (open weights) | tool_calling (recent-models), vision (some-models), streaming | local; [docs]() |
| mistral | Mistral AI | tool_calling (most-models), structured_output (api), streaming | local; [docs]() |
| deepseek | DeepSeek | tool_calling (chat-models), reasoning (reasoner-models), streaming | local; [docs]() |
| phi | Microsoft (open weights) | tool_calling (some-models), streaming | local; [docs]() |
| embeddings | various | embeddings | local; [docs]() |
