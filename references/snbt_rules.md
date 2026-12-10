# FTB Quests SNBT Syntax & Troubleshooting Reference

## 1. Quoted vs. Unquoted Keys
- Some modpacks use unquoted keys: `chapter.1234.title: "Getting Started"`
- Other modpacks (e.g., Create Lantern Skies) use quoted keys: `"chapter.1234.title": "Getting Started"`
- `scripts/ftb_quest_tool.py` automatically detects and preserves whichever style the source `.snbt` file uses.

## 2. Ampersand (`&`) Escaping Rules
- Valid formatting codes (`&0`–`&9`, `&a`–`&f`, `&k`–`&o`, `&r`, `&#RRGGBB`) must stay as single `&`.
- Any literal `&` (especially `& `) must be written as `\\&` in `.snbt` files to prevent `Invalid formatting! You must escape whitespace after & with \&!`.

## 3. UTF-8 Without BOM
- Always write `.snbt` files with UTF-8 without BOM (`encoding="utf-8"` in Python).
