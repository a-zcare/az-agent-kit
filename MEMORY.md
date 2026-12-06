# Локальная память

Инструкции для сценария находятся в [az-memory](skills/az-memory/SKILL.md). Используй `AGENTS.md` для общих инструкций и приватные локальные файлы для персональных правил.

Заметки хранятся в SQLite. Путь по умолчанию `~/.local/share/ai-teacher/memory.sqlite3` сохранён для совместимости. Сессии под одним пользователем с одинаковым `XDG_DATA_HOME` используют одну базу.

## Две команды, одна база

`scripts/memory.py` — прежний простой интерфейс (задачи и решения):

```bash
python3 scripts/memory.py --project example-project add task "Проверить установку в чистом профиле"
python3 scripts/memory.py --project example-project list --query установка
```

`azkit memory` — расширенный интерфейс. При первом запуске он обновляет схему до версии 2 и создаёт резервную копию `memory.sqlite3.bak-v1`. `scripts/memory.py` продолжает работать с обновлённой базой.

```bash
python3 scripts/azkit.py memory add --project my-app decision "Кэш храним в SQLite"
python3 scripts/azkit.py memory add --project my-app lesson "Сетевые тесты нестабильны" --category testing --do-instead "Подменять HTTP-клиент"
python3 scripts/azkit.py memory search --project my-app кэш
python3 scripts/azkit.py memory brief --project my-app --budget 400
python3 scripts/azkit.py memory runbook --project my-app
python3 scripts/azkit.py memory export --project my-app > my-app-notes.json
python3 scripts/azkit.py memory prune
```

## Области и типы

| Область | Кто видит |
|---|---|
| `project` | Только этот проект |
| `user` | Все проекты пользователя (по умолчанию приватно) |
| `session` | Одна сессия (`--session`), истекает через 7 дней |
| `agent` | Один агент (`--agent`) |
| `shared` | Все проекты |
| `lesson` | Урок проекта или общий урок (`global`) |

Типы: `rule`, `task`, `decision`, `lesson`, `preference`, `error`, `fix`, `negative`, `agreement`, `solution`, `handoff`.

## Правила

- Заметки одного проекта никогда не попадают в выдачу другого проекта.
- Текст, похожий на секрет (токены, пароли, приватные ключи), отклоняется.
- Приватные заметки не включаются в экспорт и в сводку для облачных моделей, если `permissions.yaml` (`memory.share_private_with`) этого не разрешает.
- История разговоров не сохраняется автоматически. Заметки добавляются по просьбе пользователя или когда запись сессии включена явно.
- `memory prune` удаляет заметки с истёкшим сроком.

Файлы продолжения задач `STATE.md`, `.az/HANDOFF.md` и `.az/<задача>.ledger.md` ведутся отдельно от SQLite. `azkit handoff create` пишет `.az/handoff.json` и `.az/HANDOFF.md` в едином формате. Прочитай последние записи, прежде чем возобновить задачу.
