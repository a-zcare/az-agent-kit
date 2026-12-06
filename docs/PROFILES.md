# Profiles and personal settings

## Profession profiles

Profiles are lists of skills, roles and suggestions in [`profiles/professions`](../profiles/professions). Combine several with commas or repeated flags:

```bash
python3 scripts/azkit.py profiles list
python3 scripts/azkit.py profiles resolve developer,designer
python3 scripts/azkit.py skills install --profile backend --profile security --host codex --project . --dry-run
```

| Profile | For |
|---|---|
| `minimal` | Router, delivery, review, memory only |
| `developer`, `fullstack`, `frontend`, `backend`, `mobile` | Software development |
| `devops`, `cloud`, `architect` | Operations, infrastructure, architecture |
| `designer` | UI, design systems, accessibility |
| `business`, `marketing`, `product-manager` | Product, market, pricing, growth |
| `security` | Threat models, scanning, scoped testing |
| `research`, `data-analyst`, `ai-engineer` | Research, data, AI features and evaluation |
| `technical-writer` | Documentation and controlled writing |
| `personal-assistant` | Planning, writing, memory |
| `custom` | Empty starting point |
| `full` | Every `verified` skill in the catalog; no external tools or services |

Suggested tools and MCP servers in a profile are only suggestions. Nothing is installed or started.

Create your own profile (stored in `~/.config/az-agent-kit/profiles`):

```bash
python3 scripts/azkit.py profiles create my-stack --skills az-python az-api az-testing --description "API work"
python3 scripts/azkit.py profiles export my-stack > my-stack.yaml
python3 scripts/azkit.py profiles import my-stack.yaml
```

## Personal settings

```bash
python3 scripts/azkit.py profiles init
```

creates, with permissions 0600:

| File | Contents |
|---|---|
| `user.yaml` | Optional name, your profession profiles, preferred stack, frequent projects |
| `preferences.yaml` | Languages (conversation, code, documentation), answer style, autonomy, git, testing, documentation and completion rules, budget |
| `permissions.yaml` | Permissions agents may use (`read-repo`, `write-repo`, `shell`, `network`, `browser`, `external-accounts`, `active-testing`) and which provider kinds may see private memory |
| `providers.yaml` | Base URLs, key variable **names** and default models |

Add `--personal` to `azkit context` or `azkit export` to include your preferences. `profiles/templates/owner-preset.yaml` is a neutral example of a strict owner preset.

## Project profiles

A project profile records the stack, architecture rules, test, security, git, documentation and deployment rules and a token budget. Public examples are in [`profiles/projects`](../profiles/projects); put private ones in `~/.config/az-agent-kit/projects/<id>.yaml` (template: `profiles/templates/project.yaml`).

```bash
python3 scripts/azkit.py profiles projects
python3 scripts/azkit.py context --project-profile az-agent-kit --skills az-delivery --task "…"
```

A project profile is never sent with another project's context.

## Roles

37 roles in [`agents/`](../agents) (engineering, product, design, business, research, operations, security). A role combines skills with a focus, inputs, outputs and limits. Its tools must be a subset of its skills' permissions, so a role never grants more access.

```bash
python3 scripts/azkit.py roles list
python3 scripts/azkit.py context --role security-engineer --task "Review the auth change"
```
