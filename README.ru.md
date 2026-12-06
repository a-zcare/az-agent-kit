# AZ Agent Kit

Модульная библиотека навыков, профилей агентов, сценариев, памяти, управления контекстом и проверки качества для Codex, Claude, GPT, Grok, Gemini и локальных моделей. Не привязана к одному провайдеру.

[English](README.md) · [Сценарии](WORKFLOWS.md) · [От идеи до релиза](PLAYBOOK.md) · [Каталог инструментов](CATALOG.md) · [Архитектура](docs/ARCHITECTURE.md) · [Установка](docs/INSTALL.md) · [Провайдеры](docs/PROVIDERS.md) · [Профили](docs/PROFILES.md) · [Изменения](CHANGELOG.md)

Один каталог навыков в открытом формате [Agent Skills](https://agentskills.io) (`SKILL.md`) и небольшой движок `azkit`. Движок выбирает навыки под задачу, укладывает их в контекстное окно модели и передаёт в нужный инструмент. Один и тот же навык работает в Codex, Claude Code, Gemini CLI, ChatGPT, Grok, Claude.ai, Ollama, LM Studio, llama.cpp, vLLM и любом OpenAI-совместимом API.

## Состав

| Часть | Что делает | Где |
|---|---|---|
| Навыки | 44 сценария в 10 категориях: `SKILL.md` и `manifest.yaml` | [`skills/`](skills), копия в [`.agents/skills/`](.agents/skills) |
| Маршрутизатор | Выбирает один основной навык и добавляет второй только при необходимости, объясняет выбор | `azkit route` |
| Менеджер контекста | Собирает правила, задачу, навыки, предпочтения и память в пределах бюджета токенов (4 уровня) | `azkit context` |
| Адаптеры | Создают нужные файлы для каждого инструмента | `azkit export` |
| Установщик | Установка по профилю или по имени: lock-файл, пробный запуск, обновление, откат, удаление | `azkit skills install`, `scripts/install.sh`, `scripts/install.ps1` |
| Профили | 21 профиль профессий (можно выбрать несколько), профили проектов, личные настройки | [`profiles/`](profiles), `~/.config/az-agent-kit` |
| Роли | 37 специализированных ролей; роль не даёт дополнительных разрешений | [`agents/`](agents) |
| Память | Локальные заметки SQLite: области, уроки, экспорт и импорт, краткая сводка для новой сессии | `azkit memory` |
| Передача задачи | Единый формат передачи задачи между агентами и провайдерами | `azkit handoff` |
| Провайдеры и модели | 17 провайдеров; заявленные возможности и проверенные факты | `azkit providers`, `azkit models` |
| Проверка качества | Сравнение модели с навыком и без него в пределах бюджета вызовов | `azkit skills evaluate` |
| Безопасность | Сканер, статусы навыков, закреплённые upstream-источники, MCP без автозапуска | `azkit skills scan`, `azkit upstream` |

```mermaid
flowchart LR
  R[Запрос] --> RT[Маршрутизатор]
  P[Профили] --> RT
  M[Возможности модели] --> RT
  RT --> D[Зависимости и конфликты]
  D --> C[Менеджер контекста]
  MEM[Сводка памяти] --> C
  PREF[Личные и проектные настройки] --> C
  C --> A[Адаптер]
  A --> H1[Папка навыков Codex / Claude Code]
  A --> H2[Файл контекста Gemini CLI / Aider]
  A --> H3[Файл для вставки в ChatGPT / Grok / Claude.ai]
  A --> H4[Modelfile Ollama / JSON для OpenAI-совместимых API]
```

## Категории

`development` · `platforms` · `memory` · `design` · `business` · `agents` · `security` · `writing` · `ai-data` · `operations`. Полный список: `python3 scripts/azkit.py skills list` или [WORKFLOWS.md](WORKFLOWS.md).

## Быстрый старт

Нужны Git, Python 3.9 или новее и PyYAML. После клонирования сеть не нужна.

```bash
git clone https://github.com/a-zcare/az-agent-kit.git
cd az-agent-kit
python3 -m pip install --user pyyaml==6.0.3
python3 scripts/azkit.py doctor
```

Установка навыков для одной или нескольких профессий в проект. Сначала пробный запуск:

```bash
scripts/install.sh --profile developer,designer --host codex --project /path/to/project --dry-run
scripts/install.sh --profile developer,designer --host codex --project /path/to/project
scripts/install.sh status --host codex --project /path/to/project
scripts/install.sh rollback --host codex --project /path/to/project
```

В Windows используй `.\scripts\install.ps1` с теми же аргументами. Подробно: [docs/INSTALL.md](docs/INSTALL.md).

## Работа с любой моделью

```bash
python3 scripts/azkit.py route "проверь этот pull request на регрессии" --explain
python3 scripts/azkit.py context --skills az-review --level compact --task "Проверь diff" --report
python3 scripts/azkit.py export --host chatgpt --profile developer --dest ./out
python3 scripts/azkit.py export --host ollama --model qwen3:8b --skills az-delivery --dest ./out
```

| Инструмент | Как передаются инструкции |
|---|---|
| Codex, Claude Code | Папка навыков (`.agents/skills`, `.claude/skills`) и `AZ-CONTEXT.md` |
| Gemini CLI, Aider, другие агенты | Файл контекста (`GEMINI.md`, `CONVENTIONS.md`, `AZ-INSTRUCTIONS.md`) |
| Continue | Папка правил |
| ChatGPT, Claude.ai, Grok, Gemini (веб) | Файл для вставки в инструкции проекта |
| Ollama | `Modelfile` с блоком `SYSTEM` |
| LM Studio, llama.cpp, vLLM, OpenAI-совместимые API | Системный промпт или JSON запроса |
| AZ AI Center | Git-источник каталога |

Полная матрица: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Профили и личные настройки

Можно выбрать одну или несколько профессий: `minimal`, `developer`, `fullstack`, `frontend`, `backend`, `mobile`, `devops`, `cloud`, `architect`, `designer`, `business`, `marketing`, `product-manager`, `security`, `research`, `ai-engineer`, `data-analyst`, `technical-writer`, `personal-assistant`, `custom`, `full`. Профиль `full` включает все проверенные навыки каталога и не устанавливает внешние инструменты и сервисы.

Личные предпочтения (язык, стиль, автономность, правила git, бюджет, разрешения, провайдеры) хранятся в `~/.config/az-agent-kit` и не попадают в репозиторий:

```bash
python3 scripts/azkit.py profiles init
```

Подробно: [docs/PROFILES.md](docs/PROFILES.md).

## Память и передача задачи

```bash
python3 scripts/azkit.py memory add --project my-app decision "Кэш храним в SQLite"
python3 scripts/azkit.py memory add --project my-app lesson "Сетевые тесты нестабильны" --do-instead "Подменять HTTP-клиент"
python3 scripts/azkit.py memory brief --project my-app --budget 400
python3 scripts/azkit.py handoff create --project my-app --task "Вход" --goal "Пользователь входит" --state "Форма готова" --next-action "Тест API"
```

База та же, что у `scripts/memory.py` (`~/.local/share/ai-teacher/memory.sqlite3`); она обновляется на месте с резервной копией. Приватные заметки не передаются облачным моделям без разрешения в политике. Подробно: [MEMORY.md](MEMORY.md).

## AZ AI Center

```bash
az-agents skills add-source --name az-agent-kit --git https://github.com/a-zcare/az-agent-kit --ref main
az-agents skills enable
```

`az-agents skills update-source` и `az-agents skills rollback` (или страница Agent Kit в веб-интерфейсе AZ AI Center) переносят и возвращают закреплённую ревизию. Чтобы использовать движок из AZ AI Center, один раз укажи проверенный локальный checkout: `az-agents kit configure ~/work/az-agent-kit`, затем `az-agents kit route "…"`. Код из загруженных Git-источников не выполняется. Веб-интерфейс пока не показывает функции движка.

## Ограничения

- CI проверяет файлы и папки, которые читают инструменты, но не саму загрузку навыка в Codex или Claude Code.
- Возможности моделей в каталоге заявлены производителями, пока не выполнен `azkit models probe`.
- Наборы проверок небольшие: результат относится к одной модели и нескольким задачам.
- Сканер работает по шаблонам; чистый результат не заменяет ревью.
- Собственного графического интерфейса у kit нет; функции движка доступны только из командной строки.

## Проверка и участие

```bash
python3 -m unittest discover tests
python3 scripts/azkit.py skills validate
```

См. [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [THIRD_PARTY.md](THIRD_PARTY.md), [решения по upstream](docs/UPSTREAM.md) и [план развития](docs/ROADMAP.md).

## Лицензия

[MIT](LICENSE). Сторонние источники сохраняют свои лицензии.
