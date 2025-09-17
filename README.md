# isitup

бот в телегу чтобы мониторить свои впски

## команды

- `/status` `/status <name>` `/status all`
- `/ping <name>`
- `/run <name> <cmd>` — только из whitelist
- `/add /list /show /edit /rm`
- `/allowed`

## запуск

1. `cp .env.example .env` и заполнить (`TG_TOKEN`, `ADMINS` через запятую, `ALLOWED_CMDS` через `;`)
2. `uv sync`
3. `uv run python -m isitup.main`
