# Upstream review

Every external source was reviewed for license, activity, overlap and risk. The pinned revision, checksum and decision live in [`catalog/upstream/upstream.yaml`](../catalog/upstream/upstream.yaml). Nothing here is installed automatically; `azkit upstream fetch` reads only the listed paths at a pinned commit and scans them.

Decisions: **Adopt** (used as is), **Adapt** (ideas rewritten in the kit), **External** (optional tool, installed by the user), **Reference** (read for design only), **Covered** (an existing kit or ecosystem feature already does this), **Reject**, **Deferred**.

| Source | Decision | License | Revision | Why | Used in |
|---|---|---|---|---|---|
| [ecc](https://github.com/affaan-m/ECC) | Adapt | MIT | `4adeee6732` | Large catalog of agent rules, hooks and skills. Only measurable ideas are used: verification loops before completion, context and token economy, reuse of existing code. Rewritten into az-delivery, az-flow and az-review; nothing is copied or installed. | az-delivery, az-flow, az-review, azkit.context |
| [ponytail](https://github.com/DietrichGebert/ponytail) | Adapt | MIT | `ebd8654c2c` | Minimal-complexity rules (smallest complete change, reuse before writing, no speculative abstraction). Adapted into az-delivery and az-review in our own words. | az-delivery, az-review |
| [superpowers](https://github.com/obra/superpowers) | Adapt | MIT | `22f0b463e7` | Verification before completion, systematic debugging and test-first habits. Already a pinned submodule; ideas folded into az-delivery and az-testing. | az-delivery, az-testing |
| [spec-kit](https://github.com/github/spec-kit) | Covered | MIT | `be0c8d6506` | Spec-driven development toolkit. Already a pinned submodule referenced by az-delivery. | az-delivery |
| [claude-mem](https://github.com/thedotmack/claude-mem) | External | Apache-2.0 | `b1887292f0` | Claude Code memory plugin with its own worker and database. Kept as an optional external tool; az-memory stays provider-neutral and exports Markdown/JSON that any tool can read. No code coupling. | az-memory (optional external) |
| [napkin](https://github.com/blader/napkin) | Adapt | MIT | `27fa60a895` | Curated per-repo runbook of recurring mistakes with a 'Do instead' line. Adopted as the lesson format of azkit memory (runbook command). | azkit.memory runbook |
| [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) | Reference | MIT | `dd50aa8008` | Collection of DESIGN.md examples. Used as a format reference only; brand names, logos and proprietary design systems are not copied. | templates/design/DESIGN.md |
| [taste-skill](https://github.com/Leonxlnx/taste-skill) | External | MIT | `952435f63a` | Front-end taste rules. Optional import for specialised UI work; enters the local catalog as unreviewed. | optional import |
| [impeccable](https://github.com/pbakaus/impeccable) | Covered | Apache-2.0 | `2c8eadfe11` | Design vocabulary and visual audit commands. Already a pinned submodule and the default visual review reference in az-ui. A comparative benchmark against other review methods has not been run yet. | az-ui |
| [emil-skills](https://github.com/emilkowalski/skills) | External | MIT | `f2a50de0df` | Animation and interaction craft skills. Optional import for motion work. | optional import |
| [founder-skill](https://github.com/Jakeschincariol/founder-skill) | Adapt | MIT | `fd9385b0cf` | Founder workflows (offer, pricing, CFO, launch). Structure adapted into business templates and az-pricing/az-product guidance. | templates/business, az-pricing, az-product |
| [agency-agents](https://github.com/msitarzewski/agency-agents) | Adapt | MIT | `dca2ec4dfa` | Large set of role prompts. Selected roles were rewritten in the AZ role format (agents/); no bulk import. | agents/ |
| [shannon](https://github.com/KeygraphHQ/shannon) | External | AGPL-3.0 | `ccd96a286f` | Autonomous penetration testing of your own web apps. AGPL-3.0, so it stays an external tool, outside every profile, used only through az-security with a written scope, an isolated target and a log. | az-security (optional external) |
| [ste80-humanizer](https://github.com/Dodaios/ste80-humanizer) | Adapt | MIT | `dc94757522` | Natural-writing method: remove machine-writing habits, then apply STE sentence structure at about 80%. Method adapted into az-writing (natural mode). | az-writing |
| [asd-ste100](https://github.com/danyuchn/asd-ste100-skill) | Adapt | MIT | `c5026c9e26` | Controlled technical English for procedures, errors and agent instructions. Adapted into az-writing (strict STE mode). | az-writing |
| [promptfoo](https://github.com/promptfoo/promptfoo) | External | MIT | `058dd5b732` | Prompt and model evaluation runner. Optional external tool for larger eval suites; azkit evaluate covers small reproducible suites without extra dependencies. | az-eval (optional external) |
| [dspy](https://github.com/stanfordnlp/dspy) | Reference | MIT | `a2adec574e` | Programmatic prompt optimisation. Reference for az-ai; not a dependency. | az-ai |
| [mem0](https://github.com/mem0ai/mem0) | Covered | Apache-2.0 | `cae3d8cda8` | Memory layer for AI apps. Long-term personal memory belongs to Azella; development memory is azkit memory. Not added. | Azella memory, azkit.memory |
| [letta](https://github.com/letta-ai/letta) | Reference | Apache-2.0 | `8816d3a851` | Stateful agents with self-editing memory. Architecture reference only. | docs |
| [litellm](https://github.com/BerriAI/litellm) | Covered | MIT (core) + separately licensed enterprise directory | `061cdc75fa` | Provider gateway. Covered by the Azella AI Gateway and by direct OpenAI-compatible endpoints; the repository also contains separately licensed enterprise code. Not added. | Azella AI Gateway |
| [agentskills](https://github.com/agentskills/agentskills) | Adopt | Apache-2.0 | `83021e2be4` | Agent Skills specification. SKILL.md files follow it; extra metadata lives in manifest.yaml. | skills/*/SKILL.md, scripts/validate_skills.py |
| [langgraph](https://github.com/langchain-ai/langgraph) | Reference | MIT | `c3c96aea56` | Graph-based agent orchestration. Reference only; orchestration belongs to AZ AI Center and Azella. | docs |
| [autogen](https://github.com/microsoft/autogen) | Reject | CC-BY-4.0 | `8390985108` | Multi-agent framework, archived upstream (maintenance mode). GitHub reports CC-BY-4.0 for the repository (documentation); code is MIT in LICENSE-CODE. Not adopted. | none |
| [crewai](https://github.com/crewAIInc/crewAI) | Reference | MIT | `4a8b2e56c9` | Role-based multi-agent framework. Reference for role definitions only. | agents/ |
| [openhands](https://github.com/OpenHands/OpenHands) | External | MIT | `fff263e1c6` | Autonomous coding agent platform. Can be a host for exported instructions; not bundled. | generic host |
| [aider](https://github.com/Aider-AI/aider) | External | Apache-2.0 | `5dc9490bb3` | Terminal pair programmer. Supported as a host (CONVENTIONS.md export; AZ AI Center has an aider adapter). | adapters: aider |
| [guardrails](https://github.com/guardrails-ai/guardrails) | Reference | Apache-2.0 | `06d0ff2c5f` | Output validation framework. Reference; the kit uses its scanner and structured-output checks in evaluations. | azkit.scanner, azkit.evaluate |

## Belongs elsewhere in the AZ ecosystem

| Project | Decision | Where |
|---|---|---|
| Hermes Agent | Not in the kit | Azella (agent runtime and automation) |
| FreeLLMAPI | Not in the kit | Azella (AI Gateway) |
| Colibri | Not in the kit | AZ Local AI |
| TwIL-8B | Not in the kit | AZ Local AI (local model candidate) |
| SpaceKit | Not added | No fit for the kit's scope |
| Sellbird | Possible external integration | Business profile, only after a separate review; no automatic outreach |
| OpenOutreach | Possible external integration | Marketing profile, only after a separate review; no mass messaging or personal-data collection |

## Licenses

AGPL, GPL and SSPL code is never copied into the kit. Shannon (AGPL-3.0) stays an external tool: it is not part of any installer and is used only against systems the user owns, with a written test scope.

