# Project profiles

| Project | Acceptance checks |
|---|---|
| Top Deck (`a-zcare/chrome-tabdeck`) | Compact settings with readable typography, EN default and RU available. Modules configurable in edit mode, collapsible Chrome folders, calendar below bookmarks when selected, profile and tile settings isolated, preserve backups and offline assets. Test installation and migration in an isolated Chrome profile. |
| AZ Platform (`a-zcare/az-platform`) | Preserve modular boundaries and tenant isolation. Verify role restrictions, audit events, migrations, rollback, and EN/LV/RU where applicable. |
| TaxSolutions (`a-zcare/taxsolutions`) | Preserve booking rules, LV/RU/EN, admin authorization and privacy of accounting documents. Test only with mock client data. |
| Personal Hub (`a-zcare/Personal-Hub`) | Verify connector failures, queue retries, restore and compose startup. Keep existing source-of-truth and synchronization rules. |
| AZRIX | Prefer bounded jobs, explicit targets and budgets, readable logs, human review and isolated sandboxes. Verify idempotent retries and keep live publishing under the repository's release process. |
