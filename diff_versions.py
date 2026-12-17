# -*- coding: utf-8 -*-
"""Iki orijinal Cursor surum klasoru arasindaki gercek yeni UI metin farkini cikarir.

Kullanim:
    python -X utf8 diff_versions.py
    python -X utf8 diff_versions.py --old orijinal-3.31.11 --new orijinal-3.31.15
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import glob
import hashlib
import io
import json
import os
import re
import sys
import threading

BASE = os.path.dirname(os.path.abspath(__file__))

JS_TARGETS = [
    'workbench.glass.main.js',
    'workbench.desktop.main.js',
    'main.js',
    'workbench.anysphere-ui-automations.js',
    'workbench.anysphere-ui.js',
    'workbench.xai-commerce-prepaid.js',
]

PROPS = (
    'label', 'title', 'placeholder', 'tooltip', 'heading', 'header', 'subtitle',
    'emptyMessage', 'buttonLabel', 'primaryButtonLabel', 'secondaryButtonLabel',
    'confirmLabel', 'cancelLabel', 'okLabel', 'message', 'detail', 'children',
    'text', 'ariaLabel', 'description',
)

_CHAR_PAT = r'(?:[^"\'`\\\n\r$]|\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|\\["\'\\])'

PROP_RE = re.compile(
    r'(?:(?:"aria-label")|\b(?:' + '|'.join(PROPS) +
    r')):(["\'`])(' + _CHAR_PAT + r'{2,200})\1'
)

ASSIGN_RE = re.compile(
    r'(?<![=!<>])([=,?:])(["\'`])(' + _CHAR_PAT + r'{4,220})\2'
)

ASSIGN_SKIP_BEFORE_RE = re.compile(
    r'(?:throw\s+new\s+[A-Za-z0-9_$]*Error\s*\(|new\s+[A-Za-z0-9_$]*Error\s*\(|\bcase\s+|===|!==|\.get\s*\(|\.has\s*\(|\.set\s*\()\s*$'
)
ASSIGN_SKIP_AFTER_RE = re.compile(r'^\s*(?:===|!==)')

TR_CHARS_RE = re.compile(r'[çğıöşüÇĞİÖŞÜ]')
BAD_CODE_RE = re.compile(
    r'[{}$<>=]|https?:|www\.|^[a-z0-9_.:/@#-]+$|^\d+$|^[A-Z0-9_ /:-]+$'
    r'|\.(?:tsx?|jsx?|mjs|cjs|json|css|scss|html|md|py|exe|dll|svg|png)\b'
)
EN_UI_HINT_RE = re.compile(
    r'\b(?:[A-Za-z]+(?:ing|ed|tion|ment|ally|able|ness|s)|the|to|of|and|for|or|a|an|is|are|be|'
    r'will|can|not|no|yes|all|new|this|that|your|you|with|from|when|how|what|where|use|used|'
    r'show|hide|open|close|set|get|run|add|remove|more|less|on|off|in|out|up|down|by|as|at|it|'
    r'if|do|does|has|have|was|were|only|also|may|please|try|again|now|here|there|other|each|'
    r'any|some|most|least|first|last|next|back|failed|success|error|warning|loading|done|'
    r'ready|active|enable|enables|disable|connect|disconnect|sign|allow|cancel|save|delete|'
    r'update|restart|install|authenticate|settings|tools|custom|model|search|filter|retry|skip|'
    r'confirm|continue|create|edit|view|click|select|switch|waiting|pending|check|manage|reset|'
    r'clear|apply|accept|reject|approve|deny|third-party|integrations)\b',
    re.I,
)


def _semver_key(name):
    ver = name.replace('orijinal-', '', 1)
    parts = []
    for p in re.split(r'[.-]', ver):
        if p.isdigit():
            parts.append((0, int(p)))
        else:
            parts.append((1, p))
    return tuple(parts)


_UESC_U_RE = re.compile(r'\\u([0-9a-fA-F]{4})')
_UESC_X_RE = re.compile(r'\\x([0-9a-fA-F]{2})')
_LOWER2_RE = re.compile(r'[a-z]{2}')
_CAMEL_SYM_RE = re.compile(r'[a-z][A-Z]|[0-9_./-]')
_PH_STRIP_RE = re.compile(r'\{\d+\}')

_KNOWN_SETS_CACHE = None
_UNIFIED_DICT_CACHE = None


def _decode_uesc(s):
    if '\\' not in s:
        return s
    if '\\u' in s:
        s = _UESC_U_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
    if '\\x' in s:
        s = _UESC_X_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
    return s.replace('\\"', '"').replace("\\'", "'").replace('\\`', '`')


def _is_clean_ui_text(val, multiword_required=False):
    if not val or '\n' in val or '\r' in val or '\\' in val:
        return False
    s = val.strip()
    n = len(s)
    if n < 2 or n > 200:
        return False
    ch0 = s[0]
    if not (ch0.isupper() or ch0 in ('—', '⏳', '✓')):
        return False
    if multiword_required and ' ' not in s and not s.endswith(('…', '...')):
        return False
    # Sondaki tek acilmis alinti / kesik ifade ("Add \", "Remove content above \")
    if s.endswith(('\\', ' under', ' above')):
        return False
    if TR_CHARS_RE.search(s) or BAD_CODE_RE.search(s):
        return False
    if not _LOWER2_RE.search(s):
        return False
    # Tek kelimelik veya kesik ek/parca korumalari
    words = s.split()
    if len(words) == 1 and _CAMEL_SYM_RE.search(s):
        return False
    if len(words) >= 2 and not EN_UI_HINT_RE.search(s):
        return False
    return True


def _get_unified_en_tr_dict():
    global _UNIFIED_DICT_CACHE
    if _UNIFIED_DICT_CACHE is None:
        if BASE not in sys.path:
            sys.path.insert(0, BASE)
        import patch_molten
        _UNIFIED_DICT_CACHE = patch_molten._load_unified_en_tr_dict()
    return _UNIFIED_DICT_CACHE


def _load_known_sets():
    global _KNOWN_SETS_CACHE
    if _KNOWN_SETS_CACHE is not None:
        return _KNOWN_SETS_CACHE

    if BASE not in sys.path:
        sys.path.insert(0, BASE)
    known_nls = set()
    known_ui = set()
    known_tpl = set()
    known_raw = set()

    for fn, target_set in [('nls-tm.json', known_nls), ('cursor-ui-tm.json', known_ui), ('tpl-tm.json', known_tpl)]:
        p = os.path.join(BASE, fn)
        if os.path.exists(p):
            try:
                data = json.load(io.open(p, encoding='utf-8'))
                if isinstance(data, dict):
                    target_set.update(data.keys())
            except Exception:
                pass

    p_en = os.path.join(BASE, 'bilinen-ingilizce.json')
    if os.path.exists(p_en):
        try:
            data = json.load(io.open(p_en, encoding='utf-8'))
            if isinstance(data, list):
                known_raw.update(x for x in data if isinstance(x, str))
            elif isinstance(data, dict):
                known_raw.update(data.keys())
        except Exception:
            pass

    try:
        unified = _get_unified_en_tr_dict()
        known_ui.update(unified.keys())
        for k in unified.keys():
            if '\\' in k:
                known_ui.add(_decode_uesc(k))
    except Exception:
        pass

    # Normalizasyon varyantlari
    def _expand(s_set):
        extra = set()
        for k in s_set:
            if '\\' in k or '…' in k or '...' in k or '’' in k:
                dk = _decode_uesc(k)
                extra.add(dk)
                if '…' in dk:
                    extra.add(dk.replace('…', '...'))
                if '...' in dk:
                    extra.add(dk.replace('...', '…'))
                if '’' in dk:
                    extra.add(dk.replace('’', "'"))
        return s_set | extra

    _KNOWN_SETS_CACHE = (
        _expand(known_nls),
        _expand(known_ui),
        _expand(known_tpl),
        _expand(known_raw),
    )
    return _KNOWN_SETS_CACHE


_PROP_KEY_END_RE = re.compile(r'(?:"aria-label"|\b(?:' + '|'.join(PROPS) + r'))$')
_PROP_VAL_RE = re.compile(r'(["\'`])(' + _CHAR_PAT + r'{2,200})\1')
_PROP_END_CHARS = frozenset('lerpgnt"')


def _extract_js_features(folder, scan_cache=None, cache_lock=None):
    if BASE not in sys.path:
        sys.path.insert(0, BASE)
    import patch_molten

    targets = []
    for fn in JS_TARGETS:
        fp = os.path.join(folder, fn)
        if os.path.exists(fp):
            targets.append(fp)

    molten_assets_dir = os.path.join(folder, 'molten', 'dist', 'renderer', 'assets')
    if os.path.isdir(molten_assets_dir):
        for fname in sorted(os.listdir(molten_assets_dir)):
            if patch_molten._should_skip_molten_asset(fname):
                continue
            targets.append(os.path.join(molten_assets_dir, fname))

    props = set()
    assigns = set()
    tpls = set()
    if not targets:
        return props, assigns, tpls

    workers = min(8, max(1, os.cpu_count() or 4), len(targets))
    if workers <= 1:
        for fp in targets:
            p, a, t = _scan_js_file_isolated(fp, patch_molten, scan_cache, cache_lock)
            props.update(p)
            assigns.update(a)
            tpls.update(t)
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for p, a, t in pool.map(
                lambda fp: _scan_js_file_isolated(fp, patch_molten, scan_cache, cache_lock),
                targets,
            ):
                props.update(p)
                assigns.update(a)
                tpls.update(t)

    return props, assigns, tpls


def _scan_js_file_isolated(fp, patch_molten, scan_cache=None, cache_lock=None):
    with open(fp, 'rb') as f:
        raw_bytes = f.read()

    digest = None
    if scan_cache is not None:
        digest = hashlib.blake2b(raw_bytes, digest_size=16).digest()
        if cache_lock is not None:
            with cache_lock:
                cached = scan_cache.get(digest)
        else:
            cached = scan_cache.get(digest)
        if cached is not None:
            return cached

    text = raw_bytes.decode('utf-8', errors='ignore')
    p = set()
    a = set()
    t = set()

    decode = _decode_uesc
    is_clean = _is_clean_ui_text
    prop_key_end = _PROP_KEY_END_RE
    prop_val_re = _PROP_VAL_RE
    end_chars = _PROP_END_CHARS
    assign_skip_before = ASSIGN_SKIP_BEFORE_RE
    assign_skip_after = ASSIGN_SKIP_AFTER_RE
    tpl_re = patch_molten._TPL_LITERAL_RE
    tpl_comp_before = patch_molten._TPL_COMP_BEFORE_RE
    norm_tpl = patch_molten.normalize_template_literal
    bad_code = BAD_CODE_RE
    ph_strip = _PH_STRIP_RE
    tlen = len(text)

    for q in (':"', ":'", ':`'):
        pos = 0
        while True:
            idx = text.find(q, pos)
            if idx == -1:
                break
            if idx > 0 and text[idx - 1] in end_chars:
                if prop_key_end.search(text[max(0, idx - 25):idx]):
                    m = prop_val_re.match(text, idx + 1)
                    if m:
                        raw = m.group(2)
                        ch0 = raw[0]
                        if not ('a' <= ch0 <= 'z' or '0' <= ch0 <= '9'):
                            val = decode(raw)
                            if is_clean(val, multiword_required=False):
                                p.add(val)
                        pos = m.end()
                        continue
            pos = idx + 2

    for m in ASSIGN_RE.finditer(text):
        ch0 = text[m.start(3)]
        if 'a' <= ch0 <= 'z' or '0' <= ch0 <= '9':
            continue
        val = decode(m.group(3))
        if not is_clean(val, multiword_required=True):
            continue
        ms = m.start()
        if assign_skip_before.search(text[max(0, ms - 48):ms]):
            continue
        me = m.end()
        if assign_skip_after.match(text[me:min(tlen, me + 8)]):
            continue
        a.add(val)

    for m in tpl_re.finditer(text):
        raw = m.group(1)
        if '${' not in raw:
            continue
        ms = m.start()
        if tpl_comp_before.search(text[max(0, ms - 32):ms]):
            continue
        norm, _ = norm_tpl(raw)
        if norm:
            static_clean = ph_strip.sub('X', norm)
            static_part = ph_strip.sub('', norm)
            if is_clean(static_clean, multiword_required=False) and not bad_code.search(static_part):
                t.add(norm)

    res = (p, a, t)
    if scan_cache is not None and digest is not None:
        if cache_lock is not None:
            with cache_lock:
                scan_cache[digest] = res
        else:
            scan_cache[digest] = res
    return res


def _scan_js_file(fp, props, assigns, tpls, patch_molten):
    p, a, t = _scan_js_file_isolated(fp, patch_molten)
    props.update(p)
    assigns.update(a)
    tpls.update(t)


def _load_json_dict(path):
    if not os.path.exists(path):
        return {}
    try:
        data = json.load(io.open(path, encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _compute_molten_i18n_summary(old_d, new_d):
    en_path = os.path.join(new_d, 'molten-i18n-en.json')
    if not os.path.exists(en_path):
        en_path = os.path.join(new_d, 'molten', 'dist', 'renderer', 'i18n-locales', 'en.json')
    de_path = os.path.join(new_d, 'molten-i18n-de.json')
    if not os.path.exists(de_path):
        de_path = os.path.join(new_d, 'molten', 'dist', 'renderer', 'i18n-locales', 'de.json')
    old_de_path = os.path.join(old_d, 'molten-i18n-de.json')
    if not os.path.exists(old_de_path):
        old_de_path = os.path.join(old_d, 'molten', 'dist', 'renderer', 'i18n-locales', 'de.json')

    en_cat = _load_json_dict(en_path)
    de_cat = _load_json_dict(de_path)
    old_de_cat = _load_json_dict(old_de_path)
    tr_cat = _load_json_dict(os.path.join(BASE, 'molten-i18n-tr.json'))

    en_keys = set(en_cat)
    de_keys = set(de_cat)
    tr_keys = set(tr_cat)
    en_covered = len(en_keys & tr_keys) if en_keys else 0
    de_covered = len(de_keys & tr_keys) if de_keys else 0
    new_de_keys = len(de_keys - set(old_de_cat)) if (de_keys and old_de_cat) else 0

    return {
        'en_total': len(en_keys),
        'en_covered': en_covered,
        'en_missing': len(en_keys) - en_covered,
        'de_total': len(de_keys),
        'de_covered': de_covered,
        'de_missing': len(de_keys) - de_covered,
        'tr_total': len(tr_keys),
        'new_de_keys': new_de_keys,
    }


def _load_nls_set(folder):
    fp = os.path.join(folder, 'nls.messages.json')
    if not os.path.exists(fp):
        return set()
    try:
        arr = json.load(io.open(fp, encoding='utf-8'))
        return {x for x in arr if isinstance(x, str) and len(x.strip()) >= 2}
    except Exception:
        return set()


def _resolve_dirs(old_arg, new_arg):
    if old_arg and new_arg:
        old_d = old_arg if os.path.isabs(old_arg) else os.path.join(BASE, old_arg)
        new_d = new_arg if os.path.isabs(new_arg) else os.path.join(BASE, new_arg)
        return old_d, new_d
    dirs = [d for d in glob.glob(os.path.join(BASE, 'orijinal-*')) if os.path.isdir(d)]
    dirs.sort(key=lambda d: _semver_key(os.path.basename(d)))
    if len(dirs) < 2:
        return None, (dirs[0] if dirs else None)
    return dirs[-2], dirs[-1]


def run_diff(old_dir=None, new_dir=None):
    old_d, new_d = _resolve_dirs(old_dir, new_dir)
    if not old_d or not new_d:
        print('Sürüm farkı: karşılaştırma için en az 2 orijinal-* klasörü gerekli; atlandı.')
        return None

    old_ver = os.path.basename(old_d).replace('orijinal-', '', 1)
    new_ver = os.path.basename(new_d).replace('orijinal-', '', 1)

    known_nls, known_ui, known_tpl, known_raw = _load_known_sets()

    old_nls = _load_nls_set(old_d)
    new_nls = _load_nls_set(new_d)
    diff_nls = sorted(
        x for x in (new_nls - old_nls)
        if x not in known_nls and x not in known_raw and not TR_CHARS_RE.search(x)
    )

    scan_cache = {}
    cache_lock = threading.Lock()
    old_props, old_assigns, old_tpls = _extract_js_features(old_d, scan_cache, cache_lock)
    new_props, new_assigns, new_tpls = _extract_js_features(new_d, scan_cache, cache_lock)

    diff_props = sorted(
        x for x in (new_props - old_props)
        if x not in known_ui and x not in known_raw
    )
    prop_set = set(diff_props) | old_props
    diff_assigns = sorted(
        x for x in (new_assigns - old_assigns)
        if x not in known_ui and x not in known_raw and x not in prop_set
    )
    diff_tpls = sorted(
        x for x in (new_tpls - old_tpls)
        if x not in known_tpl and x not in known_raw
    )

    molten_summary = _compute_molten_i18n_summary(old_d, new_d)

    txt_name = f'SURUM-FARKI-{old_ver}-to-{new_ver}.txt'
    txt_path = os.path.join(BASE, txt_name)
    molten_line = (
        f"# Molten i18n: en={molten_summary['en_covered']}/{molten_summary['en_total']} "
        f"| de={molten_summary['de_covered']}/{molten_summary['de_total']} "
        f"| tr_total={molten_summary['tr_total']} | new_de={molten_summary['new_de_keys']}"
    )
    sections = [
        f'# Cursor Surum Farki: {old_ver} -> {new_ver}',
        f'# NLS={len(diff_nls)} | Prop={len(diff_props)} | Atama={len(diff_assigns)} | Sablon={len(diff_tpls)}',
        molten_line,
        '',
        f'=== NLS ({len(diff_nls)}) ===',
        *diff_nls,
        '',
        f'=== BUNDLE PROPS ({len(diff_props)}) ===',
        *diff_props,
        '',
        f'=== BUNDLE ASSIGN/TERNARY ({len(diff_assigns)}) ===',
        *diff_assigns,
        '',
        f'=== TEMPLATES ({len(diff_tpls)}) ===',
        *diff_tpls,
        '',
        '=== MOLTEN I18N OZETI ===',
        molten_line,
        '',
    ]
    io.open(txt_path, 'w', encoding='utf-8').write('\n'.join(sections))

    payload = {
        'old_version': old_ver,
        'new_version': new_ver,
        'counts': {
            'nls': len(diff_nls),
            'bundle_props': len(diff_props),
            'bundle_assigns': len(diff_assigns),
            'templates': len(diff_tpls),
        },
        'molten_i18n': molten_summary,
        'items': {
            'nls': diff_nls,
            'bundle_props': diff_props,
            'bundle_assigns': diff_assigns,
            'templates': diff_tpls,
        },
    }
    json_path = os.path.join(BASE, 'surum-farki-son.json')
    io.open(json_path, 'w', encoding='utf-8').write(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')

    summary = (
        f'Sürüm farkı ({old_ver} -> {new_ver}): '
        f'NLS={len(diff_nls)}, Prop={len(diff_props)}, Atama={len(diff_assigns)}, Şablon={len(diff_tpls)}, '
        f'Molten(en={molten_summary["en_covered"]}/{molten_summary["en_total"]}, de={molten_summary["de_covered"]}/{molten_summary["de_total"]}) '
        f'-> {txt_name}'
    )
    print(summary)
    return payload


def main():
    parser = argparse.ArgumentParser(description='Iki orijinal Cursor surum arasindaki yeni metinleri cikarir.')
    parser.add_argument('--old', help='Eski surum klasoru (or. orijinal-3.31.11)')
    parser.add_argument('--new', help='Yeni surum klasoru (or. orijinal-3.31.15)')
    args = parser.parse_args()
    run_diff(args.old, args.new)


if __name__ == '__main__':
    main()
