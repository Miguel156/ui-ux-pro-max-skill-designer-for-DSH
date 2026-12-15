# UI/UX Pro Max Skill — Designer for DeepSeek Harness (DSH)

**English** | [Português (Brasil)](README.pt-BR.md)

This fork packages the upstream **UI UX Pro Max** skill suite for **DeepSeek Harness (DSH)**. All seven skills are installed as native DSH Agent Skills (`SKILL.md` directories) into DSH's user skill root, with no manual editing required.

This is the main README of the **ui-ux-pro-max-skill-designer-for-DSH** fork. The original upstream README is preserved in [README-upstream.md](README-upstream.md).

Verified against **DSH Desktop 0.3.0-rc.2 on Windows 11** with Python 3.14 and Node.js 24. The skills use DSH's standard skill format and base-directory resolution, so the same payload works with DSH on macOS and Linux; the installer renders the Python command for the current platform.

## Install

Requirements:

- **Python 3** (3.10+ recommended). The main search and brief tools use only the standard library.
- **Git** to clone this repository (or download the ZIP and run the installer from the extracted folder).
- **Node.js 18+** for the JavaScript helpers in `brand`, `design-system`, and `ui-styling`. Python-only skills still work without Node.
- **DSH** with the default filesystem skill provider (enabled in the base profile).

### Windows (PowerShell)

```powershell
git clone https://github.com/Miguel156/ui-ux-pro-max-skill-designer-for-DSH.git
cd ui-ux-pro-max-skill-designer-for-DSH
python dsh\install.py
```

### macOS / Linux

```bash
git clone https://github.com/Miguel156/ui-ux-pro-max-skill-designer-for-DSH.git
cd ui-ux-pro-max-skill-designer-for-DSH
python3 dsh/install.py
```

The installer defaults to `$DSH_SKILLS_DIR`, then `<DSH_HOME>/skills`, then `~/.dsh/skills` (`%USERPROFILE%\.dsh\skills` on Windows). It replaces only the seven skills it ships and leaves unrelated skills untouched.

Options:

```text
--project            install into <current-directory>/.dsh/skills instead
--dest <dir>         explicit destination skills directory
--dry-run            show what would be installed
--python <command>   override the rendered Python command (default: auto-detected)
```

After installation, DSH watches its skill roots and refreshes the catalog automatically.

## Using the skills in DSH

Open a new DSH conversation and invoke a skill explicitly, for example:

```text
/ui-ux-pro-max
/banner-design
/brand
/design
/design-system
/slides
/ui-styling
```

Or simply ask for a UI/UX task. DSH selects matching skills from the catalog. All seven skills are installed together because the auxiliary skills reference sibling scripts (for example `../design-system/scripts/search-slides.py`).

## Included skills

| Skill | What it does | Runtime notes |
|---|---|---|
| `ui-ux-pro-max` | Searchable UI styles, palettes, typography, UX guidelines, stacks, design-system generation, tokens, and previews | Python 3, no external packages |
| `brand` | Brand voice, visual identity, guidelines, asset validation, color extraction, token sync | Node.js; syncs through sibling `design-system` |
| `design` | Logo, CIP, and SVG icon briefs/generation, plus banner/slides/social-photo playbooks | Python 3; image/icon generation needs a provider key and network |
| `design-system` | Design-token architecture/validation, token generation, slide search, HTML slide generator | Node.js and Python 3 |
| `banner-design` | Multi-format banner art direction, sizes, safe zones | Instructions only |
| `slides` | Strategic HTML presentation playbooks and slide searches | Uses sibling `design-system` scripts |
| `ui-styling` | shadcn/ui + Tailwind references, config generator, component helper | Python 3; `npx shadcn` needs Node.js and network |

## Verify the installation

Run the offline smoke tests shipped with the fork:

```powershell
python dsh\verify.py
```

```bash
python3 dsh/verify.py
```

It checks the 7 skill directories, frontmatter, absence of unrendered placeholders/Claude-only markers, and runs 20 offline checks: `ui-ux-pro-max` search/design-system, logo and CIP briefs, slide search, slide generation, Tailwind config generation, brand context injection, cross-skill token sync, and `$DSH_HOME/.env` key discovery. Network, browser, and API-key checks are intentionally excluded and marked simply as optional capabilities below.

If a project-scope install was used, pass `--project` to `verify.py` as well as to `install.py`.

## Optional capabilities and dependencies

No API keys, generated images, or browser binaries are bundled.

- **Logo, CIP, and icon generation (`design`)**: Gemini is the default provider and needs `google-genai` and `pillow`:

  ```bash
  python -m pip install google-genai pillow
  ```

  Then persist keys in `~/.dsh/.env` (or `$DSH_HOME/.env` when `DSH_HOME` is set). The generators also accept keys from the DSH process environment and legacy `~/.claude` locations:

  ```dotenv
  GEMINI_API_KEY=your-key
  # Optional providers
  ATLASCLOUD_API_KEY=your-key
  MUAPI_API_KEY=your-key
  UBERLLM_API_KEY=your-key
  ```

  Atlas Cloud, MuAPI, and UberLLM use the Python standard library only. A key exported inside a single tool call does not persist to later calls, so use the `.env` file for persistent credentials.
- **shadcn/ui components (`ui-styling`)**: `scripts/shadcn_add.py` delegates to `npx shadcn@latest`; it needs Node.js, network access, and an initialized project.
- **Screenshot export (`design` social photos, `banner-design`)**: use an available browser/computer-use capability, Chrome headless, Playwright, or Puppeteer. If none is available, deliver the HTML/CSS source and mark PNG export as pending.
- **Background images (`design-system`)**: `fetch-background.py` can use the network; review its provider requirements before running.

## What was adapted for DSH

Upstream skill sources and integrations (`.claude/skills`, `src/`, `cli/`, and the other platform files) are left intact, so Claude Code, Cursor, Windsurf, and the other upstream targets keep working. The original upstream README is preserved as `README-upstream.md`. The fork adds generated DSH copies and tooling under `dsh/`:

- **Native discovery**: `dsh/install.py` installs the seven skills into DSH's `~/.dsh/skills` root. Each entry is a standard `<skill>/SKILL.md` bundle with its data, scripts, templates, and references.
- **Base-directory paths**: instructions use paths relative to the loaded skill's base directory (reported by DSH as `Base directory for this skill:`), with no `${CLAUDE_PLUGIN_ROOT}` dependency.
- **Windows-friendly commands**: the installer detects a working Python 3 command (`python`, `py -3`, or `python3`) and renders every `{{PYTHON}}` example. This avoids the non-working Microsoft Store `python3` alias on Windows.
- **DSH tool names and invocation**: Claude's `AskUserQuestion` becomes DSH's `ask_user_question`; `$ARGUMENTS` template placeholders and colon-namespaced commands (`/slide:create`, `/brand:update`) are replaced with DSH-compatible wording and `/skill-name` usage.
- **Persistent credentials**: the logo/CIP/icon generators also read `$DSH_HOME/.env` and `~/.dsh/.env`; legacy Claude locations remain as fallbacks.
- **Portable slide generation**: `generate-slide.py` in the DSH copy resolves the project root from the current working directory (or `DESIGN_SYSTEM_PROJECT_ROOT`), honors `--output` in demo mode, and handles tokens CSS paths across Windows drives.
- **No unusable shell pipelines in starter instructions**: `brand` examples avoid `head`/`grep` pipes that fail in PowerShell.

## Repository layout and updates

```text
dsh/
  skills/          generated, DSH-adapted copies of the 7 skills (do not edit by hand)
  sync_skills.py   regenerates dsh/skills from .claude/skills and documents every adaptation
  install.py       installs the copies into DSH
  verify.py        offline smoke tests for an installation
README.md          this guide (main GitHub README)
README.pt-BR.md    Portuguese guide
README-upstream.md original upstream README
```

To refresh the DSH copies after pulling upstream changes:

```bash
git fetch upstream
git merge upstream/main
python dsh/sync_skills.py
python dsh/sync_skills.py --check
```

`python dsh/sync_skills.py --check` fails if `dsh/skills/` is out of sync with the transformations in `sync_skills.py`.

Upstream project: **UI UX Pro Max** by NextLevelBuilder — <https://github.com/nextlevelbuilder/ui-ux-pro-max-skill>. The upstream license and attribution files are preserved.
