---
name: ftbquests-translator
description: >
  Translate Minecraft FTB Quests localization files (.snbt) and embedded quest chapter strings into any target language (such as Turkish tr_tr or English en_us) safely. Use whenever a user asks to translate FTB Quests, fix "Invalid formatting! You must escape whitespace after & with \&!" errors, extract hardcoded quest titles/descriptions from chapter .snbt files into lang files, or fix UTF-8 BOM fallback issues in FTB Quests.
---

# FTB Quests Safe Translator

Translate FTB Quests `.snbt` files accurately without breaking SNBT syntax, Minecraft formatting codes, or file encodings.

## Core Rules (Never Violate)

1. **Always Save as UTF-8 Without BOM (No BOM):**
   FTB Quests' SNBT parser rejects files starting with a UTF-8 Byte Order Mark (`0xEF 0xBB 0xBF`) and silently falls back to the pack's default language (often `zh_cn.snbt` or `en_us.snbt`). Every `.snbt` output MUST be written with UTF-8 without BOM.
2. **Escape Non-Formatting Ampersands (`\\&`):**
   In FTB Quests SNBT strings, `&` followed by a valid Minecraft color/format code (`0-9`, `a-f`, `k-o`, `r`, or hex `#RRGGBB`) applies formatting. Any literal ampersand (e.g., `Storage & Logistics`, `Tips & Tricks`) MUST be escaped as `\\&` in the `.snbt` file (which parses to `\&` at runtime). Unescaped `& ` triggers `Invalid formatting! You must escape whitespace after & with \&!`.
3. **Preserve Formatting Codes & Escapes:**
   Keep all `&a`, `&6`, `&l`, `&r`, `§` codes, `\n` line breaks, `\\"` escaped quotes, and `%s` / `%1$s` placeholders intact in their relative positions.
4. **Keep Technical Terms Consistent:**
   Do not mistranslate mod-specific proper nouns or item IDs when clarity in JEI matters, or keep standard community translations consistent across all chapters.
5. **Handle Both Lang-Based and Legacy Embedded Quests:**
   - **Modern FTB Quests (1.20.1+ / 1.21.1):** Translations live in `config/ftbquests/quests/lang/<source_lang>.snbt` (e.g., `zh_cn.snbt` or `en_us.snbt`). Create/update `config/ftbquests/quests/lang/<target_lang>.snbt` (e.g., `tr_tr.snbt` or `en_us.snbt`).
   - **Legacy / Embedded Quests:** If `lang/` does not exist or `chapters/*.snbt` contain literal `title:` / `description:` strings instead of `{ftbquests...}` translation keys, run the extraction script first to convert them into a proper `lang/<target_lang>.snbt` structure (always backing up `quests/` first).

## Workflow

### Step 1: Locate Quest Files & Detect Structure
1. Find the `quests` directory inside the modpack (usually `<modpack>/config/ftbquests/quests`).
2. Check `<quests>/lang/` for existing `.snbt` files (`en_us.snbt`, `zh_cn.snbt`, etc.).
3. Always create a backup copy (`quests_backup/`) before modifying any files.

### Step 2: Run the Helper Script (`scripts/ftb_quest_tool.py`)
Use the bundled Python script (standard library only; zero external dependencies) for deterministic parsing, extraction, sanitization, and BOM-free writing:

- **Inspect & Extract strings to JSON (for AI translation):**
  ```bash
  python scripts/ftb_quest_tool.py extract --quests-dir "<path/to/quests>" --source-lang en_us --out strings_to_translate.json
  ```
  *(If `lang/en_us.snbt` does not exist, it checks `zh_cn.snbt`, or automatically extracts embedded `title` and `description` fields from `chapters/*.snbt` if `--extract-embedded` is passed.)*

- **Translate `strings_to_translate.json`:**
  Translate all string values in `strings_to_translate.json` into the target language (e.g., Turkish `tr_tr` or English `en_us`).
  - Keep every `[[FMT_N]]` placeholder token untouched.
  - Keep every `[[NL]]` token untouched.
  - Translate natural prose accurately; keep mod names (e.g., *Applied Energistics 2*, *Mekanism*, *Create*) recognizable.

- **Build & Sanitize the Final `.snbt` File:**
  ```bash
  python scripts/ftb_quest_tool.py build --quests-dir "<path/to/quests>" --translated translated_strings.json --target-lang tr_tr
  ```
  This command automatically:
  1. Restores all `[[FMT_N]]` and `[[NL]]` tokens.
  2. Escapes all literal `&` characters as `\\&` so `Invalid formatting!` never occurs.
  3. Escapes double quotes `"` inside values properly.
  4. Writes `config/ftbquests/quests/lang/<target_lang>.snbt` in **UTF-8 without BOM**.

- **Fix / Validate an Existing `.snbt` File Alone:**
  If a user already translated a file and has `Invalid formatting!` or BOM issues:
  ```bash
  python scripts/ftb_quest_tool.py sanitize --file "<path/to/lang/tr_tr.snbt>"
  ```

### Step 3: Instruct the User on Reloading In-Game
After writing `<target_lang>.snbt`:
1. Ensure Minecraft's in-game language matches `<target_lang>` (e.g., **Türkçe (Türkiye)** for `tr_tr` or **English (US)** for `en_us`).
2. Run `/ftbquests reload` in the in-game chat (or press `F3 + T` if resource packs also need reloading).

## Reference
See `references/snbt_rules.md` for SNBT escaping edge cases, color code tables, and troubleshooting steps.
