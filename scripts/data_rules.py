#!/usr/bin/env python3
"""Row rules from CONTRIBUTING rule 10 and the oMLX import rules, as checks.

data/known_violations.json lists the rows that broke a rule before the rule became a check. A listed row
may stay as it is; a new row may not. The tests fail when a listed row no longer breaks its rule, so the
list only shrinks."""
import json, re, sys
from pathlib import Path
from i18n_rules import ZH_FIELDS, own_text

ROOT = Path(__file__).resolve().parent.parent
CJK = re.compile(r'[\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]')
KANA = re.compile(r'[\u3040-\u30ff]')
MEM_SIZE = re.compile(r'\d+(?:\.\d+)?\s*(?:GB|TB|GiB|G)(?![A-Za-z])', re.I)
FIXED_MEMORY = re.compile(r'DGX Spark|GB10')
NOT_STATED = ('未写', 'not stated')
OMLX_PAGE = re.compile(r'https://omlx\.ai/benchmarks/performance/[0-9a-z]+')
OMLX_VERSION = re.compile(r'oMLX v\d+\.\d+')


def english_texts(r):
    yield 'metric_en', r.get('metric_en')
    for k, v in (r.get('en') or {}).items():
        yield f'en.{k}', v


def problems(r):
    """Return (rule, detail) pairs for one recipe."""
    out = []
    for f, v in english_texts(r):
        if isinstance(v, str) and CJK.search(v): out.append(('english_has_cjk', f))
    for f in ZH_FIELDS:
        v = r.get(f)
        if isinstance(v, str) and KANA.search(own_text(v)): out.append(('chinese_has_kana', f))
    c, c_en = r.get('concurrency'), (r.get('en') or {}).get('concurrency')
    if not c: out.append(('concurrency_unset', 'write 未写 / not stated'))
    elif (c == NOT_STATED[0]) != (isinstance(c_en, str) and c_en.lower() == NOT_STATED[1]):
        out.append(('concurrency_not_stated_mismatch', f'{c} / {c_en}'))
    hw = r.get('hardware') or ''
    if 'offload' in (r.get('tags') or []) and not MEM_SIZE.search(hw) and not FIXED_MEMORY.search(hw):
        out.append(('offload_without_ram_size', hw))
    if r.get('hardware_family') == 'Mac' and not MEM_SIZE.search(hw):
        out.append(('mac_without_memory_size', hw))
    if 'omlx.ai' in (r.get('source_url') or ''):
        if not OMLX_PAGE.fullmatch(r['source_url']): out.append(('omlx_not_a_benchmark_page', r['source_url']))
        for f in ('metric', 'metric_en'):
            if not OMLX_VERSION.search(r.get(f) or ''): out.append(('omlx_without_version', f))
    return out


def violations(rows):
    """{rule: {id: detail}} over the dataset."""
    out = {}
    for r in rows:
        for rule, detail in problems(r):
            out.setdefault(rule, {}).setdefault(r['id'], detail)
    return out


def load():
    rows = json.load(open(ROOT/'data/recipes.json', encoding='utf-8'))
    known = json.load(open(ROOT/'data/known_violations.json', encoding='utf-8'))['rules']
    return rows, known


def new_and_fixed(rows, known):
    found = violations(rows)
    new = sorted((rule, i, d) for rule, ids in found.items() for i, d in ids.items() if i not in known.get(rule, ()))
    fixed = sorted((rule, i) for rule, ids in known.items() for i in ids if i not in found.get(rule, {}))
    return new, fixed


if __name__ == '__main__':
    rows, known = load()
    new, fixed = new_and_fixed(rows, known)
    for rule, i, d in new: print(f'[{i}] {rule}: {d}')
    for rule, i in fixed: print(f'[{i}] {rule}: fixed; remove it from data/known_violations.json')
    print(f'✗ {len(new)} new, {len(fixed)} fixed' if new or fixed else f'✓ {len(rows)} recipes pass the data rules')
    sys.exit(1 if new or fixed else 0)
