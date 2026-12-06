## What and why

<!-- short description, link to issue -->

## Checks

- [ ] Branch `az/<task>` → PR to `main`; no direct commits to `main`, no force push
- [ ] `python3 -m unittest discover tests` and `python3 scripts/azkit.py skills validate` pass
- [ ] New or changed skills: `skills/` and `.agents/skills/` identical, `manifest.yaml` updated, listed in WORKFLOWS.md, scanned (`azkit skills scan`)
- [ ] New upstream source: pinned SHA, license and decision in `catalog/upstream/upstream.yaml`; no AGPL/GPL code copied
- [ ] `scripts/local-ci.sh` passed (secrets diff + history, audit, tests) — result pasted below
- [ ] No secrets, tokens, personal data, private project details or real customer data in the diff
- [ ] Evaluation claims are backed by saved results (`evaluations/results`), not single runs or mock runs
- [ ] README / docs / CHANGELOG updated
- [ ] Rollback described

## local-ci result

```
<summary lines>
```

## Rollback

<!-- e.g. revert merge commit; data migrations? -->
