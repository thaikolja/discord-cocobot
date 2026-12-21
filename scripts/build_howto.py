#!/usr/bin/env python3
"""Build the cocobot how-to and a static site you can upload with Wrangler.

Stdlib only. CI runs this as the last stage. Run it locally with:

    python3 scripts/build_howto.py

The upload folder is docs. Publish it yourself with:

    npx wrangler pages deploy docs --project-name cocobot
"""

from __future__ import annotations

import ast
import html
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "how-to"
SITE = ROOT / "docs"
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


def escape(text: str) -> str:
    """Escape text that will be placed in HTML."""
    return html.escape(text, quote=True)


def rewrite_href(href: str) -> str:
    """Point markdown links at the generated HTML pages."""
    if href.startswith(("http://", "https://", "mailto:", "#")):
        return href
    path, sep, anchor = href.partition("#")
    if path.endswith(".md"):
        path = path[:-3] + ".html"
    if sep:
        return path + "#" + anchor
    return path


def inline(text: str) -> str:
    """Render inline code, links, and bold."""
    parts: list[str] = []
    index = 0
    while index < len(text):
        if text.startswith("`", index):
            end = text.find("`", index + 1)
            if end != -1:
                parts.append(f"<code>{escape(text[index + 1 : end])}</code>")
                index = end + 1
                continue
        if text.startswith("**", index):
            end = text.find("**", index + 2)
            if end != -1:
                parts.append(f"<strong>{inline(text[index + 2 : end])}</strong>")
                index = end + 2
                continue
        if text.startswith("[", index):
            match = re.match(r"\[([^\]]+)\]\(([^)]+)\)", text[index:])
            if match:
                label = inline(match.group(1))
                href = escape(rewrite_href(match.group(2)))
                parts.append(f'<a href="{href}">{label}</a>')
                index += match.end()
                continue
        parts.append(escape(text[index]))
        index += 1
    return "".join(parts)


def table_cells(row: str) -> list[str]:
    """Split one markdown table row into cells."""
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def is_table_rule(cells: list[str]) -> bool:
    """True for a | --- | --- | separator row."""
    if not cells:
        return False
    return all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def render_table(rows: list[str]) -> str:
    """Render a markdown table."""
    header: list[str] | None = None
    body: list[list[str]] = []
    for row in rows:
        cells = table_cells(row)
        if is_table_rule(cells):
            continue
        if header is None:
            header = cells
        else:
            body.append(cells)
    if header is None:
        return ""
    head = "".join(f"<th>{inline(cell)}</th>" for cell in header)
    rendered = []
    for cells in body:
        rendered.append("".join(f"<td>{inline(cell)}</td>" for cell in cells))
    body_html = ""
    if rendered:
        body_html = (
            "<tbody>" + "".join(f"<tr>{row}</tr>" for row in rendered) + "</tbody>"
        )
    return f"<table><thead><tr>{head}</tr></thead>{body_html}</table>"


def render_markdown(text: str) -> tuple[str, str]:
    """Turn one how-to page into a title and an HTML fragment."""
    lines = text.splitlines()
    title = "cocobot"
    blocks: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if line.startswith("```"):
            code: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                code.append(lines[index])
                index += 1
            index += 1
            blocks.append(f"<pre><code>{escape(chr(10).join(code))}</code></pre>")
            continue
        if line.startswith("#"):
            level = min(len(line) - len(line.lstrip("#")), 6)
            content = line[level:].strip()
            if level == 1:
                title = content
            blocks.append(f"<h{level}>{inline(content)}</h{level}>")
            index += 1
            continue
        if line.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].startswith("|"):
                rows.append(lines[index])
                index += 1
            blocks.append(render_table(rows))
            continue
        if line.startswith("- "):
            items = []
            while index < len(lines) and lines[index].startswith("- "):
                items.append(f"<li>{inline(lines[index][2:])}</li>")
                index += 1
            blocks.append("<ul>" + "".join(items) + "</ul>")
            continue
        if re.match(r"\d+\. ", line):
            items = []
            while index < len(lines) and re.match(r"\d+\. ", lines[index]):
                item = re.sub(r"^\d+\. ", "", lines[index])
                items.append(f"<li>{inline(item)}</li>")
                index += 1
            blocks.append("<ol>" + "".join(items) + "</ol>")
            continue
        paragraph = [line.strip()]
        index += 1
        while (
            index < len(lines)
            and lines[index].strip()
            and not lines[index].startswith(("#", "|", "-", "```"))
            and not re.match(r"\d+\. ", lines[index])
        ):
            paragraph.append(lines[index].strip())
            index += 1
        blocks.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return title, "\n".join(blocks)


SITE_CSS = """
:root {
  color-scheme: light;
  --bg: #f4f1ea;
  --paper: #fffcf7;
  --ink: #1c1915;
  --muted: #5e584e;
  --line: #e2dbd0;
  --accent: #1f7a45;
  --code: #efeae2;
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    --bg: #161410;
    --paper: #211e19;
    --ink: #f3efe6;
    --muted: #b7b0a4;
    --line: #3a342c;
    --accent: #7dcea0;
    --code: #2a261f;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font: 17px/1.55 "Iowan Old Style", Palatino, Georgia, serif;
  color: var(--ink);
  background: var(--bg);
}
a { color: var(--accent); }
.skip {
  position: absolute;
  left: -999px;
}
.skip:focus { left: 1rem; top: 1rem; background: var(--paper); padding: 0.4rem; }
.top {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: baseline;
  padding: 1rem 1.5rem;
  border-bottom: 1px solid var(--line);
  background: var(--paper);
}
.brand { font-weight: 700; text-decoration: none; letter-spacing: 0.01em; }
.tag { color: var(--muted); font-size: 0.9rem; }
.layout { display: flex; align-items: flex-start; }
nav {
  width: 16rem;
  flex: none;
  position: sticky;
  top: 0;
  max-height: 100vh;
  overflow: auto;
  padding: 1rem 1rem 2rem;
  border-right: 1px solid var(--line);
}
nav a {
  display: block;
  text-decoration: none;
  padding: 0.15rem 0;
}
nav a[aria-current="page"] { font-weight: 700; }
.nav-label {
  margin: 1rem 0 0.25rem;
  color: var(--muted);
  font: 0.75rem/1.2 ui-sans-serif, system-ui, sans-serif;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
main {
  flex: 1;
  min-width: 0;
  max-width: 44rem;
  margin: 0 auto;
  padding: 2rem 1.5rem 4rem;
}
h1, h2, h3 { line-height: 1.2; }
pre, code {
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  font-size: 0.92em;
}
code { background: var(--code); padding: 0.1em 0.3em; border-radius: 0.2em; }
pre { background: var(--code); padding: 1rem; overflow: auto; }
pre code { padding: 0; background: transparent; }
table { border-collapse: collapse; width: 100%; font-size: 0.95rem; }
th, td { border: 1px solid var(--line); padding: 0.4rem 0.55rem; text-align: left; vertical-align: top; }
th { background: var(--code); }
@media (max-width: 800px) {
  .layout { display: block; }
  nav { width: auto; position: static; max-height: none; border-right: 0; border-bottom: 1px solid var(--line); }
}
"""


def nav_html(
    nav: list[tuple[str, list[tuple[str, str]]]],
    current: str,
    prefix: str,
) -> str:
    """Render the sidebar. current is a path relative to docs."""
    parts = []
    home = ' aria-current="page"' if current == "index.html" else ""
    parts.append(f'<a href="{escape(prefix + "index.html")}"{home}>Overview</a>')
    for label, items in nav:
        parts.append(f'<p class="nav-label">{escape(label)}</p>')
        for title, href in items:
            mark = ' aria-current="page"' if href == current else ""
            parts.append(f'<a href="{escape(prefix + href)}"{mark}>{escape(title)}</a>')
    return "\n".join(parts)


def html_page(title: str, body: str, sidebar: str, prefix: str) -> str:
    """Wrap one page in the site chrome."""
    heading = "cocobot" if title == "cocobot" else f"{title} · cocobot"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(heading)}</title>
<link rel="stylesheet" href="{escape(prefix)}assets/site.css">
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="top">
  <a class="brand" href="{escape(prefix)}index.html">cocobot</a>
  <span class="tag">Thailand Discord</span>
</header>
<div class="layout">
<nav>{sidebar}</nav>
<main id="content">
{body}
</main>
</div>
</body>
</html>
"""


def favicon_ico() -> bytes:
    """A 16x16 green icon so browsers do not request a missing favicon.ico."""
    size = 16
    # ICO stores pixels bottom-up, BGRA.
    pixels = bytes((0x45, 0x7A, 0x1F, 0xFF)) * (size * size)
    mask_row = ((size + 31) // 32) * 4
    mask = bytes(mask_row * size)
    dib = struct.pack(
        "<IIIHHIIIIII",
        40,
        size,
        size * 2,
        1,
        32,
        0,
        len(pixels) + len(mask),
        0,
        0,
        0,
        0,
    )
    image = dib + pixels + mask
    entry = struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(image), 22)
    return struct.pack("<HHH", 0, 1, 1) + entry + image


def publish_site(nav: list[tuple[str, list[tuple[str, str]]]]) -> None:
    """Write the static site into docs/, leaving docs/how-to in place."""
    SITE.mkdir(parents=True, exist_ok=True)
    # HTML output shares docs/ with the markdown. Do not delete how-to.
    for name in ("assets", "commands", "running", "server", "project", "site"):
        path = SITE / name
        if path.is_dir():
            shutil.rmtree(path)
    for name in ("index.html", "favicon.ico"):
        path = SITE / name
        if path.is_file():
            path.unlink()
    (SITE / "assets").mkdir(parents=True)
    (SITE / "assets" / "site.css").write_text(SITE_CSS.strip() + "\n", encoding="utf-8")
    (SITE / "favicon.ico").write_bytes(favicon_ico())
    for source in sorted(OUT.rglob("*.md")):
        relative = source.relative_to(OUT)
        target = relative.with_suffix(".html")
        prefix = "../" * (len(target.parts) - 1)
        title, body = render_markdown(source.read_text(encoding="utf-8"))
        sidebar = nav_html(nav, target.as_posix(), prefix)
        page = html_page(title, body, sidebar, prefix)
        destination = SITE / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(page, encoding="utf-8")
    check_site_links()


def check_site_links() -> None:
    """Fail the build when a page links to a file that was not written."""
    missing = []
    for page in SITE.rglob("*.html"):
        for href in re.findall(r'href="([^"]+)"', page.read_text(encoding="utf-8")):
            if href.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = href.split("#", 1)[0]
            if not path:
                continue
            if not (page.parent / path).resolve().is_file():
                missing.append(f"{page.relative_to(SITE)} -> {href}")
    if missing:
        raise SystemExit("Broken site links:\n" + "\n".join(missing))


def build() -> None:
    """Replace docs/how-to and the static pages in docs/ with a fresh scan."""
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
`bot/cogs/leave.py` posts the professional line on every human leave. The fun
line is posted in the member's last text channel only when
`LEAVE_PUBLIC_ANNOUNCEMENTS` is `true`. `/simulate-leave` previews a fun line.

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
mounts `./data` and `./logs`. On start, the entrypoint gives those two folders
to `appuser` and then runs the bot as that user. There is no Postgres service.
Redis runs beside the bot at `redis://redis:6379/0` (from the host:
`redis://127.0.0.1:6380/0`). The containers restart unless you stop them.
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
4. **docs** is last. It runs this script, writes `docs/how-to`, and builds
   the static site in `docs/`.

If lint, test, or the main-branch deploy fails, the docs stage does not run.

Upload the site yourself:

```bash
npx wrangler pages deploy docs --project-name cocobot
```
""",
    )
    publish_site(
        [
            (
                "Running",
                [
                    ("Install", "running/install.html"),
                    ("Settings", "running/settings.html"),
                    ("Start on your machine", "running/start.html"),
                    ("Docker", "running/docker.html"),
                    ("Logs", "running/logs.html"),
                ],
            ),
            (
                "Commands",
                [
                    (f"/{item['name']}", f"commands/{item['name']}.html")
                    for item in commands
                ],
            ),
            (
                "On the server",
                [
                    ("Mention @cocobot", "server/mention.html"),
                    ("Visa reminder", "server/visa.html"),
                    ("The word tate", "server/tate.html"),
                    ("A mention of Nal", "server/nal.html"),
                    ("Online status", "server/status.html"),
                ],
            ),
            (
                "Inside the project",
                [
                    ("Cogs", "project/cogs.html"),
                    ("Database", "project/database.html"),
                    ("Prompts", "project/prompts.html"),
                    ("Services", "project/services.html"),
                    ("Pipeline", "project/pipeline.html"),
                ],
            ),
        ]
    )


if __name__ == "__main__":
    build()
    print(f"Wrote {OUT.relative_to(ROOT)}")
    print(f"Wrote {SITE.relative_to(ROOT)}")
