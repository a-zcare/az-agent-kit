---
name: az-github
description: Use for GitHub repository hygiene, including descriptions, topics, READMEs, labels, branch rules, Dependabot, releases and cleaning up an organization's repositories.
---

Start with a read-only inventory (`gh repo list`, `gh api`): visibility, description, topics, default branch, rules, open pull requests, Dependabot and code scanning alerts, last push and archive state. Write the findings as a table before changing anything.

Fix in small, reviewable steps:
- Description and topics: one sentence on what it does, five to eight topics, a homepage link when one exists.
- README: what it is, a screenshot or example, how to run it, how to test it, license. Keep claims you can verify.
- Rules: protect the default branch, require pull requests and the checks that actually run. Never require a check that no workflow produces.
- Dependencies: group Dependabot updates, read each major update and its changelog, merge only with green checks.
- Releases: tags from the default branch, notes from merged pull requests, built artifacts with checksums.
- Workflows: least-privilege `permissions`, pinned actions, no secrets in logs, no `pull_request_target` with checkout of fork code.

Deleting, archiving, transferring a repository, changing its visibility or access, force pushing and rewriting history are owner decisions. List them as proposals with the reason and wait for explicit approval. Record every change and its link.
