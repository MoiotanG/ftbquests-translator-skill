# FTB Quests Translator Skill (`ftbquests-translator`)

An AI Agent Skill (`SKILL.md` + zero-dependency Python helper) that translates Minecraft **FTB Quests** `.snbt` files into any language (such as **Turkish `tr_tr`** or **English `en_us`**) directly using the AI model—without external translation APIs, browser popups, or SNBT formatting errors.

## What's Fixed in v2
- **Supports Both Quoted & Unquoted SNBT Keys:** Works seamlessly with `"quest.123.title": "..."` (used in packs like *Create Lantern Skies*) as well as `quest.123.title: "..."`.
- **100% Direct AI Translation (No External APIs/Browsers):** Explicitly forbids sending files to external web APIs (like MyMemory) or opening browsers; splits files into clean JSON chunks so the AI translates everything directly.
- **Zero `Invalid formatting!` or BOM Bugs:** Escapes literal `&` as `\\&`, locks formatting codes (`&a`, `&#RRGGBB`, `\n`), and writes strict **UTF-8 without BOM**.

## Usage in ChatGPT Desktop / Claude Code / Cursor
1. Load `ftbquests-translator-skill` as a skill.
2. Call `/ftbquests-translator` (or type *"Use ftbquests-translator"*).
3. Provide your `.snbt` file (or `config/ftbquests/quests` folder path) and target language (e.g., `tr_tr`).
