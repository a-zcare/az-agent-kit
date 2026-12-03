# AZ Agent Kit

AZ Agent Kit provides reusable workflows for project planning, implementation,
testing and release review. Use the catalog directly, install selected
instructions for Codex or Claude Code, or connect it to AZ AI Center.

[Русский](README.ru.md) · [Workflows](WORKFLOWS.md) · [Playbook](PLAYBOOK.md) · [Tool catalog](CATALOG.md)

## Use with AZ AI Center

Register the Git catalog once. AZ AI Center reads the skills from a pinned
commit, so the standalone installer is optional.

```sh
az-agents skills add-source --name az-agent-kit --git https://github.com/a-zcare/az-agent-kit --ref main
az-agents skills sources
az-agents skills enable
az-agents skills preview --provider codex --skill az-delivery
```

Select skills in AI Skills / Agent Kit for each project and provider. Use
`az-agents skills update-source --name az-agent-kit` to validate and pin a
newer commit. Use `az-agents skills rollback --name az-agent-kit` to return
to the previous pin. Older AZ AI Center installations with an AI-TEACHER
checkout can use `az-agents skills migrate` to retain their project selections.

## Install directly

Use Git and Python 3.9 or later. In PowerShell, use `py -3` in place of
`python3`.

```sh
git clone https://github.com/a-zcare/az-agent-kit.git
cd az-agent-kit
python3 scripts/install.py --target all /path/to/project
python3 scripts/install.py --target all --check /path/to/project
```

Set `--target codex` or `--target claude` to install for one agent. Use
`--user` in place of the project path for a user-wide installation. The
installer preserves local edits and `--check` reports differences without
writing. After reviewing an upstream update, use `--update` with the same
target and destination. To restore an earlier catalog, compare the affected
files against the earlier revision in a separate checkout.

## Test and contribute

```sh
python3 -m pip install pyyaml==6.0.3
python3 -m unittest discover tests
python3 scripts/validate_skills.py skills
```

Keep personal instructions and queue data in the target project or outside
Git. See [Contributing](CONTRIBUTING.md) and [third-party licenses](THIRD_PARTY.md)
before loading a catalog dependency. See the [upstream AI Design Skills
README](UPSTREAM-README.md) and [MIT license](LICENSE) for attribution.
