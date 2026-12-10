#!/usr/bin/env python3
"""
FTB Quests SNBT Translator Helper
Zero-dependency tool to extract, sanitize, and build BOM-free UTF-8 .snbt files.
"""

import argparse
import json
import os
import re
import shutil
from pathlib import Path

# Matches valid Minecraft color/format codes (&a, &0, &r, &#123456, §a, etc.)
FMT_TOKEN_RE = re.compile(r'([&§](?:[0-9a-fk-orA-FK-OR]|#[0-9a-fA-F]{6}))')
# Matches unescaped literal '&' not followed by a valid Minecraft format code
LITERAL_AMP_RE = re.compile(r'(?<!\\)&(?!(?:[0-9a-fk-orA-FK-OR]|#[0-9a-fA-F]{6}))')


def read_utf8_no_bom(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b'\xef\xbb\xbf'):
        raw = raw[3:]
    return raw.decode('utf-8')


def write_utf8_no_bom(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = text.lstrip('\ufeff')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def sanitize_snbt_string_value(val: str) -> str:
    """
    Ensures literal '&' characters are escaped as \\& for SNBT,
    and unescaped internal double quotes are escaped as \".
    """
    # Normalize any already double-escaped \\& or single-escaped \& first
    val = re.sub(r'\\\\&|\\&', '&', val)
    # Escape all non-formatting '&' as \\&
    val = LITERAL_AMP_RE.sub(r'\\\\&', val)
    # Escape unescaped double quotes
    val = re.sub(r'(?<!\\)"', r'\"', val)
    return val


def protect_tokens(text: str) -> tuple[str, list[str]]:
    """Replaces formatting codes and literal \\n with [[FMT_i]] / [[NL]] placeholders."""
    tokens: list[str] = []

    def _repl(match: re.Match) -> str:
        idx = len(tokens)
        tokens.append(match.group(1))
        return f'[[FMT_{idx}]]'

    protected = FMT_TOKEN_RE.sub(_repl, text)
    protected = protected.replace('\\n', '[[NL]]')
    return protected, tokens


def restore_tokens(text: str, tokens: list[str]) -> str:
    """Restores [[FMT_i]] and [[NL]] placeholders back to original codes."""
    restored = text.replace('[[NL]]', '\\n')
    for idx, tok in enumerate(tokens):
        restored = restored.replace(f'[[FMT_{idx}]]', tok)
    return restored


def parse_snbt_lang(content: str) -> list[dict]:
    """
    Parses an FTB Quests lang .snbt file into ordered entries:
      - single-line: key: "value"
      - multi-line array: key: [ "line1", "line2" ]
    """
    entries = []
    # Remove BOM if any
    content = content.lstrip('\ufeff')
    lines = content.splitlines()
    i = 0
    n = len(lines)

    single_re = re.compile(r'^(\s*)([A-Za-z0-9_.\-]+)\s*:\s*"((?:[^"\\]|\\.)*)"\s*,?\s*$')
    array_start_re = re.compile(r'^(\s*)([A-Za-z0-9_.\-]+)\s*:\s*\[\s*$')
    array_item_re = re.compile(r'^(\s*)"((?:[^"\\]|\\.)*)"\s*,?\s*$')

    while i < n:
        line = lines[i]
        m_single = single_re.match(line)
        if m_single:
            indent, key, val = m_single.groups()
            entries.append({
                'type': 'single',
                'indent': indent,
                'key': key,
                'value': val
            })
            i += 1
            continue

        m_arr = array_start_re.match(line)
        if m_arr:
            indent, key = m_arr.groups()
            items = []
            i += 1
            while i < n:
                sub = lines[i]
                if sub.strip().startswith(']'):
                    i += 1
                    break
                m_item = array_item_re.match(sub)
                if m_item:
                    items.append(m_item.group(2))
                else:
                    items.append(sub)
                i += 1
            entries.append({
                'type': 'array',
                'indent': indent,
                'key': key,
                'values': items
            })
            continue

        i += 1

    return entries


def extract_embedded_from_chapters(quests_dir: Path) -> list[dict]:
    """
    Extracts hardcoded title/subtitle/description strings from chapters/*.snbt
    and rewrites chapters to use {ftbquests...} keys if requested.
    """
    entries = []
    chapters_dir = quests_dir / 'chapters'
    if not chapters_dir.exists():
        return entries

    for snbt_file in sorted(chapters_dir.glob('*.snbt')):
        text = read_utf8_no_bom(snbt_file)
        stem = snbt_file.stem
        # Find top-level or quest-level title / subtitle / description
        for idx, m in enumerate(re.finditer(r'(?m)^(\s*)(title|subtitle)\s*:\s*"((?:[^"\\]|\\.)*)"\s*$', text)):
            val = m.group(3)
            if val.startswith('{') and val.endswith('}'):
                continue
            entries.append({
                'type': 'single',
                'indent': '\t',
                'key': f'embedded.{stem}.{m.group(2)}.{idx}',
                'value': val,
                'source_file': str(snbt_file.relative_to(quests_dir))
            })
    return entries


def cmd_extract(args: argparse.Namespace) -> None:
    quests_dir = Path(args.quests_dir)
    lang_dir = quests_dir / 'lang'
    src_file = lang_dir / f'{args.source_lang}.snbt'

    if not src_file.exists():
        # Fallback order: en_us -> zh_cn -> first available .snbt
        for candidate in ['en_us.snbt', 'zh_cn.snbt']:
            if (lang_dir / candidate).exists():
                src_file = lang_dir / candidate
                break
        else:
            files = sorted(lang_dir.glob('*.snbt')) if lang_dir.exists() else []
            if files:
                src_file = files[0]

    if src_file.exists():
        raw = read_utf8_no_bom(src_file)
        entries = parse_snbt_lang(raw)
        mode = 'lang'
        source_used = str(src_file)
    elif args.extract_embedded:
        entries = extract_embedded_from_chapters(quests_dir)
        mode = 'embedded'
        source_used = str(quests_dir / 'chapters')
    else:
        raise FileNotFoundError(
            f'No lang file found at {src_file}. Pass --extract-embedded to scan chapters/*.snbt.'
        )

    payload = {
        'meta': {
            'mode': mode,
            'source_file': source_used,
            'quests_dir': str(quests_dir)
        },
        'entries': []
    }

    for entry in entries:
        if entry['type'] == 'single':
            prot, toks = protect_tokens(entry['value'])
            payload['entries'].append({
                'key': entry['key'],
                'type': 'single',
                'indent': entry.get('indent', '\t'),
                'text': prot,
                'tokens': toks
            })
        else:
            prot_list = []
            tok_list = []
            for v in entry['values']:
                p, t = protect_tokens(v)
                prot_list.append(p)
                tok_list.append(t)
            payload['entries'].append({
                'key': entry['key'],
                'type': 'array',
                'indent': entry.get('indent', '\t'),
                'texts': prot_list,
                'tokens_list': tok_list
            })

    out_path = Path(args.out)
    write_utf8_no_bom(out_path, json.dumps(payload, ensure_ascii=False, indent=2) + '\n')
    print(f'Extracted {len(payload["entries"])} entries from {source_used} -> {out_path}')


def cmd_build(args: argparse.Namespace) -> None:
    quests_dir = Path(args.quests_dir)
    translated_path = Path(args.translated)
    payload = json.loads(read_utf8_no_bom(translated_path))

    out_lines = ['{']
    for item in payload['entries']:
        indent = item.get('indent', '\t')
        key = item['key']
        if item['type'] == 'single':
            restored = restore_tokens(item['text'], item.get('tokens', []))
            clean = sanitize_snbt_string_value(restored)
            out_lines.append(f'{indent}{key}: "{clean}"')
        else:
            out_lines.append(f'{indent}{key}: [')
            texts = item['texts']
            toks_list = item.get('tokens_list', [[] for _ in texts])
            for idx, (t, toks) in enumerate(zip(texts, toks_list)):
                restored = restore_tokens(t, toks)
                clean = sanitize_snbt_string_value(restored)
                out_lines.append(f'{indent}\t"{clean}"')
            out_lines.append(f'{indent}]')
    out_lines.append('}\n')

    target_file = quests_dir / 'lang' / f'{args.target_lang}.snbt'
    if target_file.exists():
        backup_file = target_file.with_suffix('.snbt.bak')
        shutil.copy2(target_file, backup_file)

    write_utf8_no_bom(target_file, '\n'.join(out_lines))
    print(f'Wrote BOM-free sanitized SNBT ({len(payload["entries"])} entries) -> {target_file}')


def cmd_sanitize(args: argparse.Namespace) -> None:
    target_file = Path(args.file)
    raw = read_utf8_no_bom(target_file)
    entries = parse_snbt_lang(raw)

    if not entries:
        # Fallback line-level sanitization if custom SNBT formatting is used
        cleaned = re.sub(r'\\\\&|\\&', '&', raw)
        cleaned = LITERAL_AMP_RE.sub(r'\\\\&', cleaned)
        write_utf8_no_bom(target_file, cleaned)
        print(f'Sanitized raw SNBT & removed BOM -> {target_file}')
        return

    out_lines = ['{']
    for item in entries:
        indent = item.get('indent', '\t')
        key = item['key']
        if item['type'] == 'single':
            clean = sanitize_snbt_string_value(item['value'])
            out_lines.append(f'{indent}{key}: "{clean}"')
        else:
            out_lines.append(f'{indent}{key}: [')
            for v in item['values']:
                clean = sanitize_snbt_string_value(v)
                out_lines.append(f'{indent}\t"{clean}"')
            out_lines.append(f'{indent}]')
    out_lines.append('}\n')

    write_utf8_no_bom(target_file, '\n'.join(out_lines))
    print(f'Sanitized {len(entries)} entries & removed BOM -> {target_file}')


def main() -> None:
    parser = argparse.ArgumentParser(description='FTB Quests SNBT Translator Helper')
    sub = parser.add_subparsers(dest='command', required=True)

    p_ext = sub.add_parser('extract', help='Extract SNBT strings to JSON for translation')
    p_ext.add_argument('--quests-dir', required=True, help='Path to config/ftbquests/quests')
    p_ext.add_argument('--source-lang', default='en_us', help='Source locale (default: en_us)')
    p_ext.add_argument('--out', default='strings_to_translate.json', help='Output JSON path')
    p_ext.add_argument('--extract-embedded', action='store_true', help='Scan chapters/*.snbt if no lang file exists')
    p_ext.set_defaults(func=cmd_extract)

    p_bld = sub.add_parser('build', help='Build BOM-free sanitized .snbt from translated JSON')
    p_bld.add_argument('--quests-dir', required=True, help='Path to config/ftbquests/quests')
    p_bld.add_argument('--translated', required=True, help='Translated JSON path')
    p_bld.add_argument('--target-lang', required=True, help='Target locale (e.g., tr_tr, en_us)')
    p_bld.set_defaults(func=cmd_build)

    p_san = sub.add_parser('sanitize', help='Fix ampersand escapes and remove UTF-8 BOM in an existing .snbt file')
    p_san.add_argument('--file', required=True, help='Path to .snbt file')
    p_san.set_defaults(func=cmd_sanitize)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
