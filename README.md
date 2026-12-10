# FTB Quests Translator Skill (`ftbquests-translator`)

An AI Agent Skill (`SKILL.md` + zero-dependency Python helper) that translates Minecraft **FTB Quests** `.snbt` files into any language (such as **Turkish `tr_tr`** or **English `en_us`**) without breaking SNBT syntax, Minecraft formatting codes, or UTF-8 BOM rules.

## What It Solves Automatically
- **No `Invalid formatting!` Errors:** Automatically escapes literal `&` characters (e.g., `Storage & Logistics`) as `\\&` while preserving Minecraft color/style codes (`&a`, `&6`, `&l`, `&#RRGGBB`).
- **No UTF-8 BOM Fallback Bugs:** Always writes `.snbt` files in **UTF-8 without BOM**, preventing FTB Quests from silently reverting to Chinese/English.
- **Formatting Token Protection:** Locks `&` codes and `\n` line breaks into `[[FMT_0]]` / `[[NL]]` placeholders before translation and restores them cleanly afterward.

## Installation (For AI Agents: Claude Code, Cursor, Gemini CLI, etc.)
1. Clone or copy the `ftbquests-translator` folder into your agent's skills directory (e.g., `~/.claude/skills/ftbquests-translator` or `.agent/skills/ftbquests-translator`).
2. Prompt your AI assistant:
   > *"Translate the FTB Quests in `<modpack_path>/config/ftbquests/quests` into Turkish (`tr_tr`)."*
3. In Minecraft, set your language to **Türkçe (Türkiye)** (or your target language) and run `/ftbquests reload`.
