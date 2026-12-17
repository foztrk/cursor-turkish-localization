# -*- coding: utf-8 -*-
"""
Deterministik Yama Dogrulama Kapisi (0 token, ~2 sn).
Canli kurulum dosyalarini (Program Files + CLP Cache + Molten + Extensions)
4 katmanda denetler:
  1) deploy_result.txt == OK_VERIFIED ve SHA-256 eslesmesi
  2) Glass NLS (nls.messages.json & CLP onbellekleri) ve yer tutucu ({0}) butunlugu
  3) Bundle (glass & desktop) kritik ceviri, EN=0 ve greedy-regex regresyon denetimi
  4) Molten Vite varliklari ve out/main.js (Tray) canli dogrulamasi
"""
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys

APP = r"C:\Program Files\cursor\resources\app"
BASE = os.path.dirname(os.path.abspath(__file__))


def fail(errors, msg):
    print(f"  [HATA] {msg}")
    errors.append(msg)


def ok(msg):
    print(f"  [OK] {msg}")


def _semver_key(name):
    ver = name.replace("orijinal-", "", 1)
    parts = []
    for p in re.split(r"[.-]", ver):
        parts.append((0, int(p)) if p.isdigit() else (1, p))
    return tuple(parts)


def _find_molten_de_fallback(molten_dist, rel_live_parts, legacy_name):
    live_p = os.path.join(molten_dist, *rel_live_parts)
    if os.path.exists(live_p):
        return live_p
    dirs = [d for d in glob.glob(os.path.join(BASE, "orijinal-*")) if os.path.isdir(d)]
    dirs.sort(key=lambda d: _semver_key(os.path.basename(d)), reverse=True)
    for d in dirs:
        cand_live = os.path.join(d, "molten", "dist", *rel_live_parts)
        if os.path.exists(cand_live):
            return cand_live
        cand_legacy = os.path.join(d, legacy_name)
        if os.path.exists(cand_legacy):
            return cand_legacy
    return live_p


def _read_cjs_message_keys(cjs_path):
    script = "const m=require(process.argv[1]);console.log(JSON.stringify(Object.keys(m.messages||{})));"
    out = subprocess.check_output(["node", "-e", script, cjs_path], text=True, encoding="utf-8")
    return json.loads(out)


def main():
    os.chdir(BASE)
    errors = []
    print("=== 1. DAGITIM VE SHA-256 DOGRULAMASI ===")
    res_path = os.path.join(BASE, "deploy_result.txt")
    res = io.open(res_path, encoding="utf-8-sig").read().strip() if os.path.exists(res_path) else "YOK"
    if res != "OK_VERIFIED":
        fail(errors, f"deploy_result.txt OK_VERIFIED degil: {res}")
    else:
        ok("deploy_result.txt == OK_VERIFIED")

    live_files = {
        "nls.messages.json": os.path.join(APP, "out", "nls.messages.json"),
        "workbench.desktop.main.js": os.path.join(APP, "out", "vs", "workbench", "workbench.desktop.main.js"),
        "workbench.glass.main.js": os.path.join(APP, "out", "vs", "workbench", "workbench.glass.main.js"),
        "main.js": os.path.join(APP, "out", "main.js"),
    }
    for name, dst in live_files.items():
        src = os.path.join(BASE, name)
        if not os.path.exists(src) or not os.path.exists(dst):
            fail(errors, f"Dosya eksik: {name}")
            continue
        sh = hashlib.sha256(io.open(src, "rb").read()).hexdigest()
        dh = hashlib.sha256(io.open(dst, "rb").read()).hexdigest()
        if sh != dh:
            fail(errors, f"SHA-256 uyusmazligi: {name}")
        else:
            ok(f"SHA-256 eslesti: {name}")

    print("\n=== 2. GLASS NLS & CLP ONBELLEK DOGRULAMASI ===")
    from patch_glass_nls import GLASS_NLS_MAP
    keys_path = os.path.join(APP, "out", "nls.keys.json")
    keys_data = json.load(io.open(keys_path, encoding="utf-8"))
    flat_keys = [name for _, names in keys_data for name in names]
    msgs = json.load(io.open(live_files["nls.messages.json"], encoding="utf-8"))
    if len(flat_keys) != len(msgs):
        fail(errors, f"nls.keys.json ({len(flat_keys)}) != nls.messages.json ({len(msgs)})")
    else:
        must_keys = [
            ("glass.allowedMachines.environmentsMenu", "Ortamlar"),
            ("glass.allowedMachines.machinesMenu", "Makineler"),
            ("glass.allowedMachines.cloud", "Bulut"),
            ("glass.allowedMachines.poolsSection", "Havuzlar"),
            ("glass.allowedMachines.reposSection", "Depolar"),
            ("glass.allowedMachines.offline", "Çevrimdışı"),
            ("glass.allowedMachines.unknownMachine", "Bilinmeyen makine"),
            ("glass.agentMetadataTooltip.ongoingVoiceCall", "Devam Eden Sesli Görüşme"),
            ("glass.agentMetadataTooltip.local", "Yerel"),
            ("glass.agentMetadataTooltip.worktree", "Çalışma Ağacı"),
            ("glass.localDeployTray.confirmDeploy", "Klasörü Dağıt"),
            ("glass.deployPrototypeNudge.deploy", "Uygulamayı Dağıt"),
            ("inlineDiffs.undoChange", "Değişikliği geri al"),
            ("inlineDiffs.keepChange", "Değişikliği koru"),
        ]
        key_to_idx = {k: i for i, k in enumerate(flat_keys)}
        for k, expected_tr in must_keys:
            idx = key_to_idx.get(k)
            if idx is None:
                fail(errors, f"NLS anahtari bulunamadi: {k}")
            elif msgs[idx] != expected_tr:
                fail(errors, f"NLS[{idx}] ({k}) = {msgs[idx]!r}, beklenen = {expected_tr!r}")
            else:
                ok(f"NLS[{idx}] {k} -> {expected_tr!r}")

        # Tum 14.600+ NLS mesajinda orijinal ile {0}, {1} yer tutucu tutarlilik kontrolu
        pkg = json.load(io.open(os.path.join(APP, "package.json"), encoding="utf-8"))
        orig_nls_path = os.path.join(BASE, f"orijinal-{pkg.get('version', '')}", "nls.messages.json")
        if os.path.exists(orig_nls_path):
            orig_msgs = json.load(io.open(orig_nls_path, encoding="utf-8"))
            ph_re = re.compile(r"\{\d+\}")
            ph_mismatches = 0
            for i, (om, lm) in enumerate(zip(orig_msgs, msgs)):
                if isinstance(om, str) and isinstance(lm, str):
                    if sorted(ph_re.findall(om)) != sorted(ph_re.findall(lm)):
                        ph_mismatches += 1
            if ph_mismatches > 0:
                fail(errors, f"nls.messages.json icinde {ph_mismatches} yer tutucu ({{0}}) uyusmazligi var")
            else:
                ok(f"Tum {len(msgs)} NLS girdisinde yer tutucu ({{0}}) uyusmazligi: 0")

    # CLP onbellek esitligi
    prod = json.load(io.open(os.path.join(APP, "product.json"), encoding="utf-8"))
    commit = prod.get("commit", "")
    clp_files = glob.glob(os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "Cursor", "clp", "*.tr", commit, "nls.messages.json"))
    for cf in clp_files:
        ch = hashlib.sha256(io.open(cf, "rb").read()).hexdigest()
        nh = hashlib.sha256(io.open(live_files["nls.messages.json"], "rb").read()).hexdigest()
        if ch != nh:
            fail(errors, f"CLP NLS onbellegi guncel degil: {cf}")
        else:
            ok(f"CLP NLS onbellegi guncel: {cf}")

    print("\n=== 3. CANLI BUNDLE & REGRESYON DOGRULAMASI ===")
    glass = io.open(live_files["workbench.glass.main.js"], encoding="utf-8").read()
    glass_code = glass.split("/* CURSOR_TR_LIVE_COLLECTOR_V1 */", 1)[0]
    forbidden_glass = [
        'children:["%",v,y]',
        'title:"&&Settings"',
        'children:"Manage Origin Settings"',
        'label:"Worktree Cleanup"',
        '?"Installing":"Update"',
        'idleLabel:"Update",busyLabel:"Installing"',
        'children:"Worker Model"',
        '===void 0?"Match":"Custom"',
        '"Auto-imports are temporarily disabled"',
        '"Add Custom Model"]',
        '="Control local agents from your phone"',
        ']:"More Actions"}',
        'done:"Message from"',
        'done:"Created"',
        'completed:"Created"',
        '?`Marked ${',
        '?"Messages from ":"Message from "',
        'children:"Copy Relative Path"',
        'children:"Diff View"',
        'children:"Line Numbers"',
        'children:"Discard Changes"',
        '="Disconnect from this computer"',
        '="Disconnect from all computers"',
        '="Don\\u2019t allow"',
        '?"Allow this device?":`Allow \\u201C${t}\\u201D?`',
        'Koordinatör çabası',
        'Koordinatör Düşünme Düzeyi',
        'bu çabayla başlar',
        'is ready \\u2014 click to restart',
        'will apply on quit \\u2014 click to restart now',
        'Grok Derle',
    ]
    for fb in forbidden_glass:
        if fb in glass_code:
            fail(errors, f"Canli glass icinde Ingilizce/bozuk kalip kaldi: {fb}")
    required_glass = [
        'title:"&&Ayarlar"',
        'children:"Origin Ayarlarını Yönet"',
        'label:"Çalışma Ağacı Temizliği"',
        'idleLabel:"Güncelle",busyLabel:"Yükleniyor"',
        'children:"Çalışan Modeli"',
        '===void 0?"Eşleştir":"Özel"',
        'Otomatik içe aktarmalar geçici olarak devre dışı',
        '"Özel Model Ekle"]',
        '="Telefonunuzdan yerel ajanları kontrol edin"',
        'children:"Göreli Yolu Kopyala"',
        'children:"Fark Görünümü"',
        'children:"Satır Numaraları"',
        'children:"Değişiklikleri Geri Al"',
        '="Bu bilgisayarla bağlantıyı kes"',
        '="Tüm bilgisayarlarla bağlantıyı kes"',
        '="İzin Verme"',
        '?"Bu cihaza izin verilsin mi?":',
        'izin verilsin mi?`',
        '`Son kullanım: ${',
        'Composer Düşünme Düzeyi',
        'bu düşünme düzeyinde başlar',
        'sürümüne güncelleme hazır — yeniden başlatmak için tıklayın`',
        'sürümüne güncelleme çıkışta uygulanacak — şimdi yeniden başlatmak için tıklayın`',
        'Otomasyonlar Yüklenemedi',
        'Uzantıları yüklerken ve çalıştırırken uzantı imzalarını doğrulayın',
        'Dikte ederken isteminizi gönderen sözcükler',
    ]
    for rq in required_glass:
        if rq not in glass:
            fail(errors, f"Canli glass icinde beklenen Turkce kalip yok: {rq}")
    if not errors:
        ok("Canli workbench.glass.main.js tum regresyon ve ceviri kontrollerinden gecti")

    print("\n=== 4. MOLTEN, MAIN.JS VE WINDOWSHIDE DOGRULAMASI ===")
    mainjs = io.open(live_files["main.js"], encoding="utf-8").read()
    if (
        'label:"Ayarlar"' not in mainjs
        or 'label:"Çıkış"' not in mainjs
        or 'Tüm Bildirimleri Temizle' not in mainjs
        or ('Yeni Sohbet' not in mainjs and 'Yeni Ajan' not in mainjs)
    ):
        fail(errors, "Canli out/main.js Tray yamasi eksik (Yeni Sohbet / Ayarlar / Çıkış / Tüm Bildirimleri Temizle)")
    else:
        ok("Canli out/main.js Tray yamasi dogrulandi")

    wh_targets = [
        os.path.join(APP, "extensions", "cursor-mcp", "dist", "main.js"),
        os.path.join(APP, "extensions", "cursor-agent-host", "dist", "main.js"),
        os.path.join(APP, "extensions", "cursor-agent-host", "dist", "agent-host-daemon", "dist", "bin", "daemon.cjs"),
        os.path.join(APP, "out", "vs", "code", "electron-utility", "mcpProcess", "mcpProcessMain.js"),
    ]
    wh_ok = True
    for wp in wh_targets:
        if not os.path.exists(wp):
            continue
        wt = io.open(wp, encoding="utf-8", errors="ignore").read()
        if re.search(r'windowsHide:"win32"===[a-zA-Z0-9_$]+\.platform&&""in ', wt):
            fail(errors, f"windowsHide 'in process' hatasi duruyor: {os.path.relpath(wp, APP)}")
            wh_ok = False
        if re.search(r'windowsHide:[a-zA-Z0-9_$.]+\.platform==="win32"&&isElectron\(\)', wt):
            fail(errors, f"windowsHide isElectron() hatasi duruyor: {os.path.relpath(wp, APP)}")
            wh_ok = False
        if wp.endswith("mcpProcessMain.js") and re.search(
            r'\{stdio:\["ignore","ignore","pipe"\],timeout:[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+,shell:!1\}', wt
        ):
            fail(errors, "mcpProcessMain.js icinde windowsHide:!0 eksik")
            wh_ok = False
    if wh_ok:
        ok("Kritik windowsHide kontrolleri gecti")

    molten_dist = os.path.join(APP, "molten", "dist")
    molten_dir = os.path.join(molten_dist, "renderer", "assets")

    # 4a) renderer/i18n-locales/tr.json + placeholder/plural tutarliligi + document-*.js
    tr_i18n_p = os.path.join(molten_dist, "renderer", "i18n-locales", "tr.json")
    de_i18n_p = _find_molten_de_fallback(molten_dist, ("renderer", "i18n-locales", "de.json"), "molten-i18n-de.json")
    if not os.path.exists(tr_i18n_p):
        fail(errors, f"Canli Molten i18n-locales/tr.json bulunamadi: {tr_i18n_p}")
    else:
        try:
            tr_i18n = json.load(io.open(tr_i18n_p, encoding="utf-8"))
        except Exception as exc:
            tr_i18n = None
            fail(errors, f"Canli Molten i18n-locales/tr.json bozuk JSON: {exc}")
        if isinstance(tr_i18n, dict):
            if len(tr_i18n) < 16800:
                fail(errors, f"Molten i18n tr.json anahtar sayisi yetersiz: {len(tr_i18n)} (< 16800)")
            else:
                ok(f"Molten i18n-locales/tr.json gecerli ({len(tr_i18n)} anahtar)")

            if os.path.exists(de_i18n_p):
                de_i18n = json.load(io.open(de_i18n_p, encoding="utf-8"))
                tag_re = re.compile(r"</?\d+>")

                def _ast_sig(nodes):
                    vars_s = set()
                    selects = {}
                    plurals = set()
                    plural_missing_other = False
                    tags = []

                    def _walk(arr):
                        nonlocal plural_missing_other
                        if not isinstance(arr, list):
                            return
                        for it in arr:
                            if isinstance(it, str):
                                tags.extend(tag_re.findall(it))
                            elif isinstance(it, list) and it:
                                vars_s.add(it[0])
                                if len(it) >= 3 and isinstance(it[2], dict):
                                    kind = it[1]
                                    branches = it[2]
                                    if kind == "select":
                                        selects[it[0]] = sorted(branches.keys())
                                    elif kind in ("plural", "selectordinal"):
                                        plurals.add(it[0])
                                        if "other" not in branches:
                                            plural_missing_other = True
                                    for br_nodes in branches.values():
                                        _walk(br_nodes)

                    _walk(nodes)
                    return vars_s, selects, plurals, plural_missing_other, sorted(set(tags))

                ast_mismatches = 0
                for k, de_ast in de_i18n.items():
                    if k not in tr_i18n:
                        ast_mismatches += 1
                        continue
                    dv, ds, dp, _, dt = _ast_sig(de_ast)
                    tv, ts, tp, t_no_other, tt = _ast_sig(tr_i18n[k])
                    if dv != tv or ds != ts or dp != tp or t_no_other or dt != tt:
                        ast_mismatches += 1
                if ast_mismatches > 0:
                    fail(errors, f"Molten i18n tr.json icinde {ast_mismatches} yer tutucu/plural tutarsizligi var")
                else:
                    _cov = sum(1 for k in de_i18n if k in tr_i18n)
                    ok(f"Molten i18n tr.json kapsama: {_cov}/{len(de_i18n)} hash anahtari; yer tutucu/plural tutarsizligi: 0")

    doc_files = glob.glob(os.path.join(molten_dir, "document-*.js"))
    if not doc_files:
        fail(errors, "Molten document-*.js bulunamadi")
    else:
        for dp in doc_files:
            dtxt = io.open(dp, encoding="utf-8", errors="ignore").read()
            if not re.search(
                r'\btr:[a-zA-Z0-9_$]+\([`\'"]tr[`\'"],new URL\([`\'"]\.\./i18n-locales/tr\.json[`\'"],import\.meta\.url\)\.href\)',
                dtxt,
            ):
                fail(errors, f"{os.path.basename(dp)} icinde 'tr' i18n-locales kaydi eksik")
            else:
                ok(f"Molten {os.path.basename(dp)} 'tr' i18n kaydi dogrulandi")

    # 4b) renderer/kit-locales/tr.json + kit-locales-*.js
    tr_kit_p = os.path.join(molten_dist, "renderer", "kit-locales", "tr.json")
    de_kit_p = _find_molten_de_fallback(molten_dist, ("renderer", "kit-locales", "de.json"), "molten-kit-de.json")
    if not os.path.exists(tr_kit_p):
        fail(errors, f"Canli Molten kit-locales/tr.json bulunamadi: {tr_kit_p}")
    else:
        try:
            tr_kit = json.load(io.open(tr_kit_p, encoding="utf-8"))
        except Exception as exc:
            tr_kit = None
            fail(errors, f"Canli Molten kit-locales/tr.json bozuk JSON: {exc}")
        if isinstance(tr_kit, dict):
            msgs_k = tr_kit.get("messages", {})
            plur_k = tr_kit.get("plurals", {})
            de_kit = json.load(io.open(de_kit_p, encoding="utf-8")) if os.path.exists(de_kit_p) else None
            exp_msgs = len(de_kit.get("messages", {})) if isinstance(de_kit, dict) else 119
            exp_plurs = len(de_kit.get("plurals", {})) if isinstance(de_kit, dict) else 14
            if (
                tr_kit.get("locale") != "tr"
                or len(msgs_k) < 119
                or len(msgs_k) < exp_msgs
                or len(plur_k) < exp_plurs
            ):
                fail(
                    errors,
                    f"Molten kit-locales/tr.json gecersiz (locale={tr_kit.get('locale')!r}, messages={len(msgs_k)}/{exp_msgs}, plurals={len(plur_k)}/{exp_plurs})",
                )
            else:
                kit_ph_re = re.compile(r"\{[a-zA-Z0-9_]+\}")
                kit_mm = 0
                if isinstance(de_kit, dict):
                    for k, dv in de_kit.get("messages", {}).items():
                        tv = msgs_k.get(k, "")
                        if not tv or sorted(kit_ph_re.findall(dv)) != sorted(kit_ph_re.findall(tv)):
                            kit_mm += 1
                    for k, dbr in de_kit.get("plurals", {}).items():
                        tbr = plur_k.get(k, {})
                        if not isinstance(tbr, dict) or "other" not in tbr:
                            kit_mm += 1
                            continue
                        exp_vars = sorted(kit_ph_re.findall(dbr.get("other", "")))
                        for btxt in tbr.values():
                            if sorted(kit_ph_re.findall(btxt)) != exp_vars:
                                kit_mm += 1
                if kit_mm > 0:
                    fail(errors, f"Molten kit-locales/tr.json icinde {kit_mm} yer tutucu/plural tutarsizligi var")
                else:
                    ok(f"Molten kit-locales/tr.json dogrulandi ({len(msgs_k)}/{exp_msgs} messages + {len(plur_k)} plurals, 0 tutarsizlik)")

    kit_js_files = glob.glob(os.path.join(molten_dir, "kit-locales-*.js"))
    if not kit_js_files:
        fail(errors, "Molten kit-locales-*.js bulunamadi")
    else:
        for kp in kit_js_files:
            ktxt = io.open(kp, encoding="utf-8", errors="ignore").read()
            if "../kit-locales/tr.json" not in ktxt:
                fail(errors, f"{os.path.basename(kp)} icinde 'tr' kit-locales kaydi eksik")
            else:
                ok(f"Molten {os.path.basename(kp)} 'tr' kit-locales kaydi dogrulandi")

    # 4c) electron-main/locales/tr.cjs + host.cjs + board-notices-*.js
    tr_main_p = os.path.join(molten_dist, "electron-main", "locales", "tr.cjs")
    de_main_p = _find_molten_de_fallback(molten_dist, ("electron-main", "locales", "de.cjs"), "molten-main-de.cjs")
    host_p = os.path.join(molten_dist, "electron-main", "host.cjs")
    if not os.path.exists(tr_main_p):
        fail(errors, f"Canli Molten electron-main/locales/tr.cjs bulunamadi: {tr_main_p}")
    else:
        tr_main_txt = io.open(tr_main_p, encoding="utf-8", errors="ignore").read()
        if "messages" not in tr_main_txt or len(tr_main_txt) < 100:
            fail(errors, "Canli Molten electron-main/locales/tr.cjs icerigi gecersiz")
        else:
            try:
                tr_cjs_keys = set(_read_cjs_message_keys(tr_main_p))
                de_cjs_keys = set(_read_cjs_message_keys(de_main_p)) if os.path.exists(de_main_p) else set()
                if len(tr_cjs_keys) < 161:
                    fail(errors, f"Molten electron-main/locales/tr.cjs anahtar sayisi yetersiz: {len(tr_cjs_keys)} (< 161)")
                elif de_cjs_keys and len(tr_cjs_keys) != len(de_cjs_keys):
                    fail(errors, f"Molten electron-main/locales/tr.cjs ({len(tr_cjs_keys)}) != de.cjs ({len(de_cjs_keys)})")
                else:
                    ok(f"Molten electron-main/locales/tr.cjs dogrulandi ({len(tr_cjs_keys)} anahtar)")
            except Exception as exc:
                fail(errors, f"Molten electron-main/locales/tr.cjs anahtar sayimi basarisiz: {exc}")

    if not os.path.exists(host_p):
        fail(errors, f"Canli Molten electron-main/host.cjs bulunamadi: {host_p}")
    else:
        host_txt = io.open(host_p, encoding="utf-8", errors="ignore").read()
        if not re.search(r'\btr:\(\)=>require\([a-zA-Z0-9_$]+\.default\.join\(__dirname,"locales","tr\.cjs"\)\)', host_txt):
            fail(errors, "Molten electron-main/host.cjs icinde 'tr' katalog kaydi eksik")
        else:
            ok("Molten electron-main/host.cjs 'tr' kaydi dogrulandi")

    bn_files = glob.glob(os.path.join(molten_dir, "board-notices-*.js"))
    if not bn_files:
        fail(errors, "Molten board-notices-*.js bulunamadi")
    else:
        for bp in bn_files:
            btxt = io.open(bp, encoding="utf-8", errors="ignore").read()
            if "./tr-board-notices.js" not in btxt:
                fail(errors, f"{os.path.basename(bp)} icinde 'tr' board-notices kaydi eksik")
            else:
                ok(f"Molten {os.path.basename(bp)} 'tr' board-notices kaydi dogrulandi")
    tr_bn_p = os.path.join(molten_dir, "tr-board-notices.js")
    if not os.path.exists(tr_bn_p):
        fail(errors, f"Canli Molten assets/tr-board-notices.js bulunamadi: {tr_bn_p}")
    else:
        bn_txt = io.open(tr_bn_p, encoding="utf-8", errors="ignore").read()
        if "export{" not in bn_txt or "Pano araçları" not in bn_txt:
            fail(errors, "Canli Molten assets/tr-board-notices.js icerigi gecersiz")
        else:
            ok("Molten assets/tr-board-notices.js dogrulandi")

    # 4d) settings-view xe() regresyonu + 3.34.8 kritik JS kancalari
    sv_files = glob.glob(os.path.join(molten_dir, "settings-view-*.js"))
    if not sv_files:
        fail(errors, "Molten settings-view-*.js bulunamadi")
    else:
        bad_xe_hits = 0
        for sp in sv_files:
            stxt = io.open(sp, encoding="utf-8", errors="ignore").read()
            bad_xe_hits += len(re.findall(r'(?:\?|:)\s*xe\([co],', stxt))
        if bad_xe_hits > 0:
            fail(errors, f"settings-view-*.js icinde tanimsiz xe() cagrisi tespit edildi ({bad_xe_hits})")
        else:
            ok("settings-view-*.js tanimsiz xe() regresyon kontrolu: 0")

    hook_checks = [
        ("ModelPickerMarkdownNodes-*.js", "function __trAstStr", True, "ModelPickerMarkdownNodes (__trAstStr)"),
        ("automationModelDisplayName-*.js", "function __trAutoMod", True, "automationModelDisplayName (__trAutoMod)"),
        ("ModelPicker-*.js", "__trP", True, "ModelPicker (__trP)"),
        ("startup-shared-*.js", "__trM", True, "startup-shared (__trM)"),
        ("startup-packages-*.js", "let __nv={},__ch=!1", True, "startup-packages (r_/k_)"),
        ("vim-status-*.js", "let __nv={},__ch=!1", False, "vim-status yan etki korumasi"),
        ("window-frame-*.js", "??{id:", True, "window-frame null-safe guard"),
    ]
    for pattern, needle, should_exist, label in hook_checks:
        matched = glob.glob(os.path.join(molten_dir, pattern))
        if not matched:
            fail(errors, f"Molten dosyasi bulunamadi: {pattern}")
            continue
        txt = io.open(matched[0], encoding="utf-8", errors="ignore").read()
        has_it = needle in txt
        if should_exist and not has_it:
            fail(errors, f"Molten kancasi eksik: {label} ({os.path.basename(matched[0])})")
        elif not should_exist and has_it:
            fail(errors, f"Molten yan etki hatasi: {label} ({os.path.basename(matched[0])})")
        else:
            ok(f"Molten kanca kontrolu gecti: {label}")

    print("\n" + "=" * 60)
    if errors:
        print(f"DOGRULAMA BASARISIZ: {len(errors)} hata bulundu!")
        sys.exit(1)
    print("DOGRULAMA BASARILI: Tum deterministik kontroller PASS (0 hata).")
    print("=" * 60)


if __name__ == "__main__":
    main()
