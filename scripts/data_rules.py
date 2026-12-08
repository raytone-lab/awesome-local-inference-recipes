#!/usr/bin/env python3
"""Row rules from CONTRIBUTING rules 6, 7 and 10 and the oMLX import rules, as checks.

data/known_violations.json lists the rows that broke a rule before the rule became a check. A listed row
may stay as it is; a new row may not. The tests fail when a listed row no longer breaks its rule, so the
list only shrinks."""
import json, re, subprocess, sys
from urllib.parse import urlsplit
from pathlib import Path
from i18n_rules import ZH_FIELDS, own_text

ROOT = Path(__file__).resolve().parent.parent
CJK = re.compile(r'[\u3000-\u303f\u3040-\u30ff\u31f0-\u31ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef\U00020000-\U0003ffff]')
KANA = re.compile(r'[\u3040-\u30ff\u31f0-\u31ff\uff65-\uff9f]')
SIZE = r'\d+(?:\.\d+)?\s*(?:GB|TB|GiB|G)(?![A-Za-z])'
RAM_WORD = r'(?:DDR\d?\w*|LPDDR\w*|RAM|(?:系统|主机|可用|统一)?内存|unified|memory|system)'
# A RAM size: "<size> DDR5" or "RAM 64GB", or a bare "+ 128GB" part.
RAM_SIZE = re.compile(SIZE + r'\s*(?:of\s+)?(?:\w+\s+)?' + RAM_WORD + '|' + RAM_WORD + r'\s*[:：]?\s*' + SIZE
                      + r'|(?:^|[+＋])\s*' + SIZE + r'\s*(?=$|[+＋]|[（(](?!\s*(?:VRAM|显存)))', re.I)
MEMORY_SIZE = re.compile(SIZE + r'(?!\s*(?:PCIe\s*|M\.2\s*)?(?:SSD|NVMe|storage|硬盘|存储|disk|drive|VRAM|显存))', re.I)
UNIFIED = re.compile(r'Strix Halo|Ryzen AI Max|\bMac|MacBook|iPad|iPhone|\bM\d(?: (?:Pro|Max|Ultra))?\b')
FIXED_MEMORY = re.compile(r'DGX Spark|GB10')
NOT_STATED = ('未写', 'not stated')
LLM_SPEED_HOSTS = ('llm-speed.com',)
LLM_SPEED_NAMES = re.compile(r'@?llm-?speed', re.I)
ORIGINAL_SOURCE_RULE = '2026-10-24'  # CONTRIBUTING rule 7; 转述 is kept only for rows added before it
OMLX_PAGE = re.compile(r'https://omlx\.ai/benchmarks/performance/[0-9a-z]+')
OMLX_VERSION = re.compile(r'oMLX v\d+(?:\.\d+)+(?:[.-]?(?:dev|rc|a|b|post)\d+)?(?![\w-]|\.\w)')


def states_ram(hw):
    return bool(RAM_SIZE.search(hw) or FIXED_MEMORY.search(hw) or (UNIFIED.search(hw) and MEMORY_SIZE.search(hw)))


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
    c, c_en = (r.get('concurrency') or '').strip(), ((r.get('en') or {}).get('concurrency') or '').strip()
    if not c: out.append(('concurrency_unset', 'write 未写 / not stated'))
    elif (c == NOT_STATED[0]) != (c_en.lower() == NOT_STATED[1]):
        out.append(('concurrency_not_stated_mismatch', f'{c} / {c_en}'))
    hw = r.get('hardware') or ''
    if 'offload' in (r.get('tags') or []) and not states_ram(hw):
        out.append(('offload_without_ram_size', hw))
    if r.get('hardware_family') == 'Mac' and not MEMORY_SIZE.search(hw):
        out.append(('mac_without_memory_size', hw))
    host = (urlsplit(r.get('source_url') or '').hostname or '').rstrip('.')
    if r.get('source_level') != '宣称' and (
            any(host == h or host.endswith('.' + h) for h in LLM_SPEED_HOSTS)
            or LLM_SPEED_NAMES.fullmatch(r.get('measured_by') or '')):
        out.append(('llm_speed_not_claimed', r.get('source_level')))
    if r.get('source_level') == '转述' and (r.get('date') or '') >= ORIGINAL_SOURCE_RULE:
        out.append(('relayed_after_original_source_rule', r.get('date')))
    if host == 'omlx.ai' or host.endswith('.omlx.ai'):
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


def base_known(ref):
    """The known-violations list on git ref `ref`, or None when the file is not there yet."""
    git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True)
    if git('cat-file', '-e', f'{ref}^{{commit}}').returncode: sys.exit(f'data_rules: unknown git ref {ref}')
    listed = git('ls-tree', '--name-only', ref, '--', 'data/known_violations.json')
    if listed.returncode == 0 and not listed.stdout.strip(): return None
    p = git('show', f'{ref}:data/known_violations.json')
    if p.returncode == 0: return json.loads(p.stdout)['rules']
    sys.exit(f'data_rules: cannot read data/known_violations.json at {ref}: {p.stderr.strip()}')


def added(known, base):
    """(rule, id) pairs in `known` that are not in `base`."""
    return sorted((rule, i) for rule, ids in known.items() for i in ids if i not in base.get(rule, ()))


def new_and_fixed(rows, known):
    found = violations(rows)
    new = sorted((rule, i, d) for rule, ids in found.items() for i, d in ids.items() if i not in known.get(rule, ()))
    fixed = sorted((rule, i) for rule, ids in known.items() for i in ids if i not in found.get(rule, {}))
    return new, fixed


if __name__ == '__main__':
    rows, known = load()
    new, fixed = new_and_fixed(rows, known)
    if len(sys.argv) == 3 and sys.argv[1] == '--base':
        base = base_known(sys.argv[2])
        if base is not None:
            new += [(rule, i, 'added to data/known_violations.json; fix the row instead') for rule, i in added(known, base)]
    for rule, i, d in new: print(f'[{i}] {rule}: {d}')
    for rule, i in fixed: print(f'[{i}] {rule}: fixed; remove it from data/known_violations.json')
    print(f'✗ {len(new)} new, {len(fixed)} fixed' if new or fixed else f'✓ {len(rows)} recipes pass the data rules')
    sys.exit(1 if new or fixed else 0)
