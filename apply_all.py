# -*- coding: utf-8 -*-
"""
Cursor Turkce yamasini SIFIRDAN uygular. TEK ADIM: TURKCELESTIR.bat dosyasina cift tikla.

Bu script otomatik olarak:
  1) Cursor'in mevcut surumunu tespit eder, orijinal dosyalari yedekler
  2) NLS ceviri bellegini (nls-tm.json) ve bundle prop haritalarini (tr2/m*.json) uygular
  3) Baglamli ozel yamalari (patch_*.py) calistirir
  4) Sozdizimini dogrular, checksum'i gunceller
  5) UAC ile Program Files'a kurar
  6) Yama sonrasi HALA Ingilizce gorunen metinleri tarar; bunlardan
     bilinen-ingilizce.json icinde olanlari (bilerek cevrilmeyen dev/jargon
     metinler) eler, geriye kalani YENI-EKLENENLER.txt'ye yazar. Bu dosyadaki
     her satir ya guncellemeyle gelen GERCEKTEN YENI bir metindir ya da
     henuz taranmamis eski bir metindir - Claude'a gosterip cevirtebilirsin.

Guncelleme sonrasi tek yapman gereken: Cursor'i kapat, TURKCELESTIR.bat'a cift tikla,
UAC'i onayla. YENI-EKLENENLER.txt doluysa bu dosyayi Codex'e goster; Codex
gercekten yeni olanlari cevirip, kasitli olarak birakmak istediklerini
bilinen-ingilizce.json'a ekleyerek raporu kalici olarak temizler.
"""
import ast, io, json, glob, hashlib, base64, subprocess, shutil, os, sys, re, time
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
_T_START = time.perf_counter()
subprocess.run(['powershell', '-NoProfile', '-Command', 'Get-Process Cursor -ErrorAction SilentlyContinue | Stop-Process -Force'], capture_output=True)
APP = r'C:\Program Files\cursor\resources\app'
FILES = {
    'nls.messages.json': APP + r'\out\nls.messages.json',
    'workbench.desktop.main.js': APP + r'\out\vs\workbench\workbench.desktop.main.js',
    'workbench.glass.main.js': APP + r'\out\vs\workbench\workbench.glass.main.js',
    'cursor-agent-exec-main.js': APP + r'\extensions\cursor-agent-exec\dist\main.js',
    'cursor-agent-host-main.js': APP + r'\extensions\cursor-agent-host\dist\main.js',
    'workbench.anysphere-ui-automations.js': APP + r'\out\vs\workbench\workbench.anysphere-ui-automations.js',
    'main.js': APP + r'\out\main.js',
    'product.json': APP + r'\product.json',
}
_OPTIONAL_FILES = {
    'cursor-local-agent-runtime-main.js': APP + r'\extensions\cursor-local-agent-runtime\dist\main.js',
    'workbench.anysphere-ui.js': APP + r'\out\vs\workbench\workbench.anysphere-ui.js',
    'workbench.xai-commerce-prepaid.js': APP + r'\out\vs\workbench\workbench.xai-commerce-prepaid.js',
    'cursor-agent-worker-main.js': APP + r'\extensions\cursor-agent-worker\dist\main.js',
    'cursor-agent-host-daemon.cjs': APP + r'\extensions\cursor-agent-host\dist\agent-host-daemon\dist\bin\daemon.cjs',
}
for _opt_k, _opt_dst in _OPTIONAL_FILES.items():
    if os.path.exists(_opt_dst):
        FILES[_opt_k] = _opt_dst

# Turkce dil paketi etkinken Electron, ana NLS dosyasi yerine kullanici
# profilindeki derlenmis dil onbellegini okur. Bu dosya yamalanmazsa Program
# Files altindaki NLS dogru olsa bile File/Edit/View gibi ana menuler Ingilizce
# kalir. Kurulu commit'e ait etkin onbellegi dagitim listesine dahil et.
_product_boot = json.load(io.open(FILES['product.json'], encoding='utf-8'))
_commit = _product_boot.get('commit')
CACHE_NLS_TARGET = None
CACHE_NLS_ROOT_TARGET = None
if _commit:
    _clp_base = os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming', 'Cursor', 'clp')
    _tr_parents = glob.glob(os.path.join(_clp_base, '*.tr'))
    if _tr_parents:
        _commit_dir = os.path.join(_tr_parents[0], _commit)
        os.makedirs(_commit_dir, exist_ok=True)
        CACHE_NLS_TARGET = os.path.join(_commit_dir, 'nls.messages.json')
        FILES['nls.cache.messages.json'] = CACHE_NLS_TARGET
        CACHE_NLS_ROOT_TARGET = os.path.join(_tr_parents[0], 'nls.messages.json')
        FILES['nls.cache.root.messages.json'] = CACHE_NLS_ROOT_TARGET
        if not os.path.exists(CACHE_NLS_TARGET) and os.path.exists(FILES['nls.messages.json']):
            shutil.copy2(FILES['nls.messages.json'], CACHE_NLS_TARGET)
        if not os.path.exists(CACHE_NLS_ROOT_TARGET) and os.path.exists(FILES['nls.messages.json']):
            shutil.copy2(FILES['nls.messages.json'], CACHE_NLS_ROOT_TARGET)
BUNDLE_FILES = ['workbench.desktop.main.js', 'workbench.glass.main.js']
RUNTIME_FILES = BUNDLE_FILES + [
    f for f in (
        'cursor-agent-exec-main.js',
        'cursor-agent-host-main.js',
        'cursor-agent-host-daemon.cjs',
        'cursor-agent-worker-main.js',
        'cursor-local-agent-runtime-main.js',
        'main.js',
        'workbench.anysphere-ui-automations.js',
        'workbench.anysphere-ui.js',
        'workbench.xai-commerce-prepaid.js',
    ) if f in FILES
]
PATCH_SCRIPTS = ['patch_fixes.py', 'patch_glass2.py', 'patch_settings.py', 'patch_dropdowns.py',
                  'patch_extensions.py', 'patch_localized_calls.py', 'patch_values.py', 'patch_extra.py',
                  'patch_cursor_ui_tm.py', 'patch_settings_gaps.py', 'patch_statusbar_stats.py', 'patch_help_menu_labels.py',
                  'patch_remaining_ui.py',
                  'fix_all_corrupt_and_gaps.py', 'patch_steer_and_behavior.py', 'patch_hook_tip.py',
                  'patch_tool_labels.py', 'patch_main_process.py',
                  'patch_glass_nls.py', 'patch_automations.py']


def _build_trie_regex(keys):
    trie = {}
    for k in keys:
        if not k:
            continue
        node = trie
        for ch in k:
            node = node.setdefault(ch, {})
        node[''] = True

    def _emit(node):
        has_end = '' in node
        children = [(c, v) for c, v in node.items() if c != '']
        if not children:
            return ''
        parts = []
        for c, v in sorted(children):
            buf = [re.escape(c)]
            cur = v
            while '' not in cur and len(cur) == 1:
                nc, nv = next(iter(cur.items()))
                buf.append(re.escape(nc))
                cur = nv
            sub = _emit(cur)
            parts.append(''.join(buf) + sub)
        body = parts[0] if len(parts) == 1 else '(?:' + '|'.join(parts) + ')'
        if has_end:
            return '(?:' + body + ')?'
        return body

    return re.compile(_emit(trie)) if trie else None


def _apply_trie_map(text, mp):
    if not mp:
        return text, 0
    buckets = {'"': {}, '`': {}, 'other': {}}
    for k, v in mp.items():
        if not k:
            continue
        bkey = k[0] if k[0] in ('"', '`') else 'other'
        buckets[bkey][k] = v
    total = 0
    for bkey in ('"', '`', 'other'):
        sub = buckets[bkey]
        if not sub:
            continue
        rx = _build_trie_regex(sub.keys())
        hits = [0]

        def _repl(m, _sub=sub, _h=hits):
            _h[0] += 1
            return _sub[m.group(0)]

        text = rx.sub(_repl, text)
        total += hits[0]
    return text, total


def _extract_ast_assign(path, var_names):
    tree = ast.parse(io.open(path, encoding='utf-8').read(), filename=path)
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in var_names:
                out[name] = ast.literal_eval(node.value)
    return out
report = []
OVERLAY_MARKERS = [
    'CURSOR_TR_UI_PATCH_V5', 'CURSOR_TR_UI_EXPANSION_V1',
    'CURSOR_TR_IDE_SURFACE_V1', 'CURSOR_TR_IDE_SURFACE_V2',
    'CURSOR_TR_SMALL_DIALOGS_V1', 'CURSOR_TR_SETTINGS_V1',
    'CURSOR_TR_SETTINGS_V2',
]


def log(msg):
    print(msg)
    report.append(msg)


# --- yardimci: bundle icindeki cevrilebilir metin adaylarini cikar -----------
PROPS = ['label', 'title', 'placeholder', 'tooltip', 'heading', 'header', 'subtitle',
         'emptyMessage', 'buttonLabel', 'primaryButtonLabel', 'secondaryButtonLabel',
         'confirmLabel', 'cancelLabel', 'okLabel', 'message', 'detail', 'children',
         'text', 'ariaLabel', 'description',
         'loading', 'completed', 'done', 'active', 'action', 'created', 'deleted',
         'edited', 'loadingAction', 'completedAction']
PROP_RE = re.compile(
    r'(?:(?:"aria-label")|\b(?:' + '|'.join(PROPS) +
    r')):(["\'`])([^"\'`\\$\n\r]{2,180})\1'
)
COMP_PROP_RE = re.compile(r'\{\[[a-zA-Z0-9_$]+\]:(["\'`])([^"\'`\\$\n\r]{2,180})\1\}')
RUNTIME_UI_RE = re.compile(r'\{id:"[a-z_]+",label:"([^"\\]{2,180})"\}')
LOCALIZED_CALL_RE = re.compile(r'De\((\d+),("(?:\\.|[^"\\])*")')
TR_CHARS = re.compile('[çğıöşüÇĞİÖŞÜ]')
BAD = re.compile(r'[{}$<>=\\]|https?:|^[a-z0-9_.:/@#-]+$|^\d+$|^[A-Z0-9_ /:-]+$')
EN_WORD = re.compile(
    r'\b(?:[A-Za-z]+(?:ing|ed|tion|ment|ally|able|ness)|the|to|of|and|for|or|a|an|is|are|be|'
    r'will|can|not|no|yes|all|new|this|that|your|you|with|from|when|how|what|where|use|used|'
    r'show|hide|open|close|set|get|run|add|remove|more|less|on|off|in|out|up|down|by|as|at|it|'
    r'if|do|does|has|have|was|were|only|also|may|please|try|again|now|here|there|other|each|'
    r'any|some|most|least|first|last|next|back|failed|success|error|warning|loading|done|'
    r'ready|active)\b', re.I)


def _build_tr_filter_sets():
    import patch_molten as _pm
    import patch_tool_labels as _ptl
    u = _pm._load_unified_en_tr_dict()
    tr_vals = set(u.values()) | set(_ptl.STATE_ACTION_MAP.values()) | set(_ptl.COMPUTED_PROP_MAP.values())
    tr_w = set()
    en_w = set()
    for k, v in u.items():
        for w in re.findall(r'[A-Za-z]{2,}', k):
            en_w.add(w.lower())
        for w in re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü]{2,}', v):
            tr_w.add(w.lower())
    return tr_vals, (tr_w - en_w)


_KNOWN_TR_VALS, _PURE_TR_WORDS = None, None


def _is_untranslated_ui_candidate(v):
    global _KNOWN_TR_VALS, _PURE_TR_WORDS
    if _KNOWN_TR_VALS is None:
        _KNOWN_TR_VALS, _PURE_TR_WORDS = _build_tr_filter_sets()
    vc = v.replace('&&', '').strip()
    if len(vc) < 2 or TR_CHARS.search(vc) or BAD.search(vc):
        return False
    if v in _KNOWN_TR_VALS or vc in _KNOWN_TR_VALS:
        return False
    if not vc[0].isupper() or not re.search(r'[a-z]{2}', vc):
        return False
    if ' ' not in vc and re.search(r'[a-z][A-Z]|[0-9_./-]', vc):
        return False
    words = [w.lower() for w in re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü]{2,}', vc)]
    if any(w in _PURE_TR_WORDS for w in words):
        return False
    return True


_TPL_KNOWN_CACHE = None


def extract_candidates(text):
    """Bundle ve Molten metninden EN_WORD filtresine takilmadan tum Ingilizce gorunen
    UI prop, computed prop ve ${...} template literal adaylarini cikarir."""
    global _TPL_KNOWN_CACHE
    out = set()
    for m in PROP_RE.finditer(text):
        v = m.group(2)
        if _is_untranslated_ui_candidate(v):
            out.add(v)
    for m in COMP_PROP_RE.finditer(text):
        v = m.group(2)
        if _is_untranslated_ui_candidate(v):
            out.add(v)
    try:
        import patch_molten as _pm_tpl
        if _TPL_KNOWN_CACHE is None:
            _TPL_KNOWN_CACHE = _pm_tpl._load_template_tr_dict()
        for m in _pm_tpl._TPL_LITERAL_RE.finditer(text):
            raw = m.group(1)
            if "${" not in raw:
                continue
            norm, _ = _pm_tpl.normalize_template_literal(raw)
            if norm and norm not in _TPL_KNOWN_CACHE and _is_untranslated_ui_candidate(re.sub(r'\{\d+\}', 'X', norm)):
                out.add(norm)
    except Exception:
        pass
    return out


# === 0) Guvenlik, surum tespiti + yedek =======================================
# Calisan Cursor dosyalari kopyalama sirasinda kilitleyebilir ve yarim kurulum
# birakabilir. Sessizce devam etmek yerine en basta dur.
_force_mode = '--force' in sys.argv
running = subprocess.run(
    ['tasklist', '/FI', 'IMAGENAME eq Cursor.exe', '/NH'],
    capture_output=True, text=True, errors='replace'
).stdout.lower()
if 'cursor.exe' in running and not _force_mode:
    log('HATA: Cursor halen calisiyor. Ana pencereyi ve Ajanlar Penceresini kapatip tekrar calistir.')
    io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
    sys.exit(2)
elif 'cursor.exe' in running and _force_mode:
    log('UYARI: Cursor.exe hala gorunuyor, --force ile devam ediliyor...')

# product.json kimi Cursor surumlerinde geride kalabiliyor. Kurulu uygulamanin
# gercek paket surumu resources/app/package.json icindedir.
package_json = os.path.join(APP, 'package.json')
if os.path.exists(package_json):
    ver = json.load(io.open(package_json, encoding='utf-8')).get('version', 'bilinmiyor')
else:
    ver = json.load(io.open(FILES['product.json'], encoding='utf-8')).get('version', 'bilinmiyor')
log('Cursor surumu: %s' % ver)
live_has_overlay = any(marker in io.open(FILES[BUNDLE_FILES[0]], encoding='utf-8').read()
                       for marker in OVERLAY_MARKERS)
snapdir = ('referans-yamali-' if live_has_overlay else 'orijinal-') + ver
if not os.path.isdir(snapdir):
    os.makedirs(snapdir)
    for name, src in FILES.items():
        shutil.copy2(src, os.path.join(snapdir, name))
    log('Bu surumun orijinal dosyalari yedeklendi: %s/' % snapdir)

# Ayni Cursor surumunde yama tekrar calistirildiginda canli (zaten yamali)
# dosyalari yeniden taban almak cevirileri katmanlandirir ve kaynak Ingilizce
# metinleri kaybettirir. Varsa bu surumun ilk temiz arsivinden her seferinde
# sifirdan uret. Eski surumlerden kalan referans-yamali arsivleri yalnizca temiz
# arsiv bulunmadiginda geriye donuk uyumluluk icin kullanilir.
clean_snapdir = 'orijinal-' + ver
base_snapdir = clean_snapdir if os.path.isdir(clean_snapdir) else snapdir
for name, src in FILES.items():
    archived_source = os.path.join(base_snapdir, name)
    shutil.copy2(archived_source if os.path.exists(archived_source) else src, name)
log('Yama tabani: %s/' % base_snapdir)

# Cursor guncellemesi bundle sonuna eklenen canli DOM ceviri katmanlarini siler.
# Son basarili ceviriden yedi imzali blogu geri ekle. Kismi imza durumu guvenli
# degildir; ayni blogu iki kez eklemek yerine kurulumu durdururuz.
archive_dir = 'ceviri-son-hali'
overlay_suffixes = {}
bundles = {}
_live_collector_marker = '/* CURSOR_TR_LIVE_COLLECTOR_V1 */'
for fname in BUNDLE_FILES:
    current = io.open(fname, encoding='utf-8').read()
    present = [m for m in OVERLAY_MARKERS if m in current]
    if 0 < len(present) < len(OVERLAY_MARKERS):
        log('HATA: %s icinde dinamik yama imzalari eksik/kismi (%d/%d).' %
            (fname, len(present), len(OVERLAY_MARKERS)))
        io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
        sys.exit(3)
    if not present:
        archived = os.path.join(archive_dir, fname)
        if not os.path.exists(archived):
            log('HATA: Dinamik yama arsivi bulunamadi: %s' % archived)
            io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
            sys.exit(3)
        overlay_source = io.open(archived, encoding='utf-8').read()
        starts = [overlay_source.find('/* ' + m + ' */') for m in OVERLAY_MARKERS]
        if any(i < 0 for i in starts):
            log('HATA: Arsivde yedi dinamik yama imzasinin tamami yok: %s' % archived)
            io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
            sys.exit(3)
        suf = overlay_source[min(starts):]
        if _live_collector_marker in suf:
            suf = suf[:suf.index(_live_collector_marker)].rstrip()
        overlay_suffixes[fname] = suf
        bundles[fname] = current.rstrip()
        io.open(fname, 'w', encoding='utf-8', newline='').write(bundles[fname])
        log('%s: dinamik UI katmanlari arsivden alindi ve statik yamalardan korundu' % fname)
    else:
        starts = [current.find('/* ' + m + ' */') for m in OVERLAY_MARKERS]
        suf = current[min(starts):]
        if _live_collector_marker in suf:
            suf = suf[:suf.index(_live_collector_marker)].rstrip()
        overlay_suffixes[fname] = suf
        bundles[fname] = current[:min(starts)].rstrip()
        io.open(fname, 'w', encoding='utf-8', newline='').write(bundles[fname])
        log('%s: mevcut dinamik UI katmanlari statik yamalardan korundu' % fname)

# === 1) NLS: resmi dil paketi + ozel ceviri bellegi ==========================
# Cursor/VS Code guncellemeleri nls.messages.json dizisinin sirasini ve icerigini
# degistirebilir. Yalnizca Ingilizce metne gore esleme yapmak, yeni surumde ana
# menu gibi temel metinleri yeniden Ingilizce birakiyordu. Resmi Turkce dil
# paketini nls.keys.json icindeki (modul, anahtar) eslesmesiyle uygula; ardindan
# bizim ozel ceviri bellegimiz ayni Ingilizce kaynak metin uzerinden onu ezsin.
tm = json.load(io.open('nls-tm.json', encoding='utf-8'))
from patch_remaining_ui import NLS_REQUIRED
tm.update(NLS_REQUIRED)
msgs = json.load(io.open('nls.messages.json', encoding='utf-8'))
source_msgs = list(msgs)

keys_path = os.path.join(APP, 'out', 'nls.keys.json')
langpack_pattern = os.path.join(os.path.expanduser('~'), '.cursor', 'extensions',
                                'ms-ceintl.vscode-language-pack-tr-*',
                                'translations', 'main.i18n.json')
langpacks = glob.glob(langpack_pattern)
official_hit = 0
official_skipped = 0
if os.path.exists(keys_path) and langpacks:
    langpack_path = max(langpacks, key=os.path.getmtime)
    keys_data = json.load(io.open(keys_path, encoding='utf-8'))
    official = json.load(io.open(langpack_path, encoding='utf-8')).get('contents', {})
    expected = sum(len(names) for _, names in keys_data)
    if expected != len(msgs):
        log('HATA: nls.keys.json ile nls.messages.json uzunluklari uyusmuyor (%d/%d).' %
            (expected, len(msgs)))
        io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
        sys.exit(3)
    index = 0
    placeholder_re = re.compile(r'\{\d+\}')
    for module, names in keys_data:
        module_translations = (
            official.get(module)
            or official.get(module.replace('.view.', '.'))
            or official.get(module.replace('electron-sandbox', 'electron-browser'))
            or official.get(module.replace('.view.', '.').replace('electron-sandbox', 'electron-browser'))
            or {}
        )
        for name in names:
            translated = module_translations.get(name)
            if isinstance(translated, str):
                source_placeholders = sorted(placeholder_re.findall(source_msgs[index]))
                translated_placeholders = sorted(placeholder_re.findall(translated))
                if source_placeholders == translated_placeholders:
                    msgs[index] = translated
                    official_hit += 1
                else:
                    official_skipped += 1
            index += 1
    log('Resmi Turkce dil paketi: %d metin uygulandi, %d yer tutucu uyusmazligi atlandi (%s)' %
        (official_hit, official_skipped, os.path.basename(os.path.dirname(os.path.dirname(langpack_path)))))
else:
    log('UYARI: Resmi Turkce dil paketi veya nls.keys.json bulunamadi; yalnizca ozel bellek uygulanacak.')

hit = 0
for i, source in enumerate(source_msgs):
    if isinstance(source, str) and source in tm:
        msgs[i] = tm[source]
        hit += 1
json.dump(msgs, io.open('nls.messages.json.new', 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))
json.load(io.open('nls.messages.json.new', encoding='utf-8'))  # dogrulama
os.replace('nls.messages.json.new', 'nls.messages.json')
if CACHE_NLS_TARGET:
    shutil.copy2('nls.messages.json', 'nls.cache.messages.json')
    log('Etkin Cursor NLS onbellegi de yamaya dahil edildi: %s' % CACHE_NLS_TARGET)
if CACHE_NLS_ROOT_TARGET:
    shutil.copy2('nls.messages.json', 'nls.cache.root.messages.json')
    log('Kok Cursor NLS onbellegi de yamaya dahil edildi: %s' % CACHE_NLS_ROOT_TARGET)
if not CACHE_NLS_TARGET and not CACHE_NLS_ROOT_TARGET:
    log('UYARI: Etkin Cursor NLS onbellegi bulunamadi; Cursor bir kez acildiktan sonra yama tekrar calistirilmalidir.')
log('Ozel NLS bellegi: %d metin uygulandi (bellek: %d girdi)' % (hit, len(tm)))

# === 2) Bundle prop haritalari (tr2/m*.json) + Prop-Bagimsiz Ortak Sozluk =====
import patch_molten as _pm_unified
_unified_ui_dict = _pm_unified._load_unified_en_tr_dict()

maps = {}
_tr2_props = set()
for f in sorted(glob.glob('tr2/m*.json')):
    for k, v in json.load(io.open(f, encoding='utf-8')).items():
        prop, old = k.split('\t', 1)
        if (prop, old) in _pm_unified.PROTECTED_PROP_LOGIC_PAIRS:
            continue
        p_tok = '"aria-label"' if prop == 'aria-label' else prop
        _tr2_props.add(p_tok)
        key = p_tok + ':"' + old + '"'
        maps[key] = p_tok + ':"' + v + '"'

_tr2_non_aria = [re.escape(p) for p in sorted(_tr2_props) if p != '"aria-label"']
_tr2_pat_parts = ([r'"aria-label"'] if '"aria-label"' in _tr2_props else []) + (
    [r'\b(?:' + '|'.join(_tr2_non_aria) + r')'] if _tr2_non_aria else []
)
_tr2_re = re.compile(r'(?:' + '|'.join(_tr2_pat_parts) + r'):"(?:\\.|[^"\\\n\r]){1,260}"') if _tr2_pat_parts else None

for fname in BUNDLE_FILES:
    s = bundles[fname]
    n = 0
    matched_keys = set()
    if _tr2_re and maps:
        _hits = [0]

        def _repl_tr2(m):
            mk = m.group(0)
            rep = maps.get(mk)
            if rep is not None:
                matched_keys.add(mk)
                _hits[0] += 1
                return rep
            return mk

        s = _tr2_re.sub(_repl_tr2, s)
        n = _hits[0]
    miss = len(maps) - len(matched_keys)
    s, u_hits = _pm_unified.patch_bundle_unified_props(s, _unified_ui_dict)
    bundles[fname] = s
    log('%s: prop haritasindan %d degisim + ortak sozlukten %d degisim (%d kalip bu surumde bulunamadi)' % (fname, n, u_hits, miss))

# === 3) Baglamli ozel yamalar (bellek-ici boru hatti + paralel) ================
_NON_WB_SCRIPTS = {'patch_extensions.py', 'patch_main_process.py', 'patch_glass_nls.py', 'patch_automations.py'}
_bg_procs = {}
for _sc in PATCH_SCRIPTS:
    if _sc in _NON_WB_SCRIPTS and os.path.exists(_sc):
        _bg_procs[_sc] = subprocess.Popen(
            [sys.executable, '-X', 'utf8', _sc],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8', errors='replace'
        )


def _flush_bundles():
    for _fn in BUNDLE_FILES:
        io.open(_fn, 'w', encoding='utf-8', newline='').write(bundles[_fn])


def _reload_bundles():
    for _fn in BUNDLE_FILES:
        bundles[_fn] = io.open(_fn, encoding='utf-8').read()


def _run_subprocess_script(script):
    r = subprocess.run([sys.executable, '-X', 'utf8', script], capture_output=True, encoding='utf-8', errors='replace')
    log('%s -> %s' % (script, (r.stdout or r.stderr).strip().replace('\n', ' | ')))
    if r.returncode != 0:
        log('HATA: %s basarisiz oldu (kod %d). Kurulum iptal.' % (script, r.returncode))
        io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
        sys.exit(4)


_dirty_on_disk = False
_glass_translations = None
for script in PATCH_SCRIPTS:
    if not os.path.exists(script) or script in _NON_WB_SCRIPTS:
        continue
    if script == 'patch_fixes.py':
        import patch_fixes as _pf
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c = _pf.patch_text(bundles[_fn])
            _parts.append(f'{_fn} degisim: {_c}')
        log('patch_fixes.py -> ' + ' | '.join(_parts))
    elif script == 'patch_glass2.py':
        try:
            _ast_g2 = _extract_ast_assign(script, {'full', 'short_pairs'})
            _g2_map = {'"' + a + '"': '"' + b + '"' for a, b in _ast_g2['full'].items()}
            for _key in ['label:', 'title:', '"aria-label":', 'placeholder:', 'sectionTitle:', 'heading:', 'emptyMessage:', 'tooltip:']:
                for _a, _b in _ast_g2['short_pairs']:
                    _g2_map[_key + '"' + _a + '"'] = _key + '"' + _b + '"'
            _parts = []
            for _fn in ['workbench.glass.main.js', 'workbench.desktop.main.js']:
                bundles[_fn], _c = _apply_trie_map(bundles[_fn], _g2_map)
                _parts.append(f'{_fn} degisim: {_c}')
            log('patch_glass2.py -> ' + ' | '.join(_parts))
        except Exception:
            _flush_bundles()
            _run_subprocess_script(script)
            _reload_bundles()
    elif script == 'patch_settings.py':
        import patch_settings as _ps
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c = _ps.patch_text(bundles[_fn])
            _parts.append(f'{_fn} degisim: {_c}')
        log('patch_settings.py -> ' + ' | '.join(_parts))
    elif script == 'patch_dropdowns.py':
        try:
            _ast_dd = _extract_ast_assign(script, {'reps'})
            _dd_map = dict(_ast_dd['reps'])
            _parts = []
            for _fn in BUNDLE_FILES:
                bundles[_fn], _c = _apply_trie_map(bundles[_fn], _dd_map)
                _parts.append(f'{_fn} degisim: {_c}')
            log('patch_dropdowns.py -> ' + ' | '.join(_parts))
        except Exception:
            _flush_bundles()
            _run_subprocess_script(script)
            _reload_bundles()
    elif script == 'patch_localized_calls.py':
        import patch_localized_calls as _plc
        _parts = []
        for _fn in BUNDLE_FILES:
            _cnt = [0]

            def _repl_de(match, _c=_cnt):
                _idx = int(match.group(1))
                try:
                    _fb = json.loads(match.group(2))
                except Exception:
                    return match.group(0)
                _tr = None
                if _fb in _plc.CUSTOM:
                    _tr = _plc.CUSTOM[_fb]
                elif _fb in _plc.CUSTOM.values():
                    return match.group(0)
                elif _idx < len(msgs) and isinstance(msgs[_idx], str) and msgs[_idx] != _fb:
                    _tr = msgs[_idx]
                if not _tr or _plc.PLACEHOLDER_RE.findall(_fb) != _plc.PLACEHOLDER_RE.findall(_tr):
                    return match.group(0)
                _c[0] += 1
                return 'De(%d,%s' % (_idx, json.dumps(_tr, ensure_ascii=False))

            bundles[_fn] = _plc.CALL_RE.sub(_repl_de, bundles[_fn])
            _parts.append(f'{_fn} degisim: {_cnt[0]}')
        log('patch_localized_calls.py -> ' + ' | '.join(_parts))
    elif script == 'patch_values.py':
        import patch_values as _pv
        _pv_map = {'value:"%s",original:"' % k: 'value:"%s",original:"' % v for k, v in _pv.TR.items()}
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c = _apply_trie_map(bundles[_fn], _pv_map)
            _parts.append(f'{_fn} degisim: {_c}')
        log('patch_values.py -> ' + ' | '.join(_parts))
    elif script == 'patch_extra.py':
        import patch_extra as _pe
        _pe_map = {'"%s"' % k: '"%s"' % v for k, v in _pe.TR.items()}
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c = _apply_trie_map(bundles[_fn], _pe_map)
            _parts.append(f'{_fn} degisim: {_c}')
        log('patch_extra.py -> ' + ' | '.join(_parts))
    elif script == 'patch_cursor_ui_tm.py':
        import patch_cursor_ui_tm as _pcut
        if _glass_translations is None:
            _glass_translations = json.load(io.open('cursor-ui-tm.json', encoding='utf-8'))
        _parts = []
        for _fn in BUNDLE_FILES:
            _chg = [0]

            def _repl_cui(match, _c=_chg):
                try:
                    _en = json.loads(match.group('value'))
                except (TypeError, ValueError):
                    return match.group(0)
                _pr = match.group('prop')
                if (_pr, _en) in _pcut.PROTECTED_PROP_LOGIC_PAIRS:
                    return match.group(0)
                _tr = _glass_translations.get(_en)
                if not isinstance(_tr, str) or _tr == _en:
                    return match.group(0)
                _c[0] += 1
                return match.group('prefix') + json.dumps(_tr, ensure_ascii=False)

            bundles[_fn] = _pcut.VISIBLE_VALUE_RE.sub(_repl_cui, bundles[_fn])
            _parts.append(f'{_fn}: {_chg[0]} gorunur Cursor UI metni cevrildi')
        log('patch_cursor_ui_tm.py -> ' + ' | '.join(_parts))
    elif script == 'patch_settings_gaps.py':
        import patch_settings_gaps as _psg
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c1 = _apply_trie_map(bundles[_fn], _psg.REPLACEMENTS)
            bundles[_fn], _c2 = _psg.patch_runtime_text_sources(bundles[_fn])
            _parts.append(f'{_fn}: {_c1 + _c2} ayarlar arayuzu metni cevrildi')
        log('patch_settings_gaps.py -> ' + ' | '.join(_parts))
    elif script == 'patch_statusbar_stats.py':
        import patch_statusbar_stats as _pss
        _pss_map = dict(_pss.REPLACEMENTS)
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c = _apply_trie_map(bundles[_fn], _pss_map)
            _parts.append(f'{_fn}: {_c} durum cubugu metni cevrildi')
        log('patch_statusbar_stats.py -> ' + ' | '.join(_parts))
    elif script == 'patch_help_menu_labels.py':
        import patch_help_menu_labels as _phm
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c = _apply_trie_map(bundles[_fn], _phm.REPLACEMENTS)
            _parts.append(f'{_fn}: {_c} Yardim menusu etiketi cevrildi')
        log('patch_help_menu_labels.py -> ' + ' | '.join(_parts))
    elif script == 'patch_remaining_ui.py':
        import patch_remaining_ui as _pru
        _rem_dir_map = {}
        for _src, _tr in _pru.DIRECT_MAP.items():
            for _q in ('"', "'"):
                _rem_dir_map[_q + _src + _q] = _q + _tr + _q
        _rem_dir_map.update(_pru.RAW_REPLACEMENTS)
        _enum_pat = re.compile(
            r'(\b([A-Za-z_$][\w$]*)\[\2\.(Low|Medium|High)=\d+\]=)"(?:Düşük|Orta|Yüksek)"'
        )
        _parts = []
        _total_rem = 0
        for _fn in BUNDLE_FILES:
            _txt = bundles[_fn]
            _txt, _c1 = _pru.visible_re.subn(
                lambda m: m.group(0) if (m.group('prop'), m.group(4)) in _pru._PM_PROTECTED else m.group(1) + m.group(3) + _pru.MAP[m.group(4)] + m.group(3),
                _txt,
            )
            _txt, _c2 = _apply_trie_map(_txt, _rem_dir_map)
            _txt, _c3 = _enum_pat.subn(lambda m: m.group(1) + '"' + m.group(3) + '"', _txt)
            bundles[_fn] = _txt
            _tot = _c1 + _c2 + _c3
            _total_rem += _tot
            _parts.append(f'{_fn}: {_tot} kalan UI metni cevrildi')
        for _dep_sc in ('patch_glass_nls.py', 'patch_extensions.py'):
            _dep_proc = _bg_procs.pop(_dep_sc, None)
            if _dep_proc is not None:
                _dout, _derr = _dep_proc.communicate()
                log('%s -> %s' % (_dep_sc, (_dout or _derr).strip().replace('\n', ' | ')))
                if _dep_proc.returncode != 0:
                    log('HATA: %s basarisiz oldu (kod %d). Kurulum iptal.' % (_dep_sc, _dep_proc.returncode))
                    io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
                    sys.exit(4)
        for _fn in ('nls.messages.json', 'nls.cache.messages.json', 'cursor-agent-exec-main.js', 'cursor-local-agent-runtime-main.js'):
            if not os.path.exists(_fn):
                continue
            _txt = io.open(_fn, encoding='utf-8').read()
            _txt, _c1 = _pru.visible_re.subn(
                lambda m: m.group(0) if (m.group('prop'), m.group(4)) in _pru._PM_PROTECTED else m.group(1) + m.group(3) + _pru.MAP[m.group(4)] + m.group(3),
                _txt,
            )
            _txt, _c2 = _apply_trie_map(_txt, _rem_dir_map)
            _txt, _c3 = _enum_pat.subn(lambda m: m.group(1) + '"' + m.group(3) + '"', _txt)
            _tot = _c1 + _c2 + _c3
            if _tot:
                io.open(_fn, 'w', encoding='utf-8', newline='').write(_txt)
            _total_rem += _tot
            _parts.append(f'{_fn}: {_tot} kalan UI metni cevrildi')
        log('patch_remaining_ui.py -> ' + ' | '.join(_parts) + f' | Toplam: {_total_rem}')
    elif script == 'fix_all_corrupt_and_gaps.py':
        import fix_all_corrupt_and_gaps as _fcg
        bundles['workbench.glass.main.js'], bundles['workbench.desktop.main.js'], _gm, _dm = _fcg.patch_texts(
            bundles['workbench.glass.main.js'], bundles['workbench.desktop.main.js'], verbose=False
        )
        log(f'fix_all_corrupt_and_gaps.py -> Glass={_gm}, Desktop={_dm}')
    elif script == 'patch_tool_labels.py':
        import patch_tool_labels as _ptl
        _parts = []
        for _fn in BUNDLE_FILES:
            bundles[_fn], _c = _ptl.patch_text(bundles[_fn])
            _parts.append(f'{_fn}: {_c}')
        log('patch_tool_labels.py -> ' + ' | '.join(_parts))
    else:
        _flush_bundles()
        _run_subprocess_script(script)
        _reload_bundles()

for _sc, _proc in _bg_procs.items():
    _out, _err = _proc.communicate()
    log('%s -> %s' % (_sc, (_out or _err).strip().replace('\n', ' | ')))
    if _proc.returncode != 0:
        log('HATA: %s basarisiz oldu (kod %d). Kurulum iptal.' % (_sc, _proc.returncode))
        io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
        sys.exit(4)

# Statik yamalar tamamlandiktan sonra korunan DOM katmanlarini degismeden geri
# ekle. Menu katmani en son kendi temiz sablonunu kurar.
for fname in BUNDLE_FILES:
    bundles[fname] = bundles[fname].rstrip() + '\n\n' + overlay_suffixes[fname].lstrip()

if os.path.exists('patch_menu_gaps.py'):
    import patch_menu_gaps as _pmg
    _marker_token = '/* ' + _pmg.MARKER + ' */'
    _pmg_parts = []
    for fname in BUNDLE_FILES:
        _original = bundles[fname]
        _text = _original
        _marker_at = _text.find(_marker_token)
        if _marker_at >= 0:
            _text = _text[:_marker_at].rstrip()
        _core_positions = [p for p in (_text.find('/* ' + m + ' */') for m in _pmg.CORE_MARKERS) if p >= 0]
        if _core_positions:
            _core_at = min(_core_positions)
            _prefix, _core_suffix = _text[:_core_at].rstrip(), _text[_core_at:]
            _tip_selector = '.glass-empty-state-rotating-tips__text, .glass-empty-state-rotating-tips__content, .glass-empty-state-rotating-tips, [data-component="glass-empty-state-rotating-tips"], .agent-panel-empty-state-footer-region'
            for _oc, _nc in (
                ('element?.matches?.(".glass-empty-state-rotating-tips__text")', f'element?.matches?.("{_tip_selector}")'),
                ('element?.closest?.(".glass-empty-state-rotating-tips__text")', f'element?.closest?.("{_tip_selector}")'),
                ('querySelectorAll?.(".glass-empty-state-rotating-tips__text")', f'querySelectorAll?.("{_tip_selector}")'),
                ('document.querySelectorAll(".glass-empty-state-rotating-tips__text")', f'document.querySelectorAll("{_tip_selector}")'),
            ):
                _core_suffix = _core_suffix.replace(_oc, _nc)
            _core_suffix = _core_suffix.replace('["No repos", "Depo yok"]', '["No repos", "Depo Yok"]')
            _core_suffix = _core_suffix.replace('["No environments", "Ortam yok"]', '["No environments", "Ortam Yok"]')
            if 'find a prior conversation' not in _core_suffix:
                _core_suffix = _core_suffix.replace(
                    'let translated = translations.get(key);',
                    'let translated = translations.get(key);\n    if (!translated && /(?:Ask|Search|Sor)\\s+Cursor to find a prior conversation/i.test(key)) translated = "Önceki bir konuşmayı bulmak için Cursor\\\'a sorun veya konuşmalar genelinde özetleyin";'
                )
            _core_suffix = re.sub(
                r'(?:[ \t]*if \(!translated && /\^\(\?:Agent\|Ajan\) skills help you customize Cursor for your workflows/i\.test\(key\)\) translated = "Ajan becerileri Cursor\\\'u iş akışlarınıza göre özelleştirmenize yardımcı olur — başlamak için /create-skill kullanın";\r?\n){2,}',
                '    if (!translated && /^(?:Agent|Ajan) skills help you customize Cursor for your workflows/i.test(key)) translated = "Ajan becerileri Cursor\\\'u iş akışlarınıza göre özelleştirmenize yardımcı olur — başlamak için /create-skill kullanın";\n',
                _core_suffix,
            )
            if 'skills help you customize Cursor for your workflows' not in _core_suffix:
                _core_suffix = _core_suffix.replace(
                    'let translated = translations.get(key);',
                    'let translated = translations.get(key);\n    if (!translated && /^(?:Agent|Ajan) skills help you customize Cursor for your workflows/i.test(key)) translated = "Ajan becerileri Cursor\\\'u iş akışlarınıza göre özelleştirmenize yardımcı olur — başlamak için /create-skill kullanın";'
                )
            if 'Voice mode lets you dictate better prompts for your agents/i.test(key)' not in _core_suffix:
                _core_suffix = _core_suffix.replace(
                    'if (!translated) {\n      const command = key.match(/(\\/[A-Za-z0-9_-]+)/)?.[1];',
                    'if (!translated && /^Voice mode lets you dictate better prompts for your agents/i.test(key)) translated = "Ses modu, ajanlarınız için daha iyi istemleri dikte etmenizi sağlar";\n    if (!translated) {\n      const command = key.match(/(\\/[A-Za-z0-9_-]+)/)?.[1];'
                )
            if '({"/review":' not in _core_suffix:
                _core_suffix = _core_suffix.replace(
                    'translated = `${command} komutunu kullanın`;',
                    'translated = ({"/review":"/review ile değişikliklerinizi ajan destekli kod incelemesinden geçirin","/create-rule":"/create-rule ile ajan davranışını sistem düzeyi talimatlarla denetleyin","/create-skill":"/create-skill ile Cursor\'u iş akışlarınıza göre özelleştirin","/create-subagent":"/create-subagent ile uzman ajanlar kurun","/model":"/model ile göreviniz için en uygun modeli seçin","/multitask":"/multitask ile sıradaki mesajlarınızı paralel çalıştırın","/plan":"/plan ile Plan Modu kullanarak ajan yürütmesini iyileştirin","/debug":"/debug ile yeniden üretmesi zor hataları çözün","/split-to-prs":"/split-to-prs ile çalışmanızı küçük ve incelenebilir PR\'lara bölün","/automate":"/automate ile Cursor Otomasyonları oluşturun","/cloud":"/cloud ile ajanları uzaktan çalıştırın","/loop":"/loop ile bir istemi zamanlamaya göre çalıştırın","/shell":"/shell ile terminalde komut çalıştırın"}[command] || `${command} komutunu kullanın`);'
                )
        else:
            _prefix, _core_suffix = _text.rstrip(), ''
        _prefix, _chg = _apply_trie_map(_prefix, _pmg.STATIC)
        _text = _prefix
        if _core_suffix:
            _text += '\n\n' + _core_suffix.lstrip()
        _text = _text.rstrip() + _pmg.OVERLAY
        if _text != _original:
            _chg += 1
        bundles[fname] = _text
        _pmg_parts.append(f'{fname} degisim: {_chg}')
    log('patch_menu_gaps.py -> ' + ' | '.join(_pmg_parts))

_flush_bundles()

if os.path.exists('patch_dom_collector.py'):
    _r_col = subprocess.run([sys.executable, '-X', 'utf8', 'patch_dom_collector.py'], capture_output=True, encoding='utf-8', errors='replace')
    log('patch_dom_collector.py -> %s' % (_r_col.stdout or _r_col.stderr).strip().replace('\n', ' | '))
    if _r_col.returncode != 0:
        log('HATA: patch_dom_collector.py basarisiz oldu (kod %d). Kurulum iptal.' % _r_col.returncode)
        io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
        sys.exit(4)
_reload_bundles()

if CACHE_NLS_TARGET:
    shutil.copy2('nls.messages.json', 'nls.cache.messages.json')
if CACHE_NLS_ROOT_TARGET:
    shutil.copy2('nls.messages.json', 'nls.cache.root.messages.json')

# === 4) Sozdizimi dogrulamasi (paralel) =========================================
check_files = [fn for fn in RUNTIME_FILES if os.path.exists(fn)]


def _check_one_js(item):
    idx, fname = item
    ext = '.cjs' if fname.endswith('.cjs') else '.mjs'
    tmp_name = f'_chk_{idx}{ext}'
    shutil.copy(fname, tmp_name)
    try:
        r = subprocess.run(['node', '--check', tmp_name], capture_output=True, text=True)
        return fname, r.returncode, r.stderr
    finally:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)


with ThreadPoolExecutor(max_workers=4) as _pool:
    for _fn, _rc, _err in _pool.map(_check_one_js, enumerate(check_files)):
        if _rc != 0:
            log('HATA: %s sozdizimi bozuk! Kurulum iptal. %s' % (_fn, _err[:400]))
            io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
            sys.exit(1)
log('Sozdizimi dogrulandi (tum dosyalar gecerli)')

# === 5) product.json TUM checksum'lari guncelle ===============================
# Sadece kendi patchledigimiz dosyayi degil, product.json'in referans verdigi
# HER dosyayi (preload.js, css, extensionHostProcess.js, workbench.js vb.)
# canli haliyle yeniden hesapliyoruz. Cursor'in gercek guncellemeleri bu
# dosyalari da degistirebiliyor; tek dosya guncellemek "kurulum bozuk"
# uyarisina yol aciyordu.
p = json.load(io.open('product.json', encoding='utf-8'))
cks = p.setdefault('checksums', {})
_local_wb_map = {'vs/workbench/' + fn: fn for fn in FILES if fn.startswith('workbench.')}
for rel in list(cks.keys()):
    live_path = os.path.join(APP, 'out', *rel.split('/'))
    if rel in _local_wb_map and os.path.exists(_local_wb_map[rel]):
        # bu dosyanin yamali/yerel kopyasini kullan (henuz Program Files'a kurulmadi)
        h = hashlib.sha256(io.open(_local_wb_map[rel], 'rb').read()).digest()
    elif os.path.exists(live_path):
        h = hashlib.sha256(io.open(live_path, 'rb').read()).digest()
    else:
        continue
    cks[rel] = base64.b64encode(h).decode().rstrip('=')
io.open('product.json', 'w', encoding='utf-8').write(json.dumps(p, indent='\t', ensure_ascii=False) + '\n')
log('product.json: tum checksum girdileri (%d) guncellendi' % len(cks))

# === 6) Yama SONRASI kalan Ingilizceyi tara, bilinen listeyi ele ==============
known = set()
if os.path.exists('bilinen-ingilizce.json'):
    known = set(json.load(io.open('bilinen-ingilizce.json', encoding='utf-8')))

# Daha once yanlislikla "bilerek Ingilizce" listesine alinmis gercek UI
# metinleri, gelecekte baglamlari degisse bile taramadan saklanmasin.
from patch_remaining_ui import MAP as REQUIRED_UI_MAP
REQUIRED_MENU_UI = {
    'New Agents Window', 'Close Window', 'Exit', 'Zen Mode',
    'Secondary Side Bar', 'Render Whitespace'
}
known.difference_update(REQUIRED_UI_MAP.keys())
known.difference_update(REQUIRED_MENU_UI)
known.update({
    'Short tray status for this FSD run, e.g. "Checking CI logs".',
    'This example demonstrates the buttons prop with utility buttons like "more menu" and "Copy Request Info".',
})

new_bundle = {}
for fname in RUNTIME_FILES:
    patched = bundles[fname] if fname in bundles else io.open(fname, encoding='utf-8').read()
    if fname in BUNDLE_FILES:
        cands = extract_candidates(patched) - known
    else:
        # Ajan runtime paketleri binlerce sistem istemi, SDK hata metni ve
        # polyfill adi tasir. Bunlar UI degildir. Yalnizca Baglam Kullanimi
        # panelinin id/label satirlarini tarayarak yeni UI etiketini yakala.
        cands = {m.group(1) for m in RUNTIME_UI_RE.finditer(patched)
                 if not TR_CHARS.search(m.group(1)) and EN_WORD.search(m.group(1))}
    if cands:
        new_bundle[fname] = cands

# De(index,"fallback") yerellestirme cagrilari normal prop taramasina girmez.
# patch_localized_calls, NLS'de Turkcesi olanlari kaynakta da cevirir. Geriye
# kalan yeni Ingilizce fallback'ler guncelleme raporunda ayrica gorunur.
intentional_de = set()
try:
    from patch_localized_calls import INTENTIONAL_ENGLISH as intentional_de
except Exception:
    pass
for fname in BUNDLE_FILES:
    patched = bundles[fname]
    vals = set()
    for m in LOCALIZED_CALL_RE.finditer(patched):
        try:
            value = json.loads(m.group(2))
        except Exception:
            continue
        if (isinstance(value, str) and re.search('[A-Za-z]{2}', value)
                and not TR_CHARS.search(value) and EN_WORD.search(value)
                and value not in known and value not in intentional_de):
            vals.add(value)
    if vals:
        new_bundle.setdefault(fname, set()).update(vals)

msgs = json.load(io.open('nls.messages.json', encoding='utf-8'))
new_nls = {s for s in msgs if isinstance(s, str) and EN_WORD.search(s)
           and not TR_CHARS.search(s) and s not in known}
if os.path.exists(keys_path):
    try:
        _kd = json.load(io.open(keys_path, encoding='utf-8'))
        _idx = 0
        for _mod, _names in _kd:
            _is_glass = 'glass' in _mod.lower()
            for _nm in _names:
                if _idx < len(msgs) and (_is_glass or _nm.startswith('glass')):
                    _val = msgs[_idx]
                    if (isinstance(_val, str) and _val == source_msgs[_idx]
                            and re.search('[A-Za-z]{2}', _val) and not TR_CHARS.search(_val)
                            and _val not in known and _val not in {'SSH', 'WSL', 'PR', 'Panel', 'Terminal', 'Plan', 'Tablet'}):
                        new_nls.add(_val)
                _idx += 1
    except Exception:
        pass

total_new = sum(len(v) for v in new_bundle.values()) + len(new_nls)
log('Taranan kapsamda kalan aday: %d (etkin bilinen listede: %d)' % (total_new, len(known)))

with io.open('YENI-EKLENENLER.txt', 'w', encoding='utf-8') as f:
    f.write('Cursor surumu: %s\n' % ver)
    f.write('Bilinen/kasitli-Ingilizce listesindeki girdi sayisi: %d\n' % len(known))
    f.write('TARANAN KAPSAMDA listenin DISINDA kalan aday: %d\n\n' % total_new)
    f.write('Kapsam: NLS, gorunur prop metinleri, De(index,fallback) cagrilari ve\n')
    f.write('Ajan Baglam Kullanimi panelinin id/label satirlari.\n\n')
    f.write('Not: Buradaki her satir ya (a) guncellemeyle gelen yeni bir metin,\n')
    f.write('ya da (b) henuz kapsanmamis eski bir metindir. Codex bunlari inceleyip\n')
    f.write('gercekten cevrilmesi gerekenleri cevirir; kasitli Ingilizce birakilacaklari\n')
    f.write('(jargon, dev/debug metni vb.) bilinen-ingilizce.json listesine ekler.\n\n')
    if new_nls:
        f.write('=== nls.messages.json (%d) ===\n' % len(new_nls))
        f.write('\n'.join(sorted(new_nls)))
        f.write('\n\n')
    for fname, vals in new_bundle.items():
        f.write('=== %s (%d) ===\n' % (fname, len(vals)))
        f.write('\n'.join(sorted(vals)))
        f.write('\n\n')

# Hover/title/aria-label alanlarini ayrica tara. Bu katman Archive, Pin ve Copy
# gibi kisa etiketleri genel UI adaylarinin arasinda kaybetmeden raporlar.
hover_scan = subprocess.run(
    [sys.executable, '-X', 'utf8', 'scan_visible_props.py'],
    capture_output=True, encoding='utf-8', errors='replace'
)
log('scan_visible_props.py -> %s' %
    ((hover_scan.stdout or hover_scan.stderr).strip().replace('\n', ' | ')))
if hover_scan.returncode != 0:
    log('HATA: hover/tooltip taramasi basarisiz oldu; kurulum iptal.')
    io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
    sys.exit(4)

# === 7) UAC ile islemsel kurulum + rollback ===================================
# Once canli dosyalarin tamami yedeklenir, sonra yamali dosyalar kopyalanir ve
# kaynak/hedef SHA256 degerleri karsilastirilir. Herhangi bir adim hata verirse
# tum hedefler onceki canli hallerine geri dondurulur.
deploy_ps1 = os.path.abspath('deploy_all.ps1')
rollback_dir = os.path.abspath('deploy-rollback')
if os.path.commonpath([BASE, rollback_dir]) != BASE:
    log('HATA: rollback klasoru calisma klasoru disina tasiyor.')
    sys.exit(5)

def ps_quote(value):
    return "'" + value.replace("'", "''") + "'"

with io.open(deploy_ps1, 'w', encoding='utf-8', newline='') as f:
    f.write("$ErrorActionPreference = 'Stop'\n")
    f.write('$resultFile = %s\n' % ps_quote(os.path.abspath('deploy_result.txt')))
    f.write('$rollbackDir = %s\n' % ps_quote(rollback_dir))
    f.write('$items = @(\n')
    deploy_items = list(FILES.items())
    for index, (name, dst) in enumerate(deploy_items):
        suffix = ',' if index < len(deploy_items) - 1 else ''
        f.write('  @{ Source = %s; Destination = %s; Backup = %s }%s\n' % (
            ps_quote(os.path.abspath(name)), ps_quote(dst),
            ps_quote(os.path.join(rollback_dir, name)), suffix))
    f.write(')\n')
    f.write(r'''
try {
  $cursorProcesses = @(Get-Process Cursor -ErrorAction SilentlyContinue)
  if ($cursorProcesses.Count -gt 0) {
    $cursorProcesses | Stop-Process -Force
    Start-Sleep -Seconds 1
  }
  if (Test-Path -LiteralPath $rollbackDir) {
    Remove-Item -LiteralPath $rollbackDir -Recurse -Force
  }
  New-Item -ItemType Directory -Path $rollbackDir -Force | Out-Null
  foreach ($item in $items) {
    Copy-Item -LiteralPath $item.Destination -Destination $item.Backup -Force
  }
  foreach ($item in $items) {
    $destDir = Split-Path -Parent $item.Destination
    if ($destDir -and -not (Test-Path -LiteralPath $destDir)) {
      New-Item -ItemType Directory -Path $destDir -Force | Out-Null
    }
    Copy-Item -LiteralPath $item.Source -Destination $item.Destination -Force
  }
  try {
    $user = $env:USERNAME
    icacls 'C:\Program Files\cursor\resources\app' /grant "${user}:(OI)(CI)F" /Q | Out-Null
  } catch {}
  Set-Content -LiteralPath $resultFile -Value 'OK_VERIFIED' -Encoding ASCII
  exit 0
}
catch {
  $rollbackErrors = @()
  foreach ($item in $items) {
    if (Test-Path -LiteralPath $item.Backup) {
      try {
        Copy-Item -LiteralPath $item.Backup -Destination $item.Destination -Force
      }
      catch {
        $rollbackErrors += $item.Destination
      }
    }
  }
  if ($rollbackErrors.Count -eq 0) {
    Set-Content -LiteralPath $resultFile -Value ('FAIL_ROLLED_BACK: ' + $_.Exception.Message) -Encoding UTF8
  }
  else {
    Set-Content -LiteralPath $resultFile -Value ('FAIL_ROLLBACK_ERROR: ' + ($rollbackErrors -join ', ')) -Encoding UTF8
  }
  exit 1
}
''')
if os.path.exists('deploy_all.bat'):
    os.remove('deploy_all.bat')  # eski, rollback'siz dagitim betigi artik kullanilmaz
if os.path.exists('deploy_result.txt'):
    os.remove('deploy_result.txt')
launch = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', deploy_ps1]
subprocess.run(launch)
deploy_status = (io.open('deploy_result.txt', encoding='utf-8-sig').read().strip()
                 if os.path.exists('deploy_result.txt') else 'NO_RESULT')
ok = deploy_status == 'OK_VERIFIED'
if not ok:
    log('Standart izinle yazilamadi, UAC yonetici izni ile deneniyor...')
    if os.path.exists('deploy_result.txt'):
        os.remove('deploy_result.txt')
    elevated = [
        'powershell', '-NoProfile', '-Command',
        f'Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","{deploy_ps1}" -Verb RunAs -Wait'
    ]
    subprocess.run(elevated)
    deploy_status = (io.open('deploy_result.txt', encoding='utf-8-sig').read().strip()
                     if os.path.exists('deploy_result.txt') else 'NO_RESULT')
    ok = deploy_status == 'OK_VERIFIED'

# Yetkili betigin sonucuna ek olarak normal surecten ikinci kez birebir hash
# karsilastirmasi yap. Basarili raporu ancak iki dogrulama da gectiginde verilir.
post_mismatches = []
if ok:
    for name, dst in FILES.items():
        source_hash = hashlib.sha256(io.open(name, 'rb').read()).digest()
        target_hash = hashlib.sha256(io.open(dst, 'rb').read()).digest()
        if source_hash != target_hash:
            post_mismatches.append(name)
    if post_mismatches:
        ok = False
        deploy_status = 'POST_VERIFY_FAILED: ' + ', '.join(post_mismatches)
log('Kurulum: %s [%s]' % ('BASARILI' if ok else 'BASARISIZ', deploy_status))

if ok:
    try:
        import patch_main_process
        patch_main_process.patch_mcp_windows_hide(APP)
    except Exception as _ew:
        log('MCP windowsHide duzeltme uyarisi: %s' % _ew)
    try:
        import patch_molten
        _molten_dir = os.path.join(APP, "molten", "dist", "renderer", "assets")
        _m_files, _m_mods = patch_molten.patch_molten_dir(_molten_dir)
        log('Molten dagitim sonrasi yamalama: %d dosyada %d degisim uygulandi.' % (_m_files, _m_mods))
        if hasattr(patch_molten, 'patch_molten_locales'):
            _loc_res = patch_molten.patch_molten_locales(APP)
            log('Molten yerel ayarlar (locales) yamalama: %s' % (_loc_res,))
        _molten_cands = set()
        for _mp in glob.glob(os.path.join(_molten_dir, "*.js")):
            if os.path.basename(_mp).startswith(('emoji-messages', 'messages-')):
                continue
            _ms = io.open(_mp, encoding="utf-8", errors="ignore").read()
            _molten_cands.update(extract_candidates(_ms) - known)
        if _molten_cands:
            with io.open('YENI-EKLENENLER.txt', 'a', encoding='utf-8') as _f_app:
                _f_app.write('=== molten/*.js (%d) ===\n' % len(_molten_cands))
                _f_app.write('\n'.join(sorted(_molten_cands)) + '\n\n')
        log('Molten taramasi tamamlandi: kalan aday %d' % len(_molten_cands))
    except Exception as _em:
        log('Molten dagitim sonrasi yamalama uyarisi: %s' % _em)
    try:
        _appdata_cursor = os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming', 'Cursor')
        _cleared_caches = 0
        for _cf in glob.glob(os.path.join(_appdata_cursor, 'Code Cache', 'js', '*')):
            try:
                os.remove(_cf)
                _cleared_caches += 1
            except Exception:
                pass
        if _commit:
            _cd_dir = os.path.join(_appdata_cursor, 'CachedData', _commit)
            if os.path.isdir(_cd_dir):
                shutil.rmtree(_cd_dir, ignore_errors=True)
                _cleared_caches += 1
        log('Electron V8/JS onbellek temizligi: %d oge temizlendi.' % _cleared_caches)
    except Exception as _ec:
        log('Onbellek temizleme uyarisi: %s' % _ec)
    try:
        import sqlite3
        _db_path = os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming', 'Cursor', 'User', 'globalStorage', 'state.vscdb')
        if os.path.exists(_db_path):
            _conn = sqlite3.connect(_db_path, timeout=5)
            _cur = _conn.cursor()
            _key = "src.vs.platform.reactivestorage.browser.reactiveStorageServiceImpl.persistentStorage.applicationUser"
            _cur.execute("SELECT value FROM ItemTable WHERE key = ?", (_key,))
            _row = _cur.fetchone()
            if _row:
                _data = json.loads(_row[0])
                _modes = _data.get("composerState", {}).get("modes4", [])
                _desc_map = {
                    "agent": "Planlayın, arayın, düzenlemeler yapın, komutlar çalıştırın",
                    "triage": "Yetkilendirilen alt ajanlarla uzun erimli görevleri koordine edin",
                    "plan": "Görevleri gerçekleştirmek için ayrıntılı planlar oluşturun",
                    "background": "Ajanları arka planda çalıştırın",
                    "chat": "Kod tabanınız hakkında Cursor'a sorular sorun",
                    "spec": "Uygulama adımları içeren yapılandırılmış planlar oluşturun",
                    "debug": "Çalışma zamanı izlerini kullanarak hataları sistematik olarak teşhis edin ve düzeltin",
                    "multitask": "Birden fazla görevi paralel olarak çalıştırın ve koordine edin",
                }
                _changed = False
                for _m in _modes:
                    _mid = _m.get("id")
                    if _mid in _desc_map and _m.get("description") != _desc_map[_mid]:
                        _m["description"] = _desc_map[_mid]
                        _changed = True
                if _changed:
                    _new_val = json.dumps(_data, ensure_ascii=False)
                    _cur.execute("UPDATE ItemTable SET value = ? WHERE key = ?", (_new_val, _key))
                    _conn.commit()
                    log("state.vscdb: modes4 Turkcelestirildi")
            _conn.close()
    except Exception as _e:
        log("state.vscdb guncelleme uyarisi: %s" % _e)
    # === 8) Otomatik Deterministik Dogrulama Kapisi (verify_patch.py) ==========
    if os.path.exists('verify_patch.py'):
        _vp = subprocess.run([sys.executable, '-X', 'utf8', 'verify_patch.py'], capture_output=True, encoding='utf-8', errors='replace')
        log('verify_patch.py -> %s' % ('PASS (0 hata)' if _vp.returncode == 0 else 'FAIL'))
        if _vp.returncode != 0:
            print(_vp.stdout or _vp.stderr)
            io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
            sys.exit(6)

    # === 9) Surum Farki Ozeti (diff_versions.py) ==============================
    if os.path.exists('diff_versions.py'):
        _dv = subprocess.run([sys.executable, '-X', 'utf8', 'diff_versions.py'], capture_output=True, encoding='utf-8', errors='replace')
        log((_dv.stdout or _dv.stderr).strip().replace('\n', ' | '))

    # === 10) Canli CDP Acilis Kapisi (verify_boot_cdp.py) + Otomatik Rollback =
    if '--skip-boot-test' not in sys.argv and os.path.exists('verify_boot_cdp.py'):
        _vb = subprocess.run([sys.executable, '-X', 'utf8', 'verify_boot_cdp.py'], capture_output=True, encoding='utf-8', errors='replace')
        _vb_out = (_vb.stdout or _vb.stderr).strip().replace('\n', ' | ')
        log('verify_boot_cdp.py -> %s' % _vb_out)
        if _vb.returncode != 0:
            log('KRITIK: CDP acilis testi basarisiz oldu! deploy-rollback/ geri yukleniyor...')
            try:
                subprocess.run(['taskkill', '/F', '/IM', 'Cursor.exe'], capture_output=True)
                _rb_cmds = []
                for _rn, _rdst in FILES.items():
                    _rsrc = os.path.join(rollback_dir, _rn)
                    if os.path.exists(_rsrc):
                        try:
                            shutil.copy2(_rsrc, _rdst)
                        except Exception:
                            _rb_cmds.append(f'Copy-Item -LiteralPath {ps_quote(_rsrc)} -Destination {ps_quote(_rdst)} -Force')
                if _rb_cmds:
                    _rb_ps1 = os.path.abspath('_rollback_boot.ps1')
                    io.open(_rb_ps1, 'w', encoding='utf-8').write('\n'.join(_rb_cmds))
                    subprocess.run([
                        'powershell', '-NoProfile', '-Command',
                        f'Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","{_rb_ps1}" -Verb RunAs -Wait'
                    ])
                    try:
                        os.remove(_rb_ps1)
                    except Exception:
                        pass
                _appdata_cursor = os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming', 'Cursor')
                for _cf in glob.glob(os.path.join(_appdata_cursor, 'Code Cache', 'js', '*')):
                    try:
                        os.remove(_cf)
                    except Exception:
                        pass
                if _commit:
                    shutil.rmtree(os.path.join(_appdata_cursor, 'CachedData', _commit), ignore_errors=True)
            except Exception as _rbe:
                log('Rollback uyarisi: %s' % _rbe)
            io.open('deploy_result.txt', 'w', encoding='utf-8').write('FAIL_BOOT_ROLLED_BACK')
            io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
            sys.exit(7)

    os.makedirs('ceviri-son-hali', exist_ok=True)
    for name in FILES:
        shutil.copy2(name, os.path.join('ceviri-son-hali', name))
    log('ceviri-son-hali/ guncellendi')
else:
    io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
    sys.exit(5)

log('Toplam gecen sure: %.1f sn' % (time.perf_counter() - _T_START))
io.open('apply_report.txt', 'w', encoding='utf-8').write('\n'.join(report))
print('\n' + '=' * 60)
print('Kurulum BASARILI!')
print('Rapor          : apply_report.txt')
print('Yeni metinler  : YENI-EKLENENLER.txt (%d aday)' % total_new)
print('Hover denetimi : YENI-HOVER-ETIKETLER.txt')
print('=' * 60)
print('\n* Projeyi faydali bulduysaniz GitHub\'da bir Yildiz (Star) vererek destek olun:')
print('   https://github.com/foztrk/cursor-turkish-localization\n')
