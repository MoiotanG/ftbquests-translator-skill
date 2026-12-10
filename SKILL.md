---
name: ftbquests-translator
description: >
  Translate Minecraft FTB Quests .snbt localization files into any target language (e.g., Turkish tr_tr, English en_us) directly using the LLM without external translation APIs or browsers. Supports both quoted ("key": "val") and unquoted (key: "val") SNBT keys, escapes literal & as \&, preserves formatting codes, and saves as UTF-8 without BOM.
---

# FTB Quests Direct AI Translator

Translate FTB Quests `.snbt` files into any target language safely, fast, and **100% locally using your own language model capabilities**.

## Strict Behavioral & Security Rules (MANDATORY)

1. **NEVER Use External Translation APIs, Browsers, or Web Requests:**
   - Do **NOT** call MyMemory, Google Translate, DeepL, or any external web endpoint.
   - Do **NOT** open Brave/Chrome or request browser/computer-use permissions.
   - Perform all translations **yourself (the LLM)** directly by reading and writing local JSON/SNBT files via terminal/Python.
2. **Interactive First Step (Ask Immediately When Invoked):**
   - When the user invokes `/ftbquests-translator` (or asks to use this skill) without providing both the file/folder and target language, immediately ask ONLY two short questions:
     1. **Dosya / Klasör:** Çevrilecek `.snbt` dosyasını sohbete yükleyin veya `config/ftbquests/quests` klasör yolunu paylaşın.
     2. **Hedef Dil:** Hangi dile çevrilsin? (Örn: Türkçe `tr_tr`, İngilizce `en_us`)
   - As soon as the user provides the file/path and target language, **start immediately** without asking unnecessary confirmation prompts.
3. **Always Save as UTF-8 Without BOM (No BOM):**
   - FTB Quests rejects `.snbt` files with a UTF-8 BOM (`EF BB BF`) and falls back to default language. Always write UTF-8 without BOM.
4. **Escape Literal Ampersands (`\\&`):**
   - Keep valid Minecraft format codes (`&0`–`&9`, `&a`–`&f`, `&k`–`&o`, `&r`, `&#RRGGBB`) intact.
   - Escape all other literal `&` characters (e.g., `Storage & Logistics`) as `\\&` so FTB Quests never throws `Invalid formatting!`.

## Execution Workflow

### Step 1: Extract Strings to Chunks (`scripts/ftb_quest_tool.py`)
Run the bundled zero-dependency Python script. It automatically supports **both quoted (`"key":`) and unquoted (`key:`)** SNBT formats and splits large files into manageable chunks (`chunk_001.json`, `chunk_002.json`, ...) so you can translate everything reliably without context overflow:

```bash
python scripts/ftb_quest_tool.py extract --input "<path_to_snbt_or_quests_dir>" --source-lang en_us --work-dir "./ftb_work" --chunk-size 120
```

*(If the user uploaded an `.snbt` file directly in chat instead of giving a folder path, pass `--input "<uploaded_file.snbt>"` and output the final `<target_lang>.snbt` file directly for download.)*

### Step 2: Translate Each Chunk Yourself (LLM Direct Translation)
1. Read `./ftb_work/chunk_001.json`, `chunk_002.json`, etc.
2. Translate the `"text"` / `"texts"` values into the target language (e.g., Turkish `tr_tr`).
   - **NEVER** alter keys (`"key"`), `"tokens"`, `"tokens_list"`, `[[FMT_0]]`, `[[FMT_1]]`, or `[[NL]]`.
   - Keep Minecraft mod names (e.g., *Create*, *Applied Energistics 2*, *Mekanism*) recognizable so players can find items in JEI.
3. Save the translated JSON chunks (either overwriting `./ftb_work/chunk_XXX.json` or saving to `./ftb_work_translated/chunk_XXX.json`).

### Step 3: Build Final BOM-Free Sanitized `.snbt`
Run `build` to merge all translated chunks, restore formatting codes, escape literal `&` as `\\&`, create a `.bak` backup if overwriting, and write UTF-8 without BOM:

```bash
python scripts/ftb_quest_tool.py build --work-dir "./ftb_work" --output "<target_path_or_quests_dir>" --target-lang tr_tr
```

### Step 4: Finish & Notify User
Tell the user:
1. Where `<target_lang>.snbt` was saved (or provide the downloadable `.snbt` file if they uploaded a file).
2. To select the target language in Minecraft (e.g., **Türkçe (Türkiye)**) and run `/ftbquests reload` in-game.
