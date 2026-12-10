# FTB Quests SNBT Formatting & Troubleshooting Reference

## 1. Ampersand (`&`) Escaping Rules
FTB Quests uses `&` as its inline formatting prefix:
- **Valid formatting codes (keep single `&`):** `&0`–`&9`, `&a`–`&f`, `&k`–`&o`, `&r`, and hex colors like `&#FF5500`.
- **Literal ampersands (must be `\\&` in `.snbt`):** Any `&` not followed by a valid code—especially `& ` (ampersand followed by whitespace), such as `Tips & Tricks` or `Storage & Logistics`.
- Why two backslashes (`\\&`)? Because the SNBT parser unescapes `\\` into `\` when loading the string into memory, passing `\&` to FTB Quests' text formatter.

## 2. File Encoding (UTF-8 No BOM)
- Windows PowerShell's `Set-Content -Encoding UTF8` writes a 3-byte BOM (`EF BB BF`) at byte 0.
- FTB Quests fails to parse the opening `{` when a BOM is present and falls back to `zh_cn.snbt` or `en_us.snbt`.
- Always write `.snbt` files using UTF-8 without BOM (`encoding="utf-8"` in Python).

## 3. Common Troubleshooting
- **Everything reverted to Chinese/English after editing:** File was saved with UTF-8 BOM or has an unclosed quote `"` / bracket `]`. Run `python scripts/ftb_quest_tool.py sanitize --file <file.snbt>`.
- **`Invalid formatting! You must escape whitespace after & with \&!`:** An unescaped `& ` remains in a title or description. Running `sanitize` fixes all occurrences automatically.
- **Target language still not showing:** Verify that `config/ftbquests/quests/lang/<lang_code>.snbt` matches Minecraft's exact locale code (`tr_tr.snbt` for Turkish, `en_us.snbt` for US English).
