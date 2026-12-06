"""azkit command line. Run `python3 -m azkit --help` or `scripts/azkit --help`.

AZ AI Center exposes the same commands as `az-agents kit ...` when the user configures a reviewed
local checkout of this kit (`az-agents kit configure PATH`).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sqlite3
import sys
from pathlib import Path

from azkit import adapters, builder, conflicts, context, dependencies, evaluate, handoff, installer
from azkit import mcp, profiles, providers, roles, router, scanner, schema, updates
from azkit.memory import KINDS, SCOPES, Memory, dump
from azkit.registry import Registry
from azkit.util import ROOT, KitError, config_dir, data_dir, dump_yaml, load_yaml, write_text


def out(data, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
    elif isinstance(data, str):
        print(data, end="" if data.endswith("\n") else "\n")
    else:
        print(dump_yaml(data), end="")


class RevisionAction(argparse.Action):
    """`--version`: the kit has no version number; print its Git revision."""

    def __init__(self, option_strings, dest, **kwargs):
        super().__init__(option_strings, dest, nargs=0, default=argparse.SUPPRESS, **kwargs)

    def __call__(self, parser, namespace, values, option_string=None):
        print(f"azkit {installer.kit_revision()[:12]}")
        parser.exit()


def external_line(ext: dict) -> str:
    """One line about an external requirement; apps are looked up on PATH."""
    label = f"{ext.get('kind')} {ext.get('name')} for {ext['for']}"
    if ext.get("kind") == "app" and ext.get("name"):
        found = shutil.which(str(ext["name"]))
        return f"found: {label} ({found})" if found else f"not installed: {label}"
    return f"check manually: {label}"


def personal_skill_state() -> dict:
    path = config_dir() / "skills.yaml"
    data = load_yaml(path) if path.is_file() else {}
    return {"enabled": list((data or {}).get("enabled") or []), "disabled": list((data or {}).get("disabled") or [])}


def save_skill_state(state: dict) -> None:
    write_text(config_dir() / "skills.yaml", "# Personal skill switches (enable = always add, disable = never route)\n" + dump_yaml(state))


# ---- skills -------------------------------------------------------------------

def cmd_skills(args, reg: Registry) -> int:
    action = args.skills_action
    if action == "list":
        rows = [s.summary() for s in reg.all() if (not args.category or s.category == args.category)
                and (not args.status or s.status == args.status)]
        if args.json:
            out(rows, True)
        else:
            for cat, items in sorted(_group(rows).items()):
                print(f"{cat}:")
                for r in items:
                    print(f"  {r['id']:<22} {r['version']:<8} {r['status']:<11} {r['description'][:80]}")
            print(f"{len(rows)} skills")
        return 0
    if action == "search":
        hits = reg.search(" ".join(args.query), args.category)[: args.limit]
        out([{"id": s.id, "score": score, "category": s.category, "description": s.description} for score, s in hits], args.json)
        return 0
    if action == "info":
        skill = reg.get(args.id)
        info = {**skill.summary(), "manifest": skill.manifest, "path": str(skill.path),
                "required": skill.required(), "optional": skill.optional(), "external": skill.external(),
                "dependents": dependencies.dependents(reg, skill.id)}
        if args.preview:
            info["instructions"] = skill.body
        out(info, args.json)
        return 0
    if action == "validate":
        return cmd_validate(args, reg)
    if action == "scan":
        target = Path(args.target)
        perms = None
        if not target.exists():
            skill = reg.get(args.target)
            target, perms = skill.path, skill.permissions
        result = scanner.scan(target, perms)
        out(result.as_dict(), args.json)
        return 1 if result.worst in ("critical", "high") else 0
    if action == "deps":
        out(dependencies.resolve(reg, args.ids, include_optional=args.optional).as_dict(), args.json)
        return 0
    if action == "conflicts":
        granted = profiles.granted_permissions() if args.check_permissions else None
        found = [c.as_dict() for c in conflicts.check(reg, args.ids, granted=granted, host=args.host)]
        out({"conflicts": found, "precedence": conflicts.PRECEDENCE}, args.json)
        return 1 if found else 0
    if action in ("install", "update"):
        wanted = list(args.ids or [])
        if args.profile:
            wanted += profiles.resolve(args.profile, reg)["skills"]
        if action == "update" and not wanted:
            status = installer.status(args.host, project=args.project, user=args.user)
            wanted = [s["id"] for s in status["skills"]]
        if not wanted:
            raise KitError("name skills or use --profile")
        plan = installer.plan(reg, wanted, args.host, project=args.project, user=args.user, allow_unreviewed=args.allow_unreviewed)
        result = installer.apply(reg, plan, force=args.force, dry_run=args.dry_run)
        if args.json:
            out(result, True)
        else:
            for a in result["actions"]:
                print(f"{a['action']:<9} {a['id']} {a['version']}")
            if result.get("dry_run"):
                print("dry run: nothing was written")
            else:
                print(f"{len(result.get('changed', []))} file(s) written to {result['skills_dir']}; lock {result['lock']}")
            for ext in result["external"]:
                print(external_line(ext))
            for c in result["conflicts"]:
                print(f"conflict: {c['kind']} {', '.join(c['skills'])}: {c['detail']} -> {c['resolution']}")
        return 0
    if action == "uninstall":
        out(installer.uninstall(args.host, args.ids or None, project=args.project, user=args.user), args.json)
        return 0
    if action == "rollback":
        out(installer.rollback(args.host, project=args.project, user=args.user), args.json)
        return 0
    if action == "status":
        out(installer.status(args.host, project=args.project, user=args.user), args.json)
        return 0
    if action in ("enable", "disable"):
        reg.get(args.id)
        state = personal_skill_state()
        other = "disabled" if action == "enable" else "enabled"
        state[other] = [s for s in state[other] if s != args.id]
        if args.id not in state[action + "d"]:
            state[action + "d"].append(args.id)
        save_skill_state(state)
        print(f"{args.id} {action}d for routing (personal setting)")
        return 0
    if action == "evaluate":
        suite = evaluate.load_suite(args.suite)
        result = evaluate.run_suite(reg, suite, provider=args.provider, model=args.model or "", conditions=args.conditions,
                                    repeats=args.repeats, max_calls=args.max_calls, level=args.level, allow_paid=args.allow_paid)
        if args.save:
            result["saved_to"] = str(evaluate.save(result))
        if not args.full:
            result.pop("runs", None)
        out(result, args.json)
        return 0
    if action == "new":
        folder = builder.new(args.id, category=args.category, description=args.description, kind=args.kind,
                             dest=args.dest, when=args.when or "", steps=args.steps or "")
        print(f"created {folder} (status: unreviewed)")
        return 0
    if action == "from-workflow":
        folder = builder.from_workflow(args.id, args.file, category=args.category, description=args.description)
        print(f"created {folder} (status: unreviewed)")
        return 0
    if action == "import":
        out(builder.import_skill(args.path, license_id=args.license, url=args.url, revision=args.revision,
                                 overwrite=args.overwrite), args.json)
        return 0
    if action == "check":
        report = builder.check(args.path)
        out(report, args.json)
        return 1 if report["problems"] or report["scan"]["worst"] in ("critical", "high") else 0
    if action == "review":
        out(builder.review(args.id, approve=args.approve, reviewer=args.reviewer, note=args.note or ""), args.json)
        return 0
    if action == "bump":
        print(builder.bump(args.path, args.part))
        return 0
    if action == "publish":
        print(builder.publish(args.path, overwrite=args.overwrite))
        return 0
    raise KitError(f"unknown action {action}")


def _group(rows):
    result = {}
    for r in rows:
        result.setdefault(r["category"], []).append(r)
    return result


def cmd_validate(args, reg: Registry) -> int:
    problems = {f"skill:{k}": v for k, v in reg.validate().items()}
    for cycle in dependencies.find_cycles(reg):
        problems.setdefault("dependencies", []).append("cycle: " + " -> ".join(cycle))
    problems.update({f"role:{k}": v for k, v in roles.validate(reg).items()})
    problems.update({f"profile:{k}": v for k, v in profiles.validate_profiles(reg).items()})
    for p in updates.validate():
        problems.setdefault("upstream", []).append(p)
    for p in mcp.validate():
        problems.setdefault("mcp", []).append(p)
    for sid in [s.id for s in reg.all() if s.origin == "kit"]:
        result = scanner.scan(reg.get(sid).path, reg.get(sid).permissions)
        serious = [f for f in result.findings if f.severity in ("critical", "high")]
        if serious:
            problems.setdefault(f"scan:{sid}", []).extend(f"{f.rule} {f.file}:{f.line}" for f in serious)
    if args.json:
        out(problems, True)
    else:
        for key, items in problems.items():
            for item in items:
                print(f"{key}: {item}")
        print(f"checked {len(reg.all())} skills, {len(roles.load())} roles, {len(profiles.professions())} profiles, "
              f"{len(profiles.projects())} project profiles: {sum(len(v) for v in problems.values())} problem(s)")
    return 1 if problems else 0


# ---- routing and context ------------------------------------------------------

def _model_caps(args) -> tuple[set[str] | None, int | None, str]:
    if not getattr(args, "provider", None) or not getattr(args, "model", None):
        return None, None, "external"
    caps = providers.capabilities(args.provider, args.model)
    window = caps["effective"].get("context_window")
    kind = providers.provider(args.provider).get("kind", "api")
    return providers.host_capabilities(caps, getattr(args, "host", None)), window, ("local" if kind == "local" else "external")


def cmd_route(args, reg: Registry) -> int:
    state = personal_skill_state()
    prefs: list[str] = []
    if args.profile:
        prefs = profiles.resolve(args.profile, reg)["skills"]
    excluded = list(args.exclude or []) + state["disabled"]
    if args.project_profile:
        proj = profiles.projects().get(args.project_profile) or {}
        excluded += proj.get("excluded_skills") or []
        prefs += proj.get("required_skills") or []
    caps, _, _ = _model_caps(args)
    result = router.route(reg, " ".join(args.request), project=args.project, required=args.require, excluded=excluded,
                          preferred=prefs, capabilities=caps, max_risk=args.max_risk, max_skills=args.max_skills)
    if args.json:
        out(result.as_dict(), True)
    else:
        if result.primary:
            print(f"primary: {result.primary.skill.id}  ({'; '.join(result.primary.reasons) or 'best match'})")
        else:
            print("no skill matched")
        for c in result.additional:
            print(f"also:    {c.skill.id}  ({'; '.join(c.reasons)})")
        if args.explain:
            for c in result.candidates[1:6]:
                if c.skill.id not in result.ids():
                    print(f"candidate: {c.skill.id} score {c.score:.1f}")
            for sid, why in result.excluded:
                print(f"excluded: {sid}: {why}")
        if result.stacks:
            print("stack: " + ", ".join(result.stacks))
    return 0


def build_bundle(args, reg: Registry):
    caps, window, kind = _model_caps(args)
    if args.skills and args.skills != ["auto"]:
        ids = args.skills
    else:
        state = personal_skill_state()
        result = router.route(reg, args.task or "", project=args.project, capabilities=caps, excluded=state["disabled"],
                              required=state["enabled"] or None)
        ids = result.ids()
    level = args.level or context.level_for(window)
    budget = args.budget or context.instruction_budget(window, level)
    memory_text = ""
    if args.memory_project:
        allow = profiles.share_private_with(kind)
        memory_text = Memory().brief(args.memory_project, args.task or "", budget_tokens=max(200, budget // 6),
                                     external=kind != "local", share_private=allow)
    project_text = profiles.project_text(args.project_profile) if args.project_profile else ""
    prefs = profiles.preferences_text() if args.personal else ""
    role_text = ""
    if getattr(args, "role", None):
        role = roles.load().get(args.role)
        if not role:
            raise KitError(f"unknown role {args.role!r}")
        role_text = roles.render(role, reg, compact=level in ("compact", "minimal"))
        ids = list(dict.fromkeys(ids + [s for s in role["skills"] if s in reg][:1]))
    bundle = context.build(reg, ids, level=level, budget=budget, task=args.task or "", acceptance=args.acceptance,
                           preferences="\n".join(x for x in (role_text, prefs) if x), project=project_text,
                           memory=memory_text, exact=args.exact, language=args.language)
    return bundle, ids


def cmd_context(args, reg: Registry) -> int:
    bundle, _ = build_bundle(args, reg)
    if args.out:
        write_text(Path(args.out), bundle.text())
        print(f"wrote {args.out}")
    if args.report or not args.out:
        if args.report:
            out(bundle.report(), args.json)
        else:
            print(bundle.text(), end="")
    return 0


def cmd_export(args, reg: Registry) -> int:
    if args.profile:
        args.skills = profiles.resolve(args.profile, reg)["skills"]
    info = adapters.host_info(args.host)
    if not args.level and info.get("default_level"):
        args.level = info["default_level"]
    bundle, ids = build_bundle(args, reg)
    files = adapters.export(args.host, reg, ids, bundle, model=args.model)
    if args.dest:
        written = adapters.write(files, Path(args.dest), force=args.force)
        for path in written:
            print(f"wrote {path}")
        print(f"{bundle.tokens} estimated tokens at level {bundle.level}; dropped: {', '.join(bundle.dropped) or 'none'}")
    else:
        for name, content in files.items():
            print(f"===== {name}\n{content}")
    return 0


# ---- profiles, roles, providers, models -----------------------------------------

def cmd_profiles(args, reg: Registry) -> int:
    action = args.profiles_action
    if action == "list":
        rows = [{"id": k, "name": v.get("name"), "description": v.get("description"),
                 "origin": "personal" if str(config_dir()) in v["_path"] else "kit"} for k, v in profiles.professions().items()]
        if args.json:
            out(rows, True)
        else:
            for r in rows:
                print(f"{r['id']:<22} {r['description']}")
        return 0
    if action in ("show", "resolve"):
        out(profiles.resolve(args.ids, reg), args.json)
        return 0
    if action == "install":
        ns = argparse.Namespace(skills_action="install", ids=[], profile=args.ids, host=args.host, project=args.project,
                                user=args.user, allow_unreviewed=False, force=args.force, dry_run=args.dry_run, json=args.json)
        return cmd_skills(ns, reg)
    if action == "create":
        print(profiles.create(args.id, args.skills, reg, name=args.name or "", description=args.description or "",
                              includes=args.includes))
        return 0
    if action == "export":
        text = profiles.export_profile(args.id)
        if args.out:
            write_text(Path(args.out), text)
            print(f"wrote {args.out}")
        else:
            print(text, end="")
        return 0
    if action == "import":
        print(profiles.import_profile(args.file, reg, overwrite=args.overwrite))
        return 0
    if action == "init":
        written = profiles.init_personal(force=args.force)
        print(f"personal settings in {config_dir()}: " + (", ".join(p.name for p in written) or "already present"))
        return 0
    if action == "projects":
        rows = {k: {kk: vv for kk, vv in v.items() if kk != "_path"} for k, v in profiles.projects().items()}
        out(rows if args.id is None else rows.get(args.id) or {}, args.json)
        return 0
    raise KitError(f"unknown action {action}")


def cmd_roles(args, reg: Registry) -> int:
    all_roles = roles.load()
    if args.roles_action == "list":
        rows = [{"id": k, "group": v["group"], "name": v["name"], "risk": v["risk"]} for k, v in all_roles.items()]
        if args.json:
            out(rows, True)
        else:
            for r in sorted(rows, key=lambda r: (r["group"], r["id"])):
                print(f"{r['group']:<12} {r['id']:<28} {r['name']}")
        return 0
    role = all_roles.get(args.id)
    if not role:
        raise KitError(f"unknown role {args.id!r}")
    if args.roles_action == "show":
        out({k: v for k, v in role.items() if k != "_path"}, args.json)
    else:
        print(roles.render(role, reg, compact=args.compact), end="")
    return 0


def cmd_providers(args, reg: Registry) -> int:
    action = args.providers_action
    if action == "list":
        rows = []
        settings = providers.user_settings()
        for pid, p in providers.catalog().items():
            key_env = (settings.get(pid) or {}).get("key_env") or p.get("key_env")
            rows.append({"id": pid, "name": p["name"], "kind": p["kind"], "api": p["api"],
                         "configured": pid in settings, "key_present": bool(key_env and os.environ.get(key_env)) if key_env else None})
        if args.json:
            out(rows, True)
        else:
            for r in rows:
                key = "-" if r["key_present"] is None else ("key set" if r["key_present"] else "no key")
                print(f"{r['id']:<14} {r['kind']:<6} {key:<8} {r['name']}")
        return 0
    if action == "configure":
        print(providers.configure(args.id, base_url=args.base_url, key_env=args.key_env, default_model=args.default_model))
        return 0
    if action == "test":
        result = providers.probe(args.id, details=not args.quick)
        if args.json:
            out(result, True)
        else:
            print(f"{args.id}: reachable at {result['endpoint']}, {len(result['models'])} model(s)")
            for name, entry in list(result["models"].items())[:20]:
                extra = ", ".join(f"{k}={v}" for k, v in entry.items() if v not in (None, False) and k != "local")
                print(f"  {name}  {extra}")
        return 0
    raise KitError(f"unknown action {action}")


def cmd_models(args, reg: Registry) -> int:
    if args.models_action == "families":
        out(providers.families(), args.json)
    elif args.models_action == "show":
        caps = providers.capabilities(args.provider, args.model)
        caps["suggested_level"] = context.level_for(caps["effective"].get("context_window"))
        caps["note"] = "claimed = vendor documentation; verified = probe on this machine"
        out(caps, args.json)
    elif args.models_action == "probe":
        return cmd_providers(argparse.Namespace(providers_action="test", id=args.provider, quick=False, json=args.json), reg)
    return 0


# ---- memory and handoff --------------------------------------------------------

def cmd_memory(args, reg: Registry) -> int:
    mem = Memory(args.db)
    action = args.memory_action
    if action == "status":
        out(mem.status(), args.json)
    elif action == "add":
        note_id = mem.add(args.project, args.kind, " ".join(args.text), scope=args.scope, tags=args.tag or [],
                          private=True if args.private else (False if args.public else None), expires_days=args.expires_days,
                          agent=args.agent or "", session=args.session or "", category=args.category or "",
                          do_instead=args.do_instead or "")
        print(f"Already saved: #{-note_id}" if note_id < 0 else f"Saved: #{note_id}")
    elif action in ("search", "list"):
        rows = mem.search(args.project, " ".join(args.query or []), scopes=args.scope, kinds=args.kind, include_done=args.all,
                          limit=args.limit, agent=args.agent or "", session=args.session or "")
        if args.json:
            out(rows, True)
        else:
            for r in rows:
                flags = [r["scope"], r["kind"]] + (["done"] if r["done"] else []) + (["private"] if r["private"] else [])
                print(f"#{r['id']} [{', '.join(flags)}] {r['text']}" + (f"  Do instead: {r['do_instead']}" if r.get("do_instead") else ""))
    elif action == "show":
        out(mem.get(args.project, args.id), args.json)
    elif action == "edit":
        mem.edit(args.project, args.id, text=" ".join(args.text) if args.text else None, tags=args.tag,
                 private=True if args.private else (False if args.public else None), expires_days=args.expires_days,
                 do_instead=args.do_instead)
        print(f"Updated: #{args.id}")
    elif action == "done":
        mem.done(args.project, args.id)
        print(f"Completed: #{args.id}")
    elif action == "forget":
        mem.forget(args.project, args.id)
        print(f"Removed: #{args.id}")
    elif action == "prune":
        print(f"Removed {mem.prune()} expired note(s)")
    elif action == "export":
        text = dump(mem.export(args.project, include_private=args.include_private))
        if args.out:
            write_text(Path(args.out), text, mode=0o600)
            print(f"wrote {args.out}")
        else:
            print(text, end="")
    elif action == "import":
        added, skipped = mem.import_(json.loads(Path(args.file).read_text(encoding="utf-8")))
        print(f"imported {added}, skipped {skipped}")
    elif action == "brief":
        print(mem.brief(args.project, " ".join(args.query or []), budget_tokens=args.budget, external=not args.local,
                        share_private=args.include_private))
    elif action == "runbook":
        print(mem.runbook(args.project), end="")
    return 0


def cmd_handoff(args, reg: Registry) -> int:
    project_dir = Path(args.dir).resolve()
    if args.handoff_action == "create":
        fields = (load_yaml(Path(args.from_file)) or {}) if args.from_file else {}
        for key in handoff.FIELDS:
            value = getattr(args, key, None)
            if value:
                fields[key] = value
        data = handoff.create(fields, project_dir=project_dir, source_agent=args.source or "", target_agent=args.to or "")
        json_path, md_path = handoff.write(data, project_dir)
        print(f"wrote {json_path} and {md_path}")
        return 0
    data = handoff.read(project_dir)
    if args.handoff_action == "show":
        out(data if args.json else handoff.markdown(data), args.json)
    elif args.handoff_action == "prompt":
        print(handoff.prompt(data), end="")
    elif args.handoff_action == "validate":
        print("valid")
    return 0


# ---- mcp, upstream, doctor ------------------------------------------------------

def cmd_mcp(args, reg: Registry) -> int:
    if args.mcp_action == "list":
        rows = [{"id": k, "name": v["name"], "risk": v["risk"], "credentials": v.get("credentials")} for k, v in mcp.servers().items()]
        out(rows, args.json)
    elif args.mcp_action == "show":
        out(mcp.servers().get(args.id) or {}, args.json)
    elif args.mcp_action == "export":
        name, content = mcp.export(args.ids, args.target)
        print(f"# {name}\n{content}", end="")
    return 0


def cmd_upstream(args, reg: Registry) -> int:
    action = args.upstream_action
    if not updates.upstream_file().is_file() and action not in ("list", "validate"):
        raise KitError(f"no source list: create {updates.upstream_file()} (it stays private, outside the repository)")
    if action == "list":
        rows = [{"id": k, "decision": v["decision"], "license": v["license"], "revision": v["revision"][:12],
                 "category": v.get("category")} for k, v in updates.entries().items()]
        if args.json:
            out(rows, True)
        else:
            for r in rows:
                print(f"{r['id']:<18} {r['decision']:<10} {r['license']:<14} {r['revision']}")
        return 0
    if action == "validate":
        problems = updates.validate()
        for p in problems:
            print(p)
        print(f"{len(updates.entries())} upstream entries, {len(problems)} problem(s)")
        return 1 if problems else 0
    if action == "check":
        out(updates.check(args.ids or None), args.json)
    elif action == "fetch":
        result = updates.fetch(args.id, args.revision)
        if not args.json:
            result["scan"] = {k: result["scan"][k] for k in ("worst", "suggested_status", "license")} | {"findings": len(result["scan"]["findings"])}
        out(result, args.json)
    elif action == "diff":
        print(updates.diff(args.id, args.revision), end="")
    elif action == "pin":
        out(updates.pin(args.id, args.revision, reviewer=args.reviewer or ""), args.json)
    elif action == "rollback":
        out(updates.rollback(args.id), args.json)
    return 0


def cmd_doctor(args, reg: Registry) -> int:
    checks = []

    def add(name: str, ok: bool | None, detail: str) -> None:
        checks.append({"check": name, "status": "ok" if ok else ("info" if ok is None else "problem"), "detail": detail})

    add("python", sys.version_info >= (3, 9), platform.python_version())
    add("platform", None, f"{platform.system()} {platform.release()}" + (" (WSL)" if "microsoft" in platform.release().lower() else ""))
    add("catalog", not reg.validate(), f"{len(reg.all())} skills")
    add("git", shutil.which("git") is not None, shutil.which("git") or "not found (needed for upstream updates)")
    add("sqlite fts5", _fts5(), "full-text memory search" if _fts5() else "missing: memory search uses substring matching")
    try:
        status = Memory().status()
        add("memory", True, f"{status['notes']} notes, schema v{status['schema_version']} at {status['path']}")
    except Exception as exc:  # noqa: BLE001 - doctor reports every failure
        add("memory", False, str(exc))
    add("personal settings", (config_dir() / "user.yaml").is_file() or None,
        str(config_dir()) if (config_dir() / "user.yaml").is_file() else f"not created yet (azkit profiles init); defaults apply")
    for tool in ("gitleaks", "semgrep", "trivy", "osv-scanner"):
        add(f"tool {tool}", shutil.which(tool) is not None or None, shutil.which(tool) or "optional, not installed")
    center = Path(os.environ.get("AZ_CENTER_ROOT") or _center_root())
    add("AZ AI Center", (center / "agents" / "skill_kit.py").is_file() or None,
        str(center) if (center / "agents" / "skill_kit.py").is_file() else "not found (optional)")
    if args.json:
        out(checks, True)
    else:
        for c in checks:
            mark = {"ok": "✔", "info": "·", "problem": "✘"}[c["status"]]
            print(f"{mark} {c['check']:<18} {c['detail']}")
    return 1 if any(c["status"] == "problem" for c in checks) else 0


def _center_root() -> str:
    marker = Path.home() / ".local" / "bin" / "az-center-root"
    if marker.is_file():
        return marker.read_text(encoding="utf-8").strip()
    return str(Path.home() / "dev" / "az-local-ai")


def _fts5() -> bool:
    try:
        sqlite3.connect(":memory:").execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        return True
    except sqlite3.OperationalError:
        return False


def cmd_status(args, reg: Registry) -> int:
    by_status: dict[str, int] = {}
    for s in reg.all():
        by_status[s.status] = by_status.get(s.status, 0) + 1
    data = {"revision": installer.kit_revision(), "root": str(ROOT),
            "skills": len(reg.all()), "by_status": by_status, "categories": sorted(reg.by_category()),
            "roles": len(roles.load()), "profiles": len(profiles.professions()), "project_profiles": len(profiles.projects()),
            "providers": len(providers.catalog()), "mcp_servers": len(mcp.servers()), "upstream": len(updates.entries()),
            "config": str(config_dir()), "data": str(data_dir())}
    out(data, args.json)
    return 0


# ---- parser -------------------------------------------------------------------

def _host_target(p, hosts=installer.INSTALL_HOSTS):
    p.add_argument("--host", choices=hosts, default="codex")
    where = p.add_mutually_exclusive_group()
    where.add_argument("--user", action="store_true", help="the user's skills folder")
    where.add_argument("--project", type=Path, help="a project folder")


def _context_args(p):
    p.add_argument("--skills", nargs="*", help="skill ids, or 'auto' to route (default)")
    p.add_argument("--level", choices=context.LEVELS)
    p.add_argument("--budget", type=int, help="instruction budget in tokens")
    p.add_argument("--exact", action="store_true", help="never shorten text; fail if it does not fit")
    p.add_argument("--provider")
    p.add_argument("--model")
    p.add_argument("--task", default="")
    p.add_argument("--acceptance", action="append")
    p.add_argument("--project", type=Path, help="project folder (stack detection)")
    p.add_argument("--project-profile")
    p.add_argument("--memory-project", help="add a memory brief for this project slug")
    p.add_argument("--personal", action="store_true", help="include personal preferences")
    p.add_argument("--role")
    p.add_argument("--language")


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="azkit", description="AZ Agent Kit: one catalog, any AI.")
    ap.add_argument("--version", action=RevisionAction, help="print the Git revision of the kit and exit")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    sub = ap.add_subparsers(dest="command", required=True)

    sk = sub.add_parser("skills", help="catalog, install, scan, evaluate and build skills")
    ss = sk.add_subparsers(dest="skills_action", required=True)
    p = ss.add_parser("list")
    p.add_argument("--category", choices=sorted(schema.CATEGORIES))
    p.add_argument("--status", choices=schema.STATUSES)
    p = ss.add_parser("search")
    p.add_argument("query", nargs="+")
    p.add_argument("--category", choices=sorted(schema.CATEGORIES))
    p.add_argument("--limit", type=int, default=10)
    p = ss.add_parser("info")
    p.add_argument("id")
    p.add_argument("--preview", action="store_true", help="include the instructions")
    ss.add_parser("validate", help="skills, roles, profiles, upstream and MCP catalogs")
    p = ss.add_parser("scan")
    p.add_argument("target", help="skill id or a folder/file")
    p = ss.add_parser("deps")
    p.add_argument("ids", nargs="+")
    p.add_argument("--optional", action="store_true")
    p = ss.add_parser("conflicts")
    p.add_argument("ids", nargs="+")
    p.add_argument("--host")
    p.add_argument("--check-permissions", action="store_true")
    for name in ("install", "update"):
        p = ss.add_parser(name)
        p.add_argument("ids", nargs="*")
        p.add_argument("--profile", action="append")
        _host_target(p)
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--force", action="store_true", help="replace locally changed files (a backup is kept)")
        p.add_argument("--allow-unreviewed", action="store_true")
    p = ss.add_parser("uninstall")
    p.add_argument("ids", nargs="*")
    _host_target(p)
    for name in ("rollback", "status"):
        _host_target(ss.add_parser(name))
    for name in ("enable", "disable"):
        ss.add_parser(name).add_argument("id")
    p = ss.add_parser("evaluate")
    p.add_argument("suite")
    p.add_argument("--provider", default="mock")
    p.add_argument("--model")
    p.add_argument("--conditions", nargs="+")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--max-calls", type=int)
    p.add_argument("--allow-paid", action="store_true")
    p.add_argument("--level", choices=context.LEVELS, default="standard")
    p.add_argument("--save", action="store_true")
    p.add_argument("--full", action="store_true", help="include every run")
    p = ss.add_parser("new")
    p.add_argument("id")
    p.add_argument("--category", required=True, choices=sorted(schema.CATEGORIES))
    p.add_argument("--description", required=True)
    p.add_argument("--kind", choices=builder.KINDS, default="workflow")
    p.add_argument("--when")
    p.add_argument("--steps")
    p.add_argument("--dest", type=Path)
    p = ss.add_parser("from-workflow")
    p.add_argument("id")
    p.add_argument("file", type=Path)
    p.add_argument("--category", required=True, choices=sorted(schema.CATEGORIES))
    p.add_argument("--description", required=True)
    p = ss.add_parser("import")
    p.add_argument("path", type=Path)
    p.add_argument("--license")
    p.add_argument("--url")
    p.add_argument("--revision")
    p.add_argument("--overwrite", action="store_true")
    p = ss.add_parser("check")
    p.add_argument("path", type=Path)
    p = ss.add_parser("review")
    p.add_argument("id")
    decision = p.add_mutually_exclusive_group(required=True)
    decision.add_argument("--approve", action="store_true")
    decision.add_argument("--block", action="store_true")
    p.add_argument("--reviewer", required=True)
    p.add_argument("--note")
    p = ss.add_parser("bump")
    p.add_argument("path", type=Path)
    p.add_argument("part", choices=("major", "minor", "patch"), nargs="?", default="patch")
    p = ss.add_parser("publish")
    p.add_argument("path", type=Path)
    p.add_argument("--overwrite", action="store_true")

    p = sub.add_parser("route", help="choose skills for a request and explain why")
    p.add_argument("request", nargs="+")
    p.add_argument("--project", type=Path)
    p.add_argument("--profile", action="append")
    p.add_argument("--project-profile")
    p.add_argument("--require", action="append")
    p.add_argument("--exclude", action="append")
    p.add_argument("--provider")
    p.add_argument("--model")
    p.add_argument("--host")
    p.add_argument("--max-risk", choices=schema.RISKS, default="high")
    p.add_argument("--max-skills", type=int, default=3)
    p.add_argument("--explain", action="store_true")

    p = sub.add_parser("context", help="assemble instructions for one task within a token budget")
    _context_args(p)
    p.add_argument("--out")
    p.add_argument("--report", action="store_true", help="show token usage instead of the text")

    p = sub.add_parser("export", help="package instructions for a host (Codex, Claude, ChatGPT, Grok, Gemini, Ollama ...)")
    p.add_argument("--host", required=True)
    p.add_argument("--profile", action="append")
    p.add_argument("--dest", help="write files here (otherwise print)")
    p.add_argument("--force", action="store_true")
    _context_args(p)

    pr = sub.add_parser("profiles", help="profession and project profiles, personal settings")
    ps = pr.add_subparsers(dest="profiles_action", required=True)
    ps.add_parser("list")
    for name in ("show", "resolve"):
        ps.add_parser(name).add_argument("ids", nargs="+")
    p = ps.add_parser("install")
    p.add_argument("ids", nargs="+")
    _host_target(p)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true")
    p = ps.add_parser("create")
    p.add_argument("id")
    p.add_argument("--skills", nargs="+", required=True)
    p.add_argument("--includes", nargs="*")
    p.add_argument("--name")
    p.add_argument("--description")
    p = ps.add_parser("export")
    p.add_argument("id")
    p.add_argument("--out")
    p = ps.add_parser("import")
    p.add_argument("file", type=Path)
    p.add_argument("--overwrite", action="store_true")
    ps.add_parser("init", help="create ~/.config/az-agent-kit from templates").add_argument("--force", action="store_true")
    ps.add_parser("projects", help="project profiles").add_argument("id", nargs="?")

    rl = sub.add_parser("roles", help="specialised agent roles")
    rs = rl.add_subparsers(dest="roles_action", required=True)
    rs.add_parser("list")
    rs.add_parser("show").add_argument("id")
    p = rs.add_parser("render")
    p.add_argument("id")
    p.add_argument("--compact", action="store_true")

    pv = sub.add_parser("providers", help="model providers")
    vs = pv.add_subparsers(dest="providers_action", required=True)
    vs.add_parser("list")
    p = vs.add_parser("configure")
    p.add_argument("id")
    p.add_argument("--base-url")
    p.add_argument("--key-env", help="NAME of the environment variable holding the key")
    p.add_argument("--default-model")
    p = vs.add_parser("test", help="list models and record reported capabilities (no generation)")
    p.add_argument("id")
    p.add_argument("--quick", action="store_true")

    md = sub.add_parser("models", help="model capability registry")
    ms = md.add_subparsers(dest="models_action", required=True)
    ms.add_parser("families")
    p = ms.add_parser("show")
    p.add_argument("provider")
    p.add_argument("model")
    ms.add_parser("probe").add_argument("provider")

    me = sub.add_parser("memory", help="working memory (SQLite)")
    me.add_argument("--db", type=Path, help=argparse.SUPPRESS)
    es = me.add_subparsers(dest="memory_action", required=True)
    es.add_parser("status")
    p = es.add_parser("add")
    p.add_argument("--project", required=True)
    p.add_argument("kind", choices=KINDS)
    p.add_argument("text", nargs="+")
    p.add_argument("--scope", choices=SCOPES)
    p.add_argument("--tag", action="append")
    priv = p.add_mutually_exclusive_group()
    priv.add_argument("--private", action="store_true")
    priv.add_argument("--public", action="store_true")
    p.add_argument("--expires-days", type=int)
    p.add_argument("--agent")
    p.add_argument("--session")
    p.add_argument("--category")
    p.add_argument("--do-instead")
    for name in ("search", "list"):
        p = es.add_parser(name)
        p.add_argument("--project", required=True)
        p.add_argument("query", nargs="*")
        p.add_argument("--scope", action="append", choices=SCOPES)
        p.add_argument("--kind", action="append", choices=KINDS)
        p.add_argument("--all", action="store_true", help="include completed tasks")
        p.add_argument("--limit", type=int, default=20)
        p.add_argument("--agent")
        p.add_argument("--session")
    p = es.add_parser("show")
    p.add_argument("--project", required=True)
    p.add_argument("id", type=int)
    p = es.add_parser("edit")
    p.add_argument("--project", required=True)
    p.add_argument("id", type=int)
    p.add_argument("--text", nargs="+")
    p.add_argument("--tag", action="append")
    priv = p.add_mutually_exclusive_group()
    priv.add_argument("--private", action="store_true")
    priv.add_argument("--public", action="store_true")
    p.add_argument("--expires-days", type=int, help="0 removes the expiry")
    p.add_argument("--do-instead")
    for name in ("done", "forget"):
        p = es.add_parser(name)
        p.add_argument("--project", required=True)
        p.add_argument("id", type=int)
    es.add_parser("prune")
    p = es.add_parser("export")
    p.add_argument("--project")
    p.add_argument("--include-private", action="store_true")
    p.add_argument("--out")
    es.add_parser("import").add_argument("file")
    p = es.add_parser("brief")
    p.add_argument("--project", required=True)
    p.add_argument("query", nargs="*")
    p.add_argument("--budget", type=int, default=600)
    p.add_argument("--local", action="store_true", help="the brief stays on a local model")
    p.add_argument("--include-private", action="store_true")
    es.add_parser("runbook").add_argument("--project", required=True)

    ho = sub.add_parser("handoff", help="portable task handoff between agents")
    hs = ho.add_subparsers(dest="handoff_action", required=True)
    p = hs.add_parser("create")
    p.add_argument("--dir", default=".")
    p.add_argument("--from-file", help="YAML with the handoff fields")
    p.add_argument("--from", dest="source")
    p.add_argument("--to")
    for key in handoff.FIELDS:
        if key in handoff.LISTS:
            p.add_argument(f"--{key.replace('_', '-')}", dest=key, action="append")
        else:
            p.add_argument(f"--{key.replace('_', '-')}", dest=key)
    for name in ("show", "prompt", "validate"):
        hs.add_parser(name).add_argument("--dir", default=".")

    mc = sub.add_parser("mcp", help="MCP server registry")
    cs = mc.add_subparsers(dest="mcp_action", required=True)
    cs.add_parser("list")
    cs.add_parser("show").add_argument("id")
    p = cs.add_parser("export")
    p.add_argument("ids", nargs="+")
    p.add_argument("--target", choices=mcp.TARGETS, required=True)

    up = sub.add_parser("upstream", help="pinned external sources from the private list")
    us = up.add_subparsers(dest="upstream_action", required=True)
    us.add_parser("list")
    us.add_parser("validate")
    us.add_parser("check").add_argument("ids", nargs="*")
    p = us.add_parser("fetch")
    p.add_argument("id")
    p.add_argument("--revision")
    p = us.add_parser("diff")
    p.add_argument("id")
    p.add_argument("revision")
    p = us.add_parser("pin")
    p.add_argument("id")
    p.add_argument("revision")
    p.add_argument("--reviewer")
    us.add_parser("rollback").add_argument("id")

    sub.add_parser("doctor", help="check the environment")
    sub.add_parser("status", help="catalog summary")
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]  # accept --json anywhere on the line
    args = parser().parse_args(argv)
    args.json = as_json
    try:
        reg = Registry.load()
        handlers = {"skills": cmd_skills, "route": cmd_route, "context": cmd_context, "export": cmd_export,
                    "profiles": cmd_profiles, "roles": cmd_roles, "providers": cmd_providers, "models": cmd_models,
                    "memory": cmd_memory, "handoff": cmd_handoff, "mcp": cmd_mcp, "upstream": cmd_upstream,
                    "doctor": cmd_doctor, "status": cmd_status}
        return handlers[args.command](args, reg)
    except KitError as exc:
        print(f"azkit: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0
