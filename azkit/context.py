"""Context manager and prompt adapter.

Builds the instruction block for one request from: the required safety rules,
the selected skills, the user's and project's preferences and a short memory
brief. Each part is estimated in tokens and fitted to a budget. Detail levels:

* full     - complete instructions, several skills.
* standard - complete primary skill, compact follow-ups.
* compact  - compact text for every skill (small local models).
* minimal  - the task, the required rules and one compact skill.

The required rules and acceptance criteria are never shortened or dropped.
With ``exact=True`` nothing is shortened; the build fails if it does not fit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from azkit.registry import Registry, Skill
from azkit.util import ROOT, KitError, estimate_tokens

LEVELS = ("full", "standard", "compact", "minimal")
CORE_RULES_FILE = ROOT / "templates" / "core-rules.md"
_OBLIGATION = re.compile(r"\b(never|must|do not|don't|only|ask before|required|always|не\s|никогда|обязательно)\b", re.I)


def core_rules() -> str:
    return CORE_RULES_FILE.read_text(encoding="utf-8").strip()


def level_for(context_window: int | None, complexity: str = "normal") -> str:
    """Pick a detail level from the model's context window (tokens)."""
    if not context_window:
        return "standard"
    if context_window < 8_000:
        level = "minimal"
    elif context_window < 32_000:
        level = "compact"
    elif context_window < 100_000:
        level = "standard"
    else:
        level = "full"
    if complexity == "simple" and level == "full":
        level = "standard"
    return level


def instruction_budget(context_window: int | None, level: str, output_reserve: int = 0) -> int:
    """Share of the window for instructions; the rest stays for the task, files and the answer."""
    if not context_window:
        return {"full": 12_000, "standard": 6_000, "compact": 2_000, "minimal": 900}[level]
    share = {"full": 0.15, "standard": 0.12, "compact": 0.10, "minimal": 0.10}[level]
    return max(400, int((context_window - output_reserve) * share))


def compress(text: str, limit_tokens: int) -> str:
    """Keep the first paragraph and every sentence with an obligation, up to the limit."""
    if estimate_tokens(text) <= limit_tokens:
        return text
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    kept: list[str] = [paragraphs[0]] if paragraphs else []
    for paragraph in paragraphs[1:]:
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            if _OBLIGATION.search(sentence):
                kept.append(sentence.strip())
    result = "\n".join(kept)
    while estimate_tokens(result) > limit_tokens and len(kept) > 1:
        kept.pop()
        result = "\n".join(kept)
    return result


@dataclass
class Part:
    name: str
    text: str
    required: bool = False

    @property
    def tokens(self) -> int:
        return estimate_tokens(self.text)


@dataclass
class Bundle:
    level: str
    budget: int
    parts: list[Part] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    shortened: list[str] = field(default_factory=list)

    @property
    def tokens(self) -> int:
        return sum(p.tokens for p in self.parts)

    def text(self) -> str:
        return "\n\n".join(p.text.strip() for p in self.parts if p.text.strip()) + "\n"

    def report(self) -> dict:
        return {"level": self.level, "budget": self.budget, "tokens": self.tokens,
                "parts": [{"name": p.name, "tokens": p.tokens, "required": p.required} for p in self.parts],
                "dropped": self.dropped, "shortened": self.shortened}


def skill_text(skill: Skill, level: str, primary: bool) -> str:
    if level == "full" or (level == "standard" and primary):
        body = skill.body.strip()
    else:
        body = skill.compact_text().strip()
    return f"## Skill: {skill.id}\n\n{body}"


def build(registry: Registry, skills: list[str], *, level: str = "standard", budget: int | None = None,
          task: str = "", acceptance: list[str] | None = None, preferences: str = "", project: str = "",
          memory: str = "", exact: bool = False, language: str | None = None) -> Bundle:
    if level not in LEVELS:
        raise KitError(f"unknown level {level!r}; use one of {', '.join(LEVELS)}")
    budget = budget or instruction_budget(None, level)
    bundle = Bundle(level=level, budget=budget)
    required = [Part("core-rules", core_rules(), required=True)]
    if task:
        required.append(Part("task", f"## Task\n\n{task.strip()}", required=True))
    if acceptance:
        required.append(Part("acceptance", "## Acceptance criteria\n\n" + "\n".join(f"- {a}" for a in acceptance), required=True))
    if language:
        required.append(Part("language", f"Answer in {language} unless the user asks otherwise.", required=True))
    selected = skills[:1] if level == "minimal" else skills
    optional: list[Part] = []
    for index, sid in enumerate(selected):
        optional.append(Part(f"skill:{sid}", skill_text(registry.get(sid), level, primary=index == 0)))
    if preferences and level != "minimal":
        optional.append(Part("preferences", f"## Preferences\n\n{preferences.strip()}"))
    if project:
        optional.append(Part("project", f"## Project\n\n{project.strip()}"))
    if memory and level != "minimal":
        optional.append(Part("memory", f"## Relevant notes\n\n{memory.strip()}"))
    for sid in skills[len(selected):]:
        bundle.dropped.append(f"skill:{sid} (level {level} keeps one skill)")

    bundle.parts.extend(required)
    used = bundle.tokens
    if used > budget:
        raise KitError(f"required rules, task and acceptance criteria need {used} tokens; budget is {budget}")
    for part in optional:
        room = budget - used
        if part.tokens <= room:
            bundle.parts.append(part)
            used += part.tokens
            continue
        if exact:
            raise KitError(f"{part.name} needs {part.tokens} tokens but only {room} remain; "
                           "exact mode does not shorten text (raise the budget or choose fewer skills)")
        if room >= 80:
            short = compress(part.text, room)
            if estimate_tokens(short) <= room and short.strip():
                bundle.parts.append(Part(part.name, short))
                bundle.shortened.append(part.name)
                used += estimate_tokens(short)
                continue
        bundle.dropped.append(part.name)
    # Keep the required rules first and the task last-but-closest to the model's attention.
    order = {"core-rules": 0, "preferences": 1, "project": 2, "memory": 3, "task": 8, "acceptance": 9, "language": 10}
    bundle.parts.sort(key=lambda p: order.get(p.name, 5))
    return bundle
