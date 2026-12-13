---
name: az-selfhost
description: Use for running your own services on a server or home machine with Docker Compose, including setup, updates, backups, restore tests, TLS and monitoring.
---

Write down what runs where before changing anything: host, OS, services, ports, volumes, domains, who has access, and where the backups go.

Setup:
- One Compose project per product. Pin image versions, set restart policies and health checks, limit memory, keep data in named volumes or clearly named folders.
- Secrets in an `.env` file with restrictive permissions or a secret store, never committed. Commit an `.env.example` with placeholders.
- Expose only the reverse proxy (TLS with automatic certificates). Databases and admin tools listen on internal networks or localhost; reach them through SSH tunnels.
- Firewall closed by default, SSH keys only, automatic security updates for the OS.

Backups: database dumps and volume copies on a schedule, encrypted, with at least one copy off the machine. A backup counts only after a restore test into a separate environment; record the date and result of the last test.

Updates: read the release notes, take a backup, update one service at a time, check health and the main user flow, and keep the previous image tag for rollback. Database migrations need their own backup and a rollback note.

Monitoring: uptime checks from outside, disk space, certificate expiry, container restarts and backup age, with alerts to the owner.

Ask before anything destructive or visible to users: deleting volumes, pruning images, changing DNS, opening ports, migrating production data or restarting a live service.
