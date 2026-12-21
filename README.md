# cocobot

The Thailand Discord's coconut-powered bot, now on the [cocostarter](https://docs.yanawa.io/cocostarter) framework. **v4.0.0** is a rewrite of [cocobot on GitLab](https://gitlab.com/thailand-discord/bots/cocobot/) (tag `v3.9.0`, `main` at `02cef53`). The slash commands, the visa reminder, the tate GIF, and the warning system are still here. Postgres, Redis, and SQLAlchemy are gone. State lives in one SQLite file.

Full documentation: **https://docs.yanawa.io/cocostarter**

Works on Python 3.10 - 3.15.

## What it does

| Command / trigger | What happens |
| --- | --- |
| /weather [location] [units] | Current weather embed with a °C/°F toggle button. Location defaults to the channel's city, else Bangkok. |
| /time [location] | Local time in a city or country (default Bangkok). |
| /exchangerate [from_currency] [to_currency] [amount] | Currency conversion (default 1 USD to THB). |
| /pollution [city] | AQI with a colour and an uncalled-for coconut comment. |
| /translate <text> [from_language] [to_language] | Gemini translation, shown as a stacked input/output embed. |
| /transliterate <text> | Thai text into Latin script with tone marks (Gemini). |
| /learn | A random Thai word with translation and pronunciation. |
| /summarize [limit] | Slightly sarcastic summary of the last 1-50 messages (default 20). |
| /warn <user> [reason] | Moderator warning. Third warning = kick. Optional warned role. |
| /unwarn <user> [all] | Clears a member's warnings, or wipes all warnings with all: True. |
| /hello | Greets you and counts greetings in SQLite. |
| /simulate-leave [user] | Staff preview of a fun leave line. Nobody is removed. |
| Member leaves | Professional line in the log channel. Fun line in their last text channel only when `LEAVE_PUBLIC_ANNOUNCEMENTS=true`. |
| @cocobot (mention only) | The "🥥 Cocobot at your service!" info card. The card says v4.0.0. |
| "visa" in #visa | One-time reminder to mention your nationality. |
| "tate" in a message | Bottom G GIF, 3-minute cooldown per user. |
| @Nal | Nal tribute image. |
| Status | "Playing Waiting for a coconut to fall". |

## Installation (brace yourself, it's three commands)

```bash
git clone https://gitlab.com/thailand-discord/bots/cocobot.git
cd cocobot
cp .env.example .env
```

Open `.env` and fill in the two values marked `[REQUIRED]`:



- `DISCORD_TOKEN` - from the [Discord Developer Portal](https://discord.com/developers/applications) -> your app -> Bot -> Reset Token. Your old `DISCORD_BOT_TOKEN` still works, nostalgia included.
- `DISCORD_GUILD_ID` - enable Developer Mode in Discord, right-click your server -> Copy Server ID. `DISCORD_SERVER_ID` is accepted too.

Then, in the same portal under **Bot -> Privileged Gateway Intents**, switch on **Server Members Intent** and **Message Content Intent**. Skip this and Discord will refuse to let the bot in, which is rude but technically correct.

Add the keys for the features you actually use: `WEATHERAPI_API_KEY`, `LOCALTIME_API_KEY`, `CURRENCYAPI_API_KEY`, `ACQIN_API_KEY`, `GOOGLE_API_KEY` (or `GEMINI_API_KEY`), `DEEPSEEK_API_KEY`, `GROQ_API_KEY`.

### Option 1: Run it as a Linux service (systemd)

For people who like their bots to survive a reboot without being asked nicely.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .          # or, if you're old school: pip install -r requirements.txt
python3 main.py           # quick test run; the slash commands should appear on your server
```

If that worked, let systemd babysit it. Save this as `/etc/systemd/system/cocobot.service` and adjust `User` and the paths:

```ini
[Unit]
Description=cocobot Discord bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=botuser
WorkingDirectory=/opt/cocobot
EnvironmentFile=/opt/cocobot/.env
ExecStart=/opt/cocobot/.venv/bin/python /opt/cocobot/main.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now cocobot
sudo systemctl status cocobot
journalctl -u cocobot -f     # logs, for when it inevitably isn't your fault
```

Upgrading from v3.x? Stop the old bot and copy your old `.env` over. If your old database was SQLite and you want to keep warnings and visa reminders, copy it to `data/cocobot.db`; the tables have the same names and columns. If you ran Postgres, export the `warning_entries` and `visa_reminders` tables first, set `DATABASE_PATH`, and remove the PostgreSQL `DATABASE_URL`. Startup refuses that URL while `DATABASE_PATH` is empty, so a deploy cannot replace the warning history with a blank SQLite file.

### Option 2: Run it via Docker

For people who prefer their dependencies in a box. No Postgres container, no Redis container, just the bot. Fill in `.env`, then:

```bash
docker compose up -d --build
docker compose logs -f     # watch it wait for a coconut to fall
docker compose down        # when you've had enough
```

The container runs as a non-root user, `./data` (SQLite) and `./logs` are mounted so they survive restarts, and Docker's logs are rotated so your disk doesn't slowly fill up with coconut wisdom. Each run also writes `logs/YYYY-MM-DD_HH-MM-SS_<6 hex characters>.log`: plain text, with the process, the thread, and the source location. Files in `logs/` keep warnings and errors only. INFO stays on the console. `logs/bot.log` is still the rotating log.

## Settings

| Variable | Required? | Purpose |
| --- | --- | --- |
| `DISCORD_TOKEN` (alias `DISCORD_BOT_TOKEN`) | **Required** | Bot token. |
| `DISCORD_GUILD_ID` (alias `DISCORD_SERVER_ID`) | **Required** | Server where slash commands show up immediately. |
| `WEATHERAPI_API_KEY` | Optional | /weather |
| `LOCALTIME_API_KEY` | Optional | /time |
| `CURRENCYAPI_API_KEY` | Optional | /exchangerate |
| `ACQIN_API_KEY` | Optional | /pollution |
| `GOOGLE_API_KEY` (alias `GEMINI_API_KEY`), `GOOGLE_MODEL` | Optional | /translate, /transliterate |
| `SUMMARY_PROVIDER`, `DEEPSEEK_*`, `GROQ_*` | Optional | /summarize provider and keys |
| `WARNED_ROLE_ID` | Optional | Role given to warned members |
| `DATABASE_PATH`, `CACHE_ENABLED`, `CACHE_BYPASS_PRIVILEGED`, `LOG_LEVEL`, `API_TIMEOUT`, `LLM_PROVIDER` | Optional | Framework settings. `/weather`, `/time`, `/exchangerate`, and `/pollution` cache results for 10 minutes. |

## Project layout

| Path | What it is |
| --- | --- |
| `core/` | Framework engine: config, logging, bot class, SQLite, SQLite cache, REST client, LLM adapters. Usually leave it alone. |
| `bot/cogs/` | One file per feature: weather, time, exchangerate, pollution, translate, transliterate, learn, summarize, warn, events, leave, hello. A file whose name starts with `_` is not loaded. |
| `data/` | Runtime SQLite database, `data/cocobot.db`. The folder is in Git. The database file is not. |
| `AGENTS.md`, `CONTRIBUTING.md`, `CHANGELOG.md` | Agent guide, contribution rules, and the Conventional Commit release history. |
| `bot/services/` | External APIs (WeatherAPI, ipgeolocation, currencyapi, WAQI) and the AI helper. |
| `bot/db/` | `schema.sql` and SQLite queries for warnings and visa reminders. |
| `bot/prompts/` | AI prompts for translate, transliterate and summarize. |
| `bot/assets/data/` | Thai word list (`thai-words.json`). |
| `bot/utils/` | Locations, permissions, text helpers, time formatting. |
| `docs/` | Empty on purpose. Reserved for documentation. |
| `make test` | Runs the tests. |

Every file starts with a short guide explaining what it does and what you must or can change.

Docs: https://docs.yanawa.io/cocostarter

## v4.0.0 compared with GitLab

Checked against [thailand-discord/bots/cocobot](https://gitlab.com/thailand-discord/bots/cocobot/) `main` at `02cef53` (tag `v3.9.0` is `6e4b01e`; `main` also has the later leave-toggle and translate-embed commits).

### Still here

- Slash commands: `/weather`, `/time`, `/exchangerate`, `/pollution`, `/translate`, `/transliterate`, `/learn`, `/summarize`, `/warn`, `/unwarn`, `/hello`, `/simulate-leave`.
- Listeners from the old `bot.py`: the `#visa` reminder, the tate GIF, the @Nal image, the bare `@cocobot` info card, and member leave lines. The card reports **v4.0.0**. Fun leave lines stay off unless `LEAVE_PUBLIC_ANNOUNCEMENTS=true`. The professional line goes to `LEAVE_LOG_CHANNEL_ID`.
- API results for weather, time, exchange rates, and pollution are cached for 10 minutes. Server owners, admins, and moderators still skip that cache.
- `/warn` and `/unwarn` stay staff-only. The third warning still kicks.

### How cogs load

Startup loads every `bot/cogs/*.py` file. A name that starts with `_` is ignored, including `__init__.py`. Rename a cog to `_name.py` to keep it on disk without loading it. The GitLab bot loaded a fixed `INITIAL_EXTENSIONS` list in `bot.py`. `/hello` comes from `bot/cogs/hello.py`.

### Not in this tree

The GitLab bot still has these. v4.0.0 does not ship them:

- `cogs/admin.py`: the empty admin cog.
- Postgres, Redis, SQLAlchemy, and the `DATABASE_URL` / `REDIS_URL` / `CACHE_TTL` settings. The database is `DATABASE_PATH` (default `data/cocobot.db`).
- Per-command `TRANSLATE_*` and `TRANSLITERATE_*` provider variables from v3.7.0. Translate and transliterate use `GOOGLE_API_KEY` (`GEMINI_API_KEY` still works). Summarize still uses `SUMMARY_PROVIDER`.

### Added in v4.0.0

- `core/` and `bot/` from the cocostarter layout. One SQLite file via `aiosqlite`. REST calls go through `httpx`.
- Environment aliases: `DISCORD_TOKEN` or `DISCORD_BOT_TOKEN`, `DISCORD_GUILD_ID` or `DISCORD_SERVER_ID`, `GOOGLE_API_KEY` or `GEMINI_API_KEY`.
- `pip install .` and the `cocobot` command. Python 3.10 through 3.15.
- Docker runs the bot only. `./data` and `./logs` are mounted. There is no Postgres container and no Redis container.
- Each run creates `logs/YYYY-MM-DD_HH-MM-SS_<6 hex characters>.log`. That file is plain text and records the start time, process, interpreter, and source location. `logs/` stores warnings and errors only. `logs/bot.log` still rotates.
- An optional custom LLM through `LLM_PROVIDER`, `CUSTOM_LLM_BASE_URL`, `CUSTOM_LLM_API_KEY`, and `CUSTOM_LLM_MODEL`.

## License

MIT License - Copyright (c) 2024-2027 Kolja Nolte
