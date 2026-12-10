#!/usr/bin/env python3
"""
FTB Quests SNBT Translator Helper (v2)
- Supports BOTH quoted ("key": "val") and unquoted (key: "val") SNBT keys.
- Splits large files into JSON chunks for reliable direct LLM translation.
- Escapes literal '&' as \\& and writes strict UTF-8 without BOM.
"""

import argparse
import json
import math
import re
import shutil
from pathlib import Path

FMT_TOKEN_RE = re.compile(r'([&§](?:[0-9a-fk-orA-FK-OR]|#[0-9a-fA-F]{6}))')
LITERAL_AMP_RE = re.compile(r'(?<!\\)&(?!(?:[0-9a-fk-orA-FK-OR]|#[0-9a-fA-F]{6}))')

# Matches both quoted ("key": "val") and unquoted (key: "val") single-line entries
SINGLE_RE = re.compile(
    r'^(\s*)(?:(")((?:[^"\\]|\\.)+)"|([A-Za-z0-9_.\-]+))\s*:\s*"((?:[^"\\]|\\.)*)"\s*,?\s*$'
)
# Matches both quoted ("key": [) and unquoted (key: [) multi-line array starts
ARRAY_START_RE = re.compile(
    r'^(\s*)(?:(")((?:[^"\\]|\\.)+)"|([A-Za-z0-9_.\-]+))\s*:\s*\[\s*$'
)
ARRAY_ITEM_RE = re.compile(r'^(\s*)"((?:[^"\\]|\\.)*)"\s*,?\s*$')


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
    val = re.sub(r'\\\\&|\\&', '&', val)
    val = LITERAL_AMP_RE.sub(r'\\\\&', val)
    val = re.sub(r'(?<!\\)"', r'\"', val)
    return val


def protect_tokens(text: str) -> tuple[str, list[str]]:
    tokens: list[str] = []

    def _repl(match: re.Match) -> str:
        idx = len(tokens)
        tokens.append(match.group(1))
        return f'[[FMT_{idx}]]'

    protected = FMT_TOKEN_RE.sub(_repl, text)
    protected = protected.replace('\\n', '[[NL]]')
    return protected, tokens


def restore_tokens(text: str, tokens: list[str]) -> str:
    restored = text.replace('[[NL]]', '\\n')
    for idx, tok in enumerate(tokens):
        restored = restored.replace(f'[[FMT_{idx}]]', tok)
    return restored


def parse_snbt_lang(content: str) -> list[dict]:
    entries = []
    content = content.lstrip('\ufeff')
    lines = content.splitlines()
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        m_single = SINGLE_RE.match(line)
        if m_single:
            indent, q_flag, q_key, uq_key, val = m_single.groups()
            key = q_key if q_flag else uq_key
            entries.append({
                'type': 'single',
                'indent': indent,
                'quoted_key': bool(q_flag),
                'key': key,
                'value': val
            })
            i += 1
            continue

        m_arr = ARRAY_START_RE.match(line)
        if m_arr:
            indent, q_flag, q_key, uq_key = m_arr.groups()
            key = q_key if q_flag else uq_key
            items = []
            i += 1
            while i < n:
                sub = lines[i]
                if sub.strip().startswith(']'):
                    i += 1
                    break
                m_item = ARRAY_ITEM_RE.match(sub)
                if m_item:
                    items.append(m_item.group(2))
                i += 1
            entries.append({
                'type': 'array',
                'indent': indent,
                'quoted_key': bool(q_flag),
                'key': key,
                'values': items
            })
            continue

        i += 1

    return entries


def resolve_source_snbt(input_path: Path, source_lang: str) -> Path:
    if input_path.is_file():
        return input_path
    lang_dir = input_path / 'lang' if (input_path / 'lang').exists() else input_path
    candidate = lang_dir / f'{source_lang}.snbt'
    if candidate.exists():
        return candidate
    for fallback in ['en_us.snbt', 'zh_cn.snbt']:
        if (lang_dir / fallback).exists():
            return lang_dir / fallback
    snbt_files = sorted(lang_dir.glob('*.snbt'))
    if snbt_files:
        return snbt_files[0]
    raise FileNotFoundError(f'No .snbt language file found in {input_path}')


def cmd_extract(args: argparse.Namespace) -> None:
    src_file = resolve_source_snbt(Path(args.input), args.source_lang)
    raw = read_utf8_no_bom(src_file)
    entries = parse_snbt_lang(raw)
    if not entries:
        raise ValueError(f'Parsed 0 entries from {src_file}. Check file format.')

    prepared = []
    for entry in entries:
        if entry['type'] == 'single':
            prot, toks = protect_tokens(entry['value'])
            prepared.append({
                'key': entry['key'],
                'quoted_key': entry['quoted_key'],
                'type': 'single',
                'indent': entry['indent'],
                'text': prot,
                'tokens': toks
            })
        else:
            prot_list, tok_list = [], []
            for v in entry['values']:
                p, t = protect_tokens(v)
                prot_list.append(p)
                tok_list.append(t)
            prepared.append({
                'key': entry['key'],
                'quoted_key': entry['quoted_key'],
                'type': 'array',
                'indent': entry['indent'],
                'texts': prot_list,
                'tokens_list': tok_list
            })

    work_dir = Path(args.work_dir)
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    chunk_size = max(1, args.chunk_size)
    total_chunks = math.ceil(len(prepared) / chunk_size)

    meta = {
        'source_file': str(src_file),
        'total_entries': len(prepared),
        'total_chunks': total_chunks
    }
    write_utf8_no_bom(work_dir / 'meta.json', json.dumps(meta, ensure_ascii=False, indent=2) + '\n')

    for c_idx in range(total_chunks):
        chunk_entries = prepared[c_idx * chunk_size : (c_idx + 1) * chunk_size]
        chunk_file = work_dir / f'chunk_{c_idx + 1:03d}.json'
        write_utf8_no_bom(chunk_file, json.dumps(chunk_entries, ensure_ascii=False, indent=2) + '\n')

    print(f'Extracted {len(prepared)} entries from {src_file} into {total_chunks} chunk(s) inside {work_dir}')


def cmd_build(args: argparse.Namespace) -> None:
    work_dir = Path(args.work_dir)
    chunk_files = sorted(work_dir.glob('chunk_*.json'))
    if not chunk_files:
        raise FileNotFoundError(f'No chunk_*.json files found in {work_dir}')

    all_entries = []
    for cf in chunk_files:
        all_entries.extend(json.loads(read_utf8_no_bom(cf)))

    out_lines = ['{']
    for item in all_entries:
        indent = item.get('indent', '\t')
        raw_key = item['key']
        formatted_key = f'"{raw_key}"' if item.get('quoted_key', False) else raw_key

        if item['type'] == 'single':
            restored = restore_tokens(item['text'], item.get('tokens', []))
            clean = sanitize_snbt_string_value(restored)
            out_lines.append(f'{indent}{formatted_key}: "{clean}"')
        else:
            out_lines.append(f'{indent}{formatted_key}: [')
            texts = item['texts']
            toks_list = item.get('tokens_list', [[] for _ in texts])
            for t, toks in zip(texts, toks_list):
                restored = restore_tokens(t, toks)
                clean = sanitize_snbt_string_value(restored)
                out_lines.append(f'{indent}\t"{clean}"')
            out_lines.append(f'{indent}]')
    out_lines.append('}\n')

    out_arg = Path(args.output)
    if out_arg.suffix == '.snbt':
        target_file = out_arg
    else:
        lang_dir = out_arg / 'lang' if (out_arg / 'lang').exists() else out_arg
        target_file = lang_dir / f'{args.target_lang}.snbt'

    if target_file.exists():
        shutil.copy2(target_file, target_file.with_suffix('.snbt.bak'))

    write_utf8_no_bom(target_file, '\n'.join(out_lines))
    print(f'Built BOM-free sanitized SNBT ({len(all_entries)} entries) -> {target_file}')


def cmd_sanitize(args: argparse.Namespace) -> None:
    target_file = Path(args.file)
    raw = read_utf8_no_bom(target_file)
    entries = parse_snbt_lang(raw)

    if not entries:
        cleaned = re.sub(r'\\\\&|\\&', '&', raw)
        cleaned = LITERAL_AMP_RE.sub(r'\\\\&', cleaned)
        write_utf8_no_bom(target_file, cleaned)
        print(f'Sanitized raw SNBT & removed BOM -> {target_file}')
        return

    out_lines = ['{']
    for item in entries:
        indent = item.get('indent', '\t')
        raw_key = item['key']
        formatted_key = f'"{raw_key}"' if item.get('quoted_key', False) else raw_key
        if item['type'] == 'single':
            clean = sanitize_snbt_string_value(item['value'])
            out_lines.append(f'{indent}{formatted_key}: "{clean}"')
        else:
            out_lines.append(f'{indent}{formatted_key}: [')
            for v in item['values']:
                clean = sanitize_snbt_string_value(v)
                out_lines.append(f'{indent}\t"{clean}"')
            out_lines.append(f'{indent}]')
    out_lines.append('}\n')

    write_utf8_no_bom(target_file, '\n'.join(out_lines))
    print(f'Sanitized {len(entries)} entries & removed BOM -> {target_file}')


def main() -> None:
    parser = argparse.ArgumentParser(description='FTB Quests SNBT Translator Helper v2')
    sub = parser.add_subparsers(dest='command', required=True)

    p_ext = sub.add_parser('extract', help='Extract SNBT strings into JSON chunks')
    p_ext.add_argument('--input', required=True, help='Path to .snbt file or config/ftbquests/quests')
    p_ext.add_argument('--source-lang', default='en_us', help='Source locale (default: en_us)')
    p_ext.add_argument('--work-dir', default='./ftb_work', help='Output directory for JSON chunks')
    p_ext.add_argument('--chunk-size', type=int, default=120, help='Entries per JSON chunk')
    p_ext.set_defaults(func=cmd_extract)

    p_bld = sub.add_parser('build', help='Build BOM-free sanitized .snbt from translated chunks')
    p_bld.add_argument('--work-dir', default='./ftb_work', help='Directory containing translated chunk_*.json')
    p_bld.add_argument('--output', required=True, help='Output .snbt path or config/ftbquests/quests directory')
    p_bld.add_argument('--target-lang', default='tr_tr', help='Target locale (e.g., tr_tr, en_us)')
    p_bld.set_defaults(func=cmd_build)

    p_san = sub.add_parser('sanitize', help='Fix ampersand escapes and remove UTF-8 BOM')
    p_san.add_argument('--file', required=True, help='Path to .snbt file')
    p_san.set_defaults(func=cmd_sanitize)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
