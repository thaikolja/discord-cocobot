#!/usr/bin/env python3
"""Build docs/how-to by reading the cocobot source tree.

Stdlib only. CI runs this as the last stage. Run it locally with:

    python3 scripts/build_howto.py
"""

from __future__ import annotations

import ast
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "how-to"
SKIP_DIRS = {
    ".git",
    ".idea",
    ".pytest_cache",
    ".venv",
    "__pycache__",
    "build",
    "data",
    "logs",
}

# Discord listeners described in bot/cogs/events.py. The page is written only
# when that file is still in the tree.
LISTENER_PAGES = (
    (
        "mention",
        "Mention @cocobot",
        "A message that is only a mention of the bot posts a green card titled "
        '"Cocobot at your service!" The card names @cocobot and the version. '
        "The same person does not get a second card for 2 seconds.",
        "Type `@cocobot` in a channel the bot can read. Enable Message Content Intent.",
    ),
    (
        "visa",
        "Visa reminder in #visa",
        "The first time a member writes the word visa in the channel named visa, "
        "cocobot posts a silent reminder to mention their nationality. The user id "
        "is stored in the visa_reminders table so it happens once.",
        "Write a message containing `visa` in #visa.",
    ),
    (
        "tate",
        "The word tate",
        "A message that contains the word tate gets the Bottom G GIF. Each member "
        "has a 3 minute cooldown. During the cooldown, cocobot says the Bottom G "
        "needs a break.",
        "Send a message that includes the word tate.",
    ),
    (
        "nal",
        "A mention of Nal",
        "A message that contains @Nal, or that mentions the user nal_9345, gets "
        "the Nal tribute image.",
        "Mention Nal in a channel the bot can read.",
    ),
    (
        "status",
        "Online status",
        "When cocobot connects, it sets the activity to "
        "Playing Waiting for a coconut to fall and logs each connected server.",
        "Start the bot and look at its profile on Discord.",
    ),
)


def rel(path: Path) -> str:
    """Return a path relative to the project root, with forward slashes."""
    return path.relative_to(ROOT).as_posix()


def write(path: Path, text: str) -> None:
    """Write one markdown page with a trailing newline."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def top_folders() -> list[str]:
    """List project folders, skipping caches and build output."""
    names = []
    for path in sorted(ROOT.iterdir()):
        if not path.is_dir() or path.name in SKIP_DIRS or path.name.startswith("."):
            continue
        # pip writes this next to the source. It is not part of the project.
        if path.name.endswith(".egg-info"):
            continue
        names.append(path.name)
    return names


def python_files(folder: Path) -> list[Path]:
    """List .py files in one folder, skipping caches."""
    if not folder.is_dir():
        return []
    return sorted(
        path
        for path in folder.glob("*.py")
        if path.name != "__init__.py" and "__pycache__" not in path.parts
    )


def decorator_call(node: ast.AST, attr: str) -> ast.Call | None:
    """Return a decorator call such as app_commands.command(...)."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Attribute) and func.attr == attr:
        return node
    return None


def keyword(call: ast.Call, name: str) -> str | None:
    """Read a string keyword from a decorator call."""
    for item in call.keywords:
        if item.arg == name and isinstance(item.value, ast.Constant):
            if isinstance(item.value.value, str):
                return item.value.value
    return None


def keyword_map(call: ast.Call) -> dict[str, str]:
    """Read string keywords from describe() or rename()."""
    found: dict[str, str] = {}
    for item in call.keywords:
        if item.arg and isinstance(item.value, ast.Constant):
            if isinstance(item.value.value, str):
                found[item.arg] = item.value.value
    return found


def literal(node: ast.AST) -> str | None:
    """Render a simple default value. None means the option is optional."""
    if isinstance(node, ast.Constant):
        if node.value is None:
            return None
        # Show the value a person types, without Python quotes.
        if isinstance(node.value, str):
            return node.value
        return repr(node.value)
    if isinstance(node, ast.Name) and node.id == "None":
        return None
    return "set"


def choice_labels(call: ast.Call) -> dict[str, list[str]]:
    """Read app_commands.choices(...) into parameter name -> labels."""
    found: dict[str, list[str]] = {}
    for item in call.keywords:
        if not item.arg or not isinstance(item.value, ast.List):
            continue
        labels = []
        for element in item.value.elts:
            if not isinstance(element, ast.Call):
                continue
            label = keyword(element, "name")
            value = keyword(element, "value")
            if label and value:
                labels.append(f"{label} (`{value}`)")
            elif label:
                labels.append(label)
        if labels:
            found[item.arg] = labels
    return found


def command_functions(tree: ast.AST) -> list[ast.AsyncFunctionDef]:
    """Return slash-command handlers, including methods on cog classes."""
    found: list[ast.AsyncFunctionDef] = []
    for node in tree.body:
        if isinstance(node, ast.AsyncFunctionDef):
            found.append(node)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.AsyncFunctionDef):
                    found.append(item)
    return found


def project_version() -> str:
    """Read the version string from pyproject.toml."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if match:
        return match.group(1)
    return "unknown"


def slash_commands() -> list[dict[str, object]]:
    """Read slash commands from bot/cogs, skipping files that start with _."""
    folder = ROOT / "bot" / "cogs"
    found = []
    for path in python_files(folder):
        if path.name.startswith("_"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in command_functions(tree):
            command = None
            described: dict[str, str] = {}
            renamed: dict[str, str] = {}
            choices: dict[str, list[str]] = {}
            staff = False
            guild_only = False
            for deco in node.decorator_list:
                command_call = decorator_call(deco, "command")
                if command_call is not None:
                    command = command_call
                describe_call = decorator_call(deco, "describe")
                if describe_call is not None:
                    described.update(keyword_map(describe_call))
                rename_call = decorator_call(deco, "rename")
                if rename_call is not None:
                    renamed.update(keyword_map(rename_call))
                choices_call = decorator_call(deco, "choices")
                if choices_call is not None:
                    choices.update(choice_labels(choices_call))
                if decorator_call(deco, "default_permissions") is not None:
                    staff = True
                if decorator_call(deco, "guild_only") is not None:
                    guild_only = True
            if command is None:
                continue
            options = []
            args = node.args
            defaults = list(args.defaults)
            pad = len(args.args) - len(defaults)
            for index, arg in enumerate(args.args):
                if arg.arg in {"self", "interaction"}:
                    continue
                default = None
                optional = False
                default_index = index - pad
                help_text = described.get(arg.arg, "")
                if default_index >= 0:
                    # A default of None still counts as required when the
                    # Discord description says so. /warn rejects a missing user.
                    optional = not help_text.lower().startswith("required")
                    default = literal(defaults[default_index])
                options.append(
                    {
                        "name": renamed.get(arg.arg, arg.arg),
                        "help": described.get(arg.arg, ""),
                        "default": default,
                        "optional": optional,
                        "choices": choices.get(arg.arg, []),
                    }
                )
            found.append(
                {
                    "name": keyword(command, "name") or node.name,
                    "description": keyword(command, "description") or "",
                    "source": rel(path),
                    "staff": staff,
                    "guild_only": guild_only,
                    "options": options,
                }
            )
    return sorted(found, key=lambda item: str(item["name"]))


def config_keys() -> list[tuple[str, str]]:
    """Read setting names from core/config.py."""
    text = (ROOT / "core" / "config.py").read_text(encoding="utf-8")
    keys: list[tuple[str, str]] = []
    seen: set[str] = set()
    patterns = (
        (r"_get_alias\(\s*\"([A-Z0-9_]+)\"\s*,\s*\"([A-Z0-9_]+)\"", "alias"),
        (r"_get_(?:str|int|bool|float)\(\s*\"([A-Z0-9_]+)\"", "direct"),
    )
    for pattern, kind in patterns:
        for match in re.finditer(pattern, text):
            name = match.group(1)
            if name in seen:
                continue
            seen.add(name)
            if kind == "alias":
                keys.append((name, f"alias {match.group(2)}"))
            else:
                keys.append((name, "direct"))
    return keys


def sql_tables() -> list[str]:
    """Read CREATE TABLE names from bot/db/schema.sql."""
    schema = ROOT / "bot" / "db" / "schema.sql"
    if not schema.is_file():
        return []
    return re.findall(
        r"CREATE TABLE IF NOT EXISTS (\w+)\s*\(",
        schema.read_text(encoding="utf-8"),
    )


def prompt_files() -> list[str]:
    """List prompt files, including templates whose names start with _."""
    folder = ROOT / "bot" / "prompts"
    if not folder.is_dir():
        return []
    return [path.name for path in sorted(folder.glob("*.txt"))]


def cog_files() -> tuple[list[str], list[str]]:
    """Split cog files into loaded names and underscore names."""
    folder = ROOT / "bot" / "cogs"
    loaded = []
    skipped = []
    for path in python_files(folder):
        if path.name.startswith("_"):
            skipped.append(path.name)
        else:
            loaded.append(path.name)
    return loaded, skipped


def service_files() -> list[str]:
    """List service modules."""
    return [path.name for path in python_files(ROOT / "bot" / "services")]


def command_page(command: dict[str, object]) -> str:
    """Write one how-to page for a slash command."""
    name = str(command["name"])
    lines = [
        f"# /{name}",
        "",
        str(command["description"]) or "Slash command registered by cocobot.",
        "",
        f"Defined in `{command['source']}`.",
        "",
        "## How to use it",
        "",
        f"In Discord, type `/{name}`.",
        "",
    ]
    if command["staff"]:
        lines.append(
            "Discord shows this command to members with the Moderate Members "
            "permission. cocobot still checks that the caller is staff before it acts."
        )
        lines.append("")
    if command["guild_only"]:
        lines.append(
            "This command works in a server. It does not work in direct messages."
        )
        lines.append("")
    options = command["options"]
    assert isinstance(options, list)
    if options:
        lines.extend(
            [
                "## Options",
                "",
                "| Option | Required | Default | What to enter |",
                "| --- | --- | --- | --- |",
            ]
        )
        for option in options:
            assert isinstance(option, dict)
            required = "no" if option["optional"] else "yes"
            default = option["default"] if option["default"] is not None else ""
            lines.append(
                f"| `{option['name']}` | {required} | {default} | {option['help']} |"
            )
        lines.append("")
        for option in options:
            assert isinstance(option, dict)
            labels = option["choices"]
            assert isinstance(labels, list)
            if labels:
                joined = ", ".join(str(label) for label in labels)
                lines.append(f"Choices for `{option['name']}`: {joined}.")
                lines.append("")
    else:
        lines.append("This command takes no options.")
        lines.append("")
    return "\n".join(lines)


def build() -> None:
    """Replace docs/how-to with a fresh scan of the tree."""
    if OUT.exists():
        shutil.rmtree(OUT)
    commands = slash_commands()
    loaded, skipped = cog_files()
    keys = config_keys()
    tables = sql_tables()
    prompts = prompt_files()
    services = service_files()
    folders = top_folders()
    version = project_version()

    command_links = "\n".join(
        f"- [/{item['name']}](commands/{item['name']}.md)" for item in commands
    )
    key_rows = "\n".join(f"| `{name}` | {kind} |" for name, kind in keys)
    write(
        OUT / "index.md",
        f"""
# cocobot

cocobot is the Discord bot for the Thailand Discord server. These pages are
generated from the source tree by `scripts/build_howto.py`.

Version {version}, read from `pyproject.toml`. Folders at the project root:
{", ".join(f"`{name}`" for name in folders)}.

## Categories

### Running

- [Install](running/install.md)
- [Settings](running/settings.md)
- [Start on your machine](running/start.md)
- [Docker](running/docker.md)
- [Logs](running/logs.md)

### Commands

{command_links}

### On the server

- [Mention @cocobot](server/mention.md)
- [Visa reminder](server/visa.md)
- [The word tate](server/tate.md)
- [A mention of Nal](server/nal.md)
- [Online status](server/status.md)

### Inside the project

- [Cogs](project/cogs.md)
- [Database](project/database.md)
- [Prompts](project/prompts.md)
- [Services](project/services.md)
- [Pipeline](project/pipeline.md)
""",
    )

    write(
        OUT / "running" / "install.md",
        """
# Install cocobot

Python 3.10 or newer is required. The package metadata says 3.10 through 3.15.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

`pip install -e .` installs discord.py, python-dotenv, aiosqlite, httpx,
google-genai, and openai, and adds the `cocobot` command.

`pip install -e ".[dev]"` also installs ruff and flake8.
""",
    )
    write(
        OUT / "running" / "settings.md",
        f"""
# Settings

Copy the template and fill in the two required values.

```bash
cp .env.example .env
```

`DISCORD_TOKEN` is the bot token. `DISCORD_BOT_TOKEN` is accepted as an alias.
`DISCORD_GUILD_ID` is the server id. `DISCORD_SERVER_ID` is accepted as an alias.

In the Discord Developer Portal, enable Message Content Intent and Server
Members Intent. Without Message Content Intent, the visa reminder, the
@cocobot card, the tate GIF, and the Nal image do not run.

Names read from `core/config.py`:

| Name | How it is read |
| --- | --- |
{key_rows}

`LEAVE_PUBLIC_ANNOUNCEMENTS` and `LEAVE_LOG_CHANNEL_ID` are read by config.
This tree has no `bot/cogs/leave.py`, so nothing posts a leave line yet.

Weather, time, exchange rates, and pollution cache results for 10 minutes.
`CACHE_BYPASS_PRIVILEGED` lets owners, admins, and moderators skip that cache.
""",
    )
    write(
        OUT / "running" / "start.md",
        """
# Start cocobot on your machine

From the project folder, with the virtualenv active:

```bash
cocobot
```

The same entry point is `python3 main.py`. The process loads `.env`, opens
SQLite, loads every cog whose file name does not start with `_`, and syncs
slash commands to `DISCORD_GUILD_ID`.

Stop it with Ctrl+C. A `SIGTERM` from Docker or systemd also shuts it down.
""",
    )
    write(
        OUT / "running" / "docker.md",
        """
# Run cocobot in Docker

`.env` must exist before the container starts.

```bash
docker compose up -d --build
docker compose logs -f
docker compose down
```

`docker-compose.yml` builds the image from `Dockerfile`, loads `.env`, and
mounts `./data` and `./logs`. There is no Postgres service and no Redis
service. The container restarts unless you stop it.
""",
    )
    write(
        OUT / "running" / "logs.md",
        """
# Logs

The console shows INFO and above. INFO lines are gray. A successful start
prints one large banner.

`logs/` is different. Both files there keep warnings and errors only.

- `logs/bot.log` rotates at 5 MB and keeps 3 backups.
- Each run also creates `logs/YYYY-MM-DD_HH-MM-SS_<6 hex characters>.log`.
  The header records the start time, the process id, the Python version,
  and `minimum_level: WARNING`.

Tokens and API keys are replaced with `***` if they appear in a log line.
""",
    )

    for command in commands:
        write(OUT / "commands" / f"{command['name']}.md", command_page(command))

    events = ROOT / "bot" / "cogs" / "events.py"
    for slug, title, body, how in LISTENER_PAGES:
        if not events.is_file():
            continue
        write(
            OUT / "server" / f"{slug}.md",
            f"""
# {title}

{body}

Source: `{rel(events)}`.

## How to see it

{how}
""",
        )

    skipped_line = ", ".join(f"`{name}`" for name in skipped) or "none"
    write(
        OUT / "project" / "cogs.md",
        f"""
# Cogs

`core/client.py` loads every `bot/cogs/*.py` file whose name does not start
with `_`. `__init__.py` is skipped the same way.

Loaded from this tree:

{chr(10).join(f"- `{name}`" for name in loaded)}

Present, not loaded: {skipped_line}.

Rename a cog to `_name.py` to keep the file without registering it.
""",
    )
    write(
        OUT / "project" / "database.md",
        f"""
# Database

cocobot stores state in one SQLite file. `DATABASE_PATH` defaults to
`data/cocobot.db`. `core/database.py` applies `bot/db/schema.sql` on startup.

Tables found in the schema:

{chr(10).join(f"- `{name}`" for name in tables)}

`bot/db/warnings.py` counts active warnings. The third warning kicks the member.
`bot/db/visa.py` remembers who already got the visa reminder.
""",
    )
    write(
        OUT / "project" / "prompts.md",
        f"""
# Prompts

AI commands read text files from `bot/prompts/`. Lines that start with `#`
are a guide and are not sent to the model. `load_prompt()` in
`bot/utils/example_helpers.py` does that strip.

Files found:

{chr(10).join(f"- `{name}`" for name in prompts)}

`/translate` uses `translate.txt`. `/transliterate` uses `transliterate.txt`.
`/summarize` uses `summarize.txt`. A name that starts with `_` is a template.
""",
    )
    write(
        OUT / "project" / "services.md",
        f"""
# Services

HTTP calls for the slash commands live in `bot/services/`. The cog asks the
service, then the service calls the public API.

Modules found:

{chr(10).join(f"- `{name}`" for name in services)}

`/weather` needs `WEATHERAPI_API_KEY`. `/time` needs `LOCALTIME_API_KEY`.
`/exchangerate` needs `CURRENCYAPI_API_KEY`. `/pollution` needs `ACQIN_API_KEY`.
`/translate` and `/transliterate` need `GOOGLE_API_KEY` (`GEMINI_API_KEY` still
works). `/summarize` uses `SUMMARY_PROVIDER` (deepseek, gemini, or groq).
""",
    )
    write(
        OUT / "project" / "pipeline.md",
        """
# Pipeline

`.gitlab-ci.yml` runs four stages.

1. **lint** checks formatting with `ruff format --check` and `ruff check`.
2. **test** installs the package and runs `pytest tests`.
3. **deploy** runs on `main` only, after lint and test pass. It SSHs to
   `$SSH_HOST` as `$SSH_USER` with `$SSH_PRIVATE_KEY` and runs
   `$REMOTE_SCRIPT_PATH`.
4. **docs** is last. It runs this script and publishes `docs/how-to`.

If lint, test, or the main-branch deploy fails, the docs stage does not run.
""",
    )


if __name__ == "__main__":
    build()
    print(f"Wrote {OUT.relative_to(ROOT)}")
