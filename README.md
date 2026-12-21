# 🥥 cocobot

![GitLab Release](https://img.shields.io/gitlab/v/release/thailand-discord%2Fbots%2Fcocobot?style=round&label=version&color=%23d87630&link=https%3A%2F%2Fgitlab.com%2Fthailand-discord%2Fbots%2Fcocobot/-/releases) [![pipeline status](https://gitlab.com/thailand-discord/bots/cocobot/badges/main/pipeline.svg)](https://gitlab.com/thailand-discord/bots/cocobot/-/commits/main) ![GitLab License](https://img.shields.io/gitlab/license/thailand-discord%2Fbots%2Fcocobot?style=round) [![Python Version](https://img.shields.io/badge/Python-3.15%2B-blue.svg)](https://www.python.org/downloads/)

The **[Thailand Discord's coconut-powered bot](https://gitlab.com/thailand-discord/bots/cocobot/)**, on the [cocostarter](https://docs.kolja-nolte.com/cocostarter/) framework. **v4.0.0** replaces [v3.9.0](https://gitlab.com/thailand-discord/bots/cocobot/-/tags/v3.9.0). The slash commands, visa reminder, `tate` GIF, warning system, etc., and leave lines are still here. State lives in `data/cocobot.db`. Built for the **Thailand Discord** server.

Full documentation: **https://docs.kolja-nolte.com/cocostarter**

**Works on Python 3.10 through 3.15.** The Docker image is Python 3.12. GitLab CI tests on Python 3.15.

> [!CAUTION]
>
> **To reiterate:** This Discord bot is based on [cocostarter](https://docs.kolja-nolte.com/cocostarter/), an opinionated Python framework for building Discord bots "my way". This repository is built on cocostarter, but everything else is tailored to the Thailand Discord server. Cloning this repository won't work out of the box; you'll need to adjust it to *your* server.

## What It Does

**Note:** Arguments in square brackets are optional.

| Command | What happens |
| --- | --- |
| /weather [location] [units] | Current weather embed with a °C/°F toggle button. Location defaults to the channel's city, else Bangkok. |
| /time [location] | Local time in a city or country (default Bangkok). |
| /exchangerate [from_currency] [to_currency] [amount] | Currency conversion (default 1 USD to THB). |
| /pollution [city] | AQI with a color and an uncalled-for coconut comment. |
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

Embed replies use Discord's full panel width. Weather, translate, warnings, the info card, the *tate* GIF, and the *@Nal* tribute image do this. A command that already has a thumbnail keeps it.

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

### Option 2: Run it via Docker (recommended)

For people who prefer their dependencies in a box. No Postgres container. Redis runs beside the bot at `redis://redis:6379/0` (`redis://127.0.0.1:6380/0` from the host). Fill in `.env`, then:

```bash
docker compose up -d --build
docker compose logs -f     # watch it wait for a coconut to fall
docker compose down        # when you've had enough
```

The container starts as root only long enough to give `./data` and `./logs` to `appuser`, then the bot runs as that user. Those folders are mounted so the database and logs survive restarts, and Docker's logs are rotated so your disk doesn't slowly fill up with coconut wisdom. Each run also writes `logs/YYYY-MM-DD_HH-MM-SS_<6 hex characters>.log`: plain text, with the process, the thread, and the source location. Files in `logs/` keep warnings and errors only. INFO stays on the console. `logs/bot.log` is still the rotating log.

## Settings

| Variable | Required? | Purpose |
| --- | --- | --- |
| `DISCORD_TOKEN` (alias `DISCORD_BOT_TOKEN`) | **Required** | Bot token. |
| `DISCORD_GUILD_ID` (alias `DISCORD_SERVER_ID`) | **Required** | Server where slash commands show up immediately. |
| `WEATHERAPI_API_KEY` | Optional | /weather |
| `LOCALTIME_API_KEY` | Optional | /time |
| `CURRENCYAPI_API_KEY` | Optional | /exchangerate |
| `ACQIN_API_KEY` | Optional | /pollution |
| `GOOGLE_API_KEY` (alias `GEMINI_API_KEY`), `GOOGLE_MODEL` (alias `GEMINI_MODEL`) | Optional | /translate and /transliterate. Default model `gemini-3.1-flash`. |
| `SUMMARY_PROVIDER`, `DEEPSEEK_*`, `GROQ_*` | Optional | /summarize. Default provider `deepseek`. The model is `DEEPSEEK_MODEL`, `GROQ_MODEL`, or `GOOGLE_MODEL`, depending on the provider. |
| `WARNED_ROLE_ID` | Optional | Role given to warned members. Empty or `0` disables it. |
| `DATABASE_PATH` | Optional | SQLite file. Default `data/cocobot.db`. This wins over `DATABASE_URL`. A `sqlite:///` URL is used when the path is empty. A `postgres://` or `postgresql://` URL is refused in that case, and the error does not print the URL. |
| `LEAVE_PUBLIC_ANNOUNCEMENTS` | Optional | Fun leave line in the member's last text channel. Only the word `true` enables it. Default `false`. |
| `LEAVE_LOG_CHANNEL_ID` | Optional | Channel for the professional leave line. Default `1513856672966246410`. |
| `CACHE_ENABLED`, `REDIS_URL`, `CACHE_BYPASS_PRIVILEGED`, `LOG_LEVEL`, `API_TIMEOUT`, `LLM_PROVIDER` | Optional | Cache, logging, request timeout, and the optional custom LLM. Empty `REDIS_URL` keeps the SQLite cache. Docker sets `redis://redis:6379/0`. `/weather`, `/time`, `/exchangerate`, and `/pollution` cache results for 10 minutes. |

## Project Layout

| Path | What it is |
| --- | --- |
| `core/` | Framework engine: config, logging, bot class, SQLite, Redis or SQLite cache, REST client, LLM adapters. Usually leave it alone. |
| `bot/cogs/` | One file per feature: weather, time, exchangerate, pollution, translate, transliterate, learn, summarize, warn, events, leave, hello. A file whose name starts with `_` is not loaded. |
| `data/` | Runtime SQLite database, `data/cocobot.db`. The folder is in Git. The database file is not. |
| `AGENTS.md`, `CONTRIBUTING.md`, `CHANGELOG.md` | Agent guide, contribution rules, and the Conventional Commit release history. |
| `bot/services/` | External APIs (WeatherAPI, ipgeolocation, currencyapi, WAQI) and the AI helper. |
| `bot/db/` | `schema.sql` and SQLite queries for warnings and visa reminders. |
| `bot/prompts/` | AI prompts for translate, transliterate and summarize. |
| `bot/assets/data/` | Thai word list (`thai-words.json`) and leave lines (`messages.json`). |
| `bot/utils/` | Locations, permissions, text helpers, time formatting. |
| `docs/` | CI writes `docs/how-to` and the static site here. The folder is gitignored. |
| `make test` | Runs the tests with unittest. `pytest tests -q` is the suite used in CI. |

Every file starts with a short guide explaining what it does and what you must or can change.

Docs: https://docs.yanawa.io/cocostarter

## What Changed in v4.0.0

`v4.0.0` is this tree. It replaces`v3.9.0`.

### Still here

- Slash commands: `/weather`, `/time`, `/exchangerate`, `/pollution`, `/translate`, `/transliterate`, `/learn`, `/summarize`, `/warn`, `/unwarn`, `/hello`, `/simulate-leave`.
- Listeners: the `#visa` reminder, the tate GIF, the @Nal image, the bare `@cocobot` info card, and member leave lines. The card reports **v4.0.0**.
- Fun leave lines stay off unless `LEAVE_PUBLIC_ANNOUNCEMENTS` is the word `true`. The professional line goes to `LEAVE_LOG_CHANNEL_ID` (default `1513856672966246410`).
- API results for weather, time, exchange rates, and pollution are cached for 10 minutes. Server owners, admins, and moderators still skip that cache.
- `/warn` and `/unwarn` stay staff-only. The third warning still kicks. `/simulate-leave` is staff-only, guild-only, and removes nobody.

### How it runs

- Startup loads every `bot/cogs/*.py` file. A name that starts with `_` is ignored, including `__init__.py`. Rename a cog to `_name.py` to keep it on disk without loading it. `/hello` comes from `bot/cogs/hello.py`.
- State is one SQLite file via `aiosqlite`. `DATABASE_PATH` wins. A `sqlite:///` `DATABASE_URL` is accepted when the path is empty. A `postgres://` or `postgresql://` `DATABASE_URL` stops startup in that case, and the error does not include the URL. The deploy script exits before `docker compose down` when `.env` is in that state.
- REST calls go through `httpx`. Docker runs the bot and Redis. `./data` and `./logs` are mounted. The bot cache URL is `redis://redis:6379/0`.
- Translate and transliterate use `GOOGLE_API_KEY` (`GEMINI_API_KEY` and `GEMINI_MODEL` still work). Summarize uses `SUMMARY_PROVIDER` (default `deepseek`).
- Environment aliases: `DISCORD_TOKEN` or `DISCORD_BOT_TOKEN`, `DISCORD_GUILD_ID` or `DISCORD_SERVER_ID`.
- `pip install .` adds the `cocobot` command. Python 3.10 through 3.15. The image is Python 3.12. CI uses Python 3.15.
- Each run creates `logs/YYYY-MM-DD_HH-MM-SS_<6 hex characters>.log`. That file is plain text and records the process, the thread, and the source location. `logs/` stores warnings and errors only. `logs/bot.log` still rotates.
- An optional custom LLM through `LLM_PROVIDER`, `CUSTOM_LLM_BASE_URL`, `CUSTOM_LLM_API_KEY`, and `CUSTOM_LLM_MODEL`.

### Removed

- The empty `cogs/admin.py` cog, and the fixed `INITIAL_EXTENSIONS` list in `bot.py`.
- Postgres, SQLAlchemy, and `CACHE_TTL`. `REDIS_URL` is optional again: set it to use Redis; leave it empty to keep the SQLite cache.
- Per-command `TRANSLATE_*` and `TRANSLITERATE_*` provider variables.

## Authors and Contributors

1. [Kolja Nolte](https://www.kolja-nolte.com/) ([@thaikolja](https://gitlab.com/thaikolja)) (kolja.nolte@gmail.com) – Project lead and maintainer

2. [Ally Piechowski](https://piechowski.io) ([@grepsedawk](https://gitlab.com/grepsedawk)) – Contributor

## License

MIT License - Copyright (c) 2024-2027 Kolja Nolte

