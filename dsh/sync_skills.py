#!/usr/bin/env python3
"""Build the DeepSeek Harness (DSH) skill copies from .claude/skills.

The DSH copies are real, self-contained skill directories under dsh/skills/.
They keep the upstream content and data intact, while adapting Claude-specific
wording, tool names, slash commands and environment-variable discovery for DSH.

Usage:
    python dsh/sync_skills.py          # regenerate dsh/skills/
    python dsh/sync_skills.py --check  # verify dsh/skills/ is up to date
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / ".claude" / "skills"
DEST = ROOT / "dsh" / "skills"
SKILL_NAMES = (
    "ui-ux-pro-max",
    "brand",
    "design",
    "design-system",
    "banner-design",
    "slides",
    "ui-styling",
)

TEXT_EXTENSIONS = {
    ".md",
    ".py",
    ".cjs",
    ".js",
    ".mjs",
    ".json",
    ".csv",
    ".txt",
    ".yaml",
    ".yml",
    ".html",
    ".css",
    ".svg",
}

AUX_PATHS_OLD = """Script paths in this skill and its `references/` are relative to the directory that contains this SKILL.md, not to the project: `scripts/<file>` is this skill's own `scripts/` folder, and `../<skill>/scripts/<file>` is a sibling sub-skill installed alongside it. Build the full path from that directory (Claude Code reports it as the skill's base directory when the skill loads) and keep the working directory at the project root — the scripts read and write project files such as `docs/brand-guidelines.md`, `assets/design-tokens.json` or `src/` relative to it."""

AUX_PATHS_NEW = """Script and reference paths in this skill are relative to the directory that contains this SKILL.md, not to the project. DSH reports that directory as the skill's base directory when the skill loads. `scripts/<file>` refers to this skill's own scripts when present, `references/<file>` to its references, and `../<skill>/scripts/<file>` to a sibling skill installed alongside it. Resolve paths against the base directory and keep the working directory at the project root — the scripts read and write project files such as `docs/brand-guidelines.md`, `assets/design-tokens.json` or `src/` relative to it."""

DESIGN_SETUP_OLD = """## Prerequisites

**Python:** This skill uses Python scripts. On Windows, use `python` instead of `python3` (e.g., `python scripts/logo/search.py` instead of `python3 scripts/logo/search.py`).

Check if Python is installed:
```bash
python3 --version || python --version
```

## Setup

```bash
export GEMINI_API_KEY="your-key"  # https://aistudio.google.com/apikey
pip install google-genai pillow

# Optional MuAPI provider (no extra Python package required)
export MUAPI_API_KEY="your-key"

# Optional UberLLM provider (no extra Python package required)
export UBERLLM_API_KEY="your-key"  # https://uberllm.dev/signup
```

MuAPI uses the asynchronous model endpoint and prediction result API. See the
[MuAPI API reference](https://muapi.ai/docs/api-reference) for authentication
and the [nano-banana model contract](https://api.muapi.ai/api/v1/models/nano-banana)
or [nano-banana-pro model contract](https://api.muapi.ai/api/v1/models/nano-banana-pro)
for the current model-specific schemas. The logo generator supports both documented
model slugs and sends their shared required `prompt` plus optional `aspect_ratio`
fields; the Pro model also accepts an optional `resolution` field that this focused
logo workflow leaves at the provider default.

UberLLM uses the OpenAI-compatible `POST /v1/images/generations` route with
`response_format: b64_json`, so the image comes back in the answer and nothing
else is downloaded. The default model is `google/venice-nano-banana-2-lite`;
`--uberllm-model` takes any image model id from
`https://api.uberllm.dev/v1/models?type=image` (`GET /v1/models/<id>` shows the
aspect ratios each model accepts). Live prices: https://uberllm.dev/models.

> **Note for Windows:** Use `python` instead of `pip` where needed (e.g., `python -m pip install ...`).

"""

DESIGN_SETUP_NEW = """## Prerequisites

The search and brief tools need only Python 3 (standard library only). Node.js 18+ is required only for the JavaScript helpers used by sibling skills. The DSH installer renders `{{PYTHON}}` as the Python 3 command available on this machine (`python` on Windows, `python3` on macOS/Linux where available).

Check the interpreter:
```bash
{{PYTHON}} --version
```

## Setup

The search and brief tools work offline without API keys. Logo, CIP, and icon generation additionally need a provider key and, for Gemini, the optional `google-genai` and `pillow` packages.

**Persist keys in `~/.dsh/.env` (or `$DSH_HOME/.env` when `DSH_HOME` is set):**

```dotenv
GEMINI_API_KEY=your-key
# Optional providers
ATLASCLOUD_API_KEY=your-key
MUAPI_API_KEY=your-key
UBERLLM_API_KEY=your-key
```

The generators load `$DSH_HOME/.env`, `~/.dsh/.env`, and the skill's own `.env` automatically (legacy `~/.claude` locations still work). Variables set in the environment that launched DSH also work. Exporting a variable inside a single tool call does not persist to later calls, so use the `.env` file for keys that should survive.

Optional Gemini packages (ask the user before installing packages on their machine):

```bash
{{PYTHON}} -m pip install google-genai pillow
```

- Gemini key: https://aistudio.google.com/apikey
- UberLLM key: https://uberllm.dev/signup
- MuAPI, UberLLM, and Atlas Cloud use the Python standard library only (no extra package required).

MuAPI uses the asynchronous model endpoint and prediction result API. See the
[MuAPI API reference](https://muapi.ai/docs/api-reference) for authentication
and the [nano-banana model contract](https://api.muapi.ai/api/v1/models/nano-banana)
or [nano-banana-pro model contract](https://api.muapi.ai/api/v1/models/nano-banana-pro)
for the current model-specific schemas. The logo generator supports both documented
model slugs and sends their shared required `prompt` plus optional `aspect_ratio`
fields; the Pro model also accepts an optional `resolution` field that this focused
logo workflow leaves at the provider default.

UberLLM uses the OpenAI-compatible `POST /v1/images/generations` route with
`response_format: b64_json`, so the image comes back in the answer and nothing
else is downloaded. The default model is `google/venice-nano-banana-2-lite`;
`--uberllm-model` takes any image model id from
`https://api.uberllm.dev/v1/models?type=image` (`GET /v1/models/<id>` shows the
aspect ratios each model accepts). Live prices: https://uberllm.dev/models.

"""

DESIGN_SYSTEM_REF_OLD = """### Reference Implementation

Working example with all features:
```
assets/designs/slides/claudekit-pitch-251223.html
```

### Command

```bash
/slides create "10-slide investor pitch for ClaudeKit Marketing"
```

"""

DESIGN_SYSTEM_REF_NEW = """### Generating Slides

Generate a demo deck or render a deck from JSON with the bundled generator:

```bash
{{PYTHON}} scripts/generate-slide.py --demo --output slides-demo.html
{{PYTHON}} scripts/generate-slide.py --json slides.json --output slides.html
```

For a request-driven deck, invoke the `slides` skill with a request such as `/slides create a 10-slide investor pitch`.

"""

UIUX_PATHS_OLD = """Run these examples from the directory containing this SKILL.md. To keep your shell in the project, replace `scripts/search.py` with its quoted absolute path inside the installed skill. When saving results with `--persist` or `--output-dir`, pass the absolute project output directory."""

UIUX_PATHS_NEW = """DSH reports this skill's base directory when it loads. Run the examples from the project root and replace `scripts/search.py` with the quoted absolute path inside the installed skill (the base directory plus `scripts/search.py`). When saving results with `--persist` or `--output-dir`, pass the absolute project output directory."""

def replace_once(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"sync failed: expected source text not found ({label})")
    return text.replace(old, new, 1)


def adapt_markdown(rel: str, text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Markdown and references: keep upstream content, adapt Claude-only bits.
    text = text.replace("AskUserQuestion", "ask_user_question")
    text = text.replace("WebFetch", "web_fetch")
    if AUX_PATHS_OLD in text:
        text = text.replace(AUX_PATHS_OLD, AUX_PATHS_NEW)
    text = text.replace("Claude Code reports it as the skill's base directory when the skill loads", "DSH reports it as the skill's base directory when the skill loads")
    text = text.replace("/brand:update", "/brand update")
    text = text.replace("/slides:create", "/slides create")
    text = text.replace(
        "Parse subcommand from `$ARGUMENTS` (first word)",
        "Parse the subcommand from the user's request (the first word after the skill invocation, if present)",
    )
    text = text.replace(
        "<task>$ARGUMENTS</task>",
        "<task>Use the presentation request from the user's message as the task.</task>",
    )
    text = text.replace(
        "<args>$ARGUMENTS</args>",
        "<args>Use the update request from the user's message as the arguments.</args>",
    )

    # Skill-specific corrections that keep the bundle accurate under DSH.
    if rel == "ui-ux-pro-max/SKILL.md":
        text = replace_once(text, UIUX_PATHS_OLD, UIUX_PATHS_NEW, "ui-ux-pro-max paths")
    elif rel == "design/SKILL.md":
        text = replace_once(text, DESIGN_SETUP_OLD, DESIGN_SETUP_NEW, "design setup")
    elif rel == "design-system/SKILL.md":
        text = replace_once(text, DESIGN_SYSTEM_REF_OLD, DESIGN_SYSTEM_REF_NEW, "design-system reference")
    elif rel == "brand/SKILL.md":
        text = text.replace(
            "node scripts/inject-brand-context.cjs --json | head -20",
            "node scripts/inject-brand-context.cjs --json",
        )
    elif rel == "brand/references/update.md":
        text = text.replace(
            "node scripts/inject-brand-context.cjs --json | head -30",
            "node scripts/inject-brand-context.cjs --json",
        )
        text = text.replace(
            'grep "primary" assets/design-tokens.css | head -5',
            "# Inspect assets/design-tokens.css with the read/search tool and verify the primary token variables.",
        )
    elif rel == "brand/references/asset-organization.md":
        text = text.replace(
            "ls assets/banners/**/*",
            "# List assets/banners/ with the file-listing tool or a file explorer",
        )
        text = text.replace(
            'grep -l "claude-launch" .assets/manifest.json',
            '# Search .assets/manifest.json for "claude-launch" with the file-search tool',
        )
        text = text.replace(
            "jq '.assets[] | select(.status == \"approved\")' .assets/manifest.json",
            "# Read .assets/manifest.json and filter entries whose status is \"approved\"",
        )
    elif rel == "design/references/social-photos-design.md":
        text = text.replace(
            "#### Option A: Chrome Headless CLI (Recommended — zero dependencies)\n",
            "#### Option A: Chrome Headless CLI (Recommended — zero dependencies)\n\n"
            "> **DSH on Windows:** this example is a bash/macOS command. On Windows use DSH's browser/computer-use capability when available, or run Option C/D with Node.js. If neither is available, deliver the HTML source and mark image export as pending.\n",
        )

    # Replace shell `export KEY="..."` examples with the DSH .env convention.
    export_re = re.compile(r'^export\s+([A-Z][A-Z0-9_]*)="[^"]*"(\s*#.*)?$')
    lines = text.split("\n")
    out: list[str] = []
    for line in lines:
        match = export_re.match(line)
        if match:
            name, note = match.group(1), (match.group(2) or "").rstrip()
            note = f"  {note}" if note else ""
            out.append(f"# DSH: add {name}=your-key to ~/.dsh/.env (or $DSH_HOME/.env){note}")
            continue
        stripped = line.lstrip(" \t")
        indent = line[: len(line) - len(stripped)]
        py_match = re.match(r"python3?\s+", stripped)
        if py_match:
            out.append(indent + "{{PYTHON}} " + stripped[py_match.end():])
            continue
        pip_match = re.match(r"pip\s+install\s+", stripped)
        if pip_match:
            out.append(indent + "{{PYTHON}} -m pip install " + stripped[pip_match.end():])
            continue
        out.append(line)
    text = "\n".join(out)

    if "$ARGUMENTS" in text:
        raise SystemExit(f"sync failed: unhandled $ARGUMENTS in {rel}")
    if "CLAUDE_PLUGIN_ROOT" in text:
        raise SystemExit(f"sync failed: unhandled CLAUDE_PLUGIN_ROOT in {rel}")
    return text


def adapt_script(rel: str, text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if rel == "design-system/scripts/generate-slide.py":
        text = replace_once(
            text,
            "import argparse\nimport json\nfrom html import escape",
            "import argparse\nimport json\nimport os\nfrom html import escape",
            rel + " imports",
        )
        text = replace_once(
            text,
            '''# Paths
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR.parent / "data"
TOKENS_CSS = Path(__file__).resolve().parents[4] / "assets" / "design-tokens.css"
TOKENS_JSON = Path(__file__).resolve().parents[4] / "assets" / "design-tokens.json"
OUTPUT_DIR = Path(__file__).resolve().parents[4] / "assets" / "designs" / "slides"''',
            '''# Paths
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR.parent / "data"


def _find_project_root():
    """Resolve the project root from cwd (or DESIGN_SYSTEM_PROJECT_ROOT).

    Installed skills live outside the project they operate on (for example
    under ~/.dsh/skills), so the script location cannot be used as the
    project root.
    """
    override = os.environ.get("DESIGN_SYSTEM_PROJECT_ROOT")
    if override:
        return Path(override).resolve()
    start = Path.cwd().resolve()
    markers = (
        Path("assets") / "design-tokens.css",
        Path("assets") / "design-tokens.json",
        Path("package.json"),
        Path(".git"),
    )
    for candidate in (start, *start.parents):
        if any((candidate / marker).exists() for marker in markers):
            return candidate
    return start


PROJECT_ROOT = _find_project_root()
TOKENS_CSS = PROJECT_ROOT / "assets" / "design-tokens.css"
TOKENS_JSON = PROJECT_ROOT / "assets" / "design-tokens.json"
OUTPUT_DIR = PROJECT_ROOT / "assets" / "designs" / "slides"''',
            rel + " project root",
        )
        text = replace_once(
            text,
            '''OUTPUT_DIR = PROJECT_ROOT / "assets" / "designs" / "slides"

# ============ BRAND-COMPLIANT SLIDE TEMPLATE ============''',
            '''OUTPUT_DIR = PROJECT_ROOT / "assets" / "designs" / "slides"


def _tokens_css_href(output_dir):
    """Return a CSS href from the output directory, surviving cross-drive Windows paths."""
    try:
        return os.path.relpath(TOKENS_CSS, output_dir).replace(os.sep, "/")
    except ValueError:
        return TOKENS_CSS.resolve().as_uri()


# ============ BRAND-COMPLIANT SLIDE TEMPLATE ============''',
            rel + " tokens href helper",
        )
        text = replace_once(
            text,
            'def generate_deck(slides_data, title="Pitch Deck"):',
            'def generate_deck(slides_data, title="Pitch Deck", tokens_rel_path="../../../assets/design-tokens.css"):',
            rel + " generate_deck signature",
        )
        text = replace_once(
            text,
            '''    # Calculate relative path to tokens CSS
    tokens_rel_path = "../../../assets/design-tokens.css"

    return SLIDE_TEMPLATE.format(''',
            '''    return SLIDE_TEMPLATE.format(''',
            rel + " tokens path default",
        )
        text = replace_once(
            text,
            '''        html = generate_deck(demo_slides, "ClaudeKit Marketing - Pitch Deck")

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        output_path = OUTPUT_DIR / f"demo-pitch-{datetime.now().strftime('%y%m%d')}.html"
        output_path.write_text(html, encoding='utf-8')
        print(f"Demo deck generated: {output_path}")''',
            '''        output_path = Path(args.output) if args.output else OUTPUT_DIR / f"demo-pitch-{datetime.now().strftime('%y%m%d')}.html"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tokens_rel_path = _tokens_css_href(output_path.parent)
        html = generate_deck(demo_slides, "ClaudeKit Marketing - Pitch Deck", tokens_rel_path=tokens_rel_path)
        output_path.write_text(html, encoding='utf-8')
        print(f"Demo deck generated: {output_path}")''',
            rel + " demo output",
        )
        text = replace_once(
            text,
            '''        html = generate_deck(data.get('slides', []), data.get('title', 'Presentation'))

        output_path = Path(args.output) if args.output else OUTPUT_DIR / f"deck-{datetime.now().strftime('%y%m%d-%H%M')}.html"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding='utf-8')
        print(f"Deck generated: {output_path}")''',
            '''        output_path = Path(args.output) if args.output else OUTPUT_DIR / f"deck-{datetime.now().strftime('%y%m%d-%H%M')}.html"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tokens_rel_path = _tokens_css_href(output_path.parent)
        html = generate_deck(data.get('slides', []), data.get('title', 'Presentation'), tokens_rel_path=tokens_rel_path)
        output_path.write_text(html, encoding='utf-8')
        print(f"Deck generated: {output_path}")''',
            rel + " json output",
        )
    if rel.startswith("design/scripts/") and not "/tests/" in rel:
        text = text.replace("WebFetch", "web_fetch")
        text = text.replace("~/.claude/skills/", "~/.dsh/skills/")
    if rel in (
        "design/scripts/logo/generate.py",
        "design/scripts/cip/generate.py",
        "design/scripts/icon/generate.py",
    ):
        old = '        Path.home() / ".claude" / "skills" / ".env",'
        new = (
            '        Path(os.environ.get("DSH_HOME", str(Path.home() / ".dsh"))) / ".env",\n'
            '        Path.home() / ".dsh" / ".env",\n'
            '        Path.home() / ".claude" / "skills" / ".env",'
        )
        text = replace_once(text, old, new, rel + " env paths")
    if not "/tests/" in rel:
        text = text.replace("~/.claude/skills/", "~/.dsh/skills/")
        text = text.replace("WebFetch", "web_fetch")
    return text


def build_files() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for skill in SKILL_NAMES:
        skill_dir = SOURCE / skill
        if not skill_dir.is_dir():
            raise SystemExit(f"missing upstream skill directory: {skill_dir}")
        for path in sorted(skill_dir.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or ".pytest_cache" in path.parts:
                continue
            if path.suffix.lower() in {".pyc", ".pyo"}:
                continue
            rel = path.relative_to(SOURCE).as_posix()
            raw = path.read_bytes()
            suffix = path.suffix.lower()
            if suffix in TEXT_EXTENSIONS:
                text = raw.decode("utf-8")
                if suffix == ".md":
                    text = adapt_markdown(rel, text)
                else:
                    text = adapt_script(rel, text)
                data = text.encode("utf-8")
            else:
                data = raw
            files[rel] = data
    return files


def read_existing() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    if not DEST.is_dir():
        return files
    for path in sorted(DEST.rglob("*")):
        if path.is_file():
            files[path.relative_to(DEST).as_posix()] = path.read_bytes()
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify dsh/skills is in sync without writing")
    args = parser.parse_args()

    expected = build_files()
    if args.check:
        actual = read_existing()
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        changed = sorted(
            rel for rel in set(expected) & set(actual)
            if expected[rel].replace(b"\r\n", b"\n") != actual[rel].replace(b"\r\n", b"\n")
        )
        if missing or extra or changed:
            print(f"dsh/skills is OUT OF SYNC: missing={len(missing)} extra={len(extra)} changed={len(changed)}")
            for rel in (missing + extra + changed)[:20]:
                print(f"  {rel}")
            return 1
        print(f"dsh/skills is in sync ({len(expected)} files across {len(SKILL_NAMES)} skills)")
        return 0

    import shutil

    if DEST.exists():
        shutil.rmtree(DEST)
    for rel, data in expected.items():
        target = DEST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f"wrote {len(expected)} files across {len(SKILL_NAMES)} skills to {DEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
