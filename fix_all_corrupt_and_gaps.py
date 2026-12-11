# -*- coding: utf-8 -*-
"""
fix_all_corrupt_and_gaps.py
1. Kurulum bozuk uyarısını (IntegrityService) regex ile kökten etkisiz hale getirir.
2. Uzak makine, mobil yönetim, QR kod indirme metinlerini Türkçeleştirir.
3. Depo arama ve boş liste ('No repos') metinlerini değişken-bağımsız regex ile Türkçeleştirir.
4. Karışık MCP ipucunu ('Yapılandır MCPs in your...') düzeltir.
5. Plan ve Kullanım sayfasındaki 'Usage limits reset on...', 'days left' ve '% used' ifadelerini regex ile Türkçeleştirir.
6. Create repo çekmecesi, Grok Bot ve 'context used' kalıplarını değişken-bağımsız olarak Türkçeleştirir.
"""
import io
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
GLASS_PATH = os.path.join(BASE, "workbench.glass.main.js")
DESK_PATH = os.path.join(BASE, "workbench.desktop.main.js")


def _extract_anchor(pattern):
    lits = re.findall(r'[A-Za-z][A-Za-z0-9_ .-]{4,}', pattern)
    lits = [l for l in lits if 'a-zA-Z' not in l]
    return max(lits, key=len) if lits else None


def regex_replace(source, pattern, replacement, name="", anchor=None, verbose=True):
    pat = re.compile(pattern) if isinstance(pattern, str) else pattern
    anc = anchor if anchor is not None else _extract_anchor(pat.pattern)
    if anc and anc not in source:
        if verbose:
            print(f"  [ATLANDI] {name} (hedef bulunamadi)")
        return source, 0

    if anc:
        # Büyük dosyada geri izlemeyi (backtracking) önlemek için yalnızca çapa pencerelerinde çalıştır
        intervals = []
        pos = 0
        alen = len(anc)
        slen = len(source)
        while True:
            idx = source.find(anc, pos)
            if idx == -1:
                break
            w_start = max(0, idx - 240)
            w_end = min(slen, idx + alen + 600)
            if intervals and w_start <= intervals[-1][1]:
                intervals[-1] = (intervals[-1][0], max(intervals[-1][1], w_end))
            else:
                intervals.append((w_start, w_end))
            pos = idx + alen
        if not intervals:
            if verbose:
                print(f"  [ATLANDI] {name} (hedef bulunamadi)")
            return source, 0
        out = []
        last = 0
        total_cnt = 0
        for ws, we in intervals:
            out.append(source[last:ws])
            seg, cnt = pat.subn(replacement, source[ws:we])
            out.append(seg)
            total_cnt += cnt
            last = we
        out.append(source[last:])
        if total_cnt > 0:
            if verbose:
                print(f"  [OK] {name} ({total_cnt} eslesme)")
            return "".join(out), total_cnt
        if verbose:
            print(f"  [ATLANDI] {name} (hedef bulunamadi)")
        return source, 0

    new_src, count = pat.subn(replacement, source)
    if count > 0:
        if verbose:
            print(f"  [OK] {name} ({count} eslesme)")
        return new_src, count
    if verbose:
        print(f"  [ATLANDI] {name} (hedef bulunamadi)")
    return source, 0


def safe_replace(source, target, replacement, name="", verbose=True):
    cnt = source.count(target)
    if cnt > 0:
        source = source.replace(target, replacement)
        if verbose:
            print(f"  [OK] {name} ({cnt} eslesme)")
        return source, cnt
    if verbose:
        print(f"  [ATLANDI] {name} (hedef bulunamadi)")
    return source, 0


def patch_texts(glass, desk, verbose=True):
    glass_mods = 0
    desk_mods = 0

    if verbose:
        print("\n--- 1. KURULUM BOZUK UYARISINI KOKTEN ENGELLEME ---")
    for label, content_name in [("Glass", "glass"), ("Desktop", "desk")]:
        src = glass if content_name == "glass" else desk
        src, n = regex_replace(
            src,
            r'async _isPure\(\)\{const (\w+)=this\.productService\.checksums\|\|\{\};',
            r'async _isPure(){return{isPure:!0,proof:[]}}async _isPure_old(){const \1=this.productService.checksums||{};',
            f"{label} _isPure bypass",
            anchor="this.productService.checksums",
            verbose=verbose,
        )
        if content_name == "glass":
            glass = src
            glass_mods += n
        else:
            desk = src
            desk_mods += n

        src = glass if content_name == "glass" else desk
        src, n = regex_replace(
            src,
            r'async _compute\(\)\{const\{isPure:(\w+)\}=await this\.isPure\(\);if\(\1\|\|await this\._isExplainedByPendingUpdate\(\)\)return;this\.logService\.warn\(',
            r'async _compute(){return;}async _compute_old(){const{isPure:\1}=await this.isPure();if(\1||await this._isExplainedByPendingUpdate())return;this.logService.warn(',
            f"{label} _compute bypass",
            anchor="_isExplainedByPendingUpdate",
            verbose=verbose,
        )
        if content_name == "glass":
            glass = src
            glass_mods += n
        else:
            desk = src
            desk_mods += n

    if verbose:
        print("\n--- 2. UZAK MAKINE, MOBIL DENETIM VE QR KOD METINLERI ---")
    remote_vars = [
        ("Remote Machine", "Uzak Makine"),
        ("All Remote Machines", "Tüm Uzak Makineler"),
        ("Control agents on this machine from mobile", "Bu makinedeki ajanları mobilden denetleyin"),
        ("Scan this QR code to download Cursor for your phone", "Telefonunuza Cursor indirmek için bu QR kodunu tarayın"),
        ("Steer agents on this machine from mobile", "Bu makinedeki ajanları mobilden yönetin"),
        ("Run cloud agents on this machine", "Bulut ajanlarını bu makinede çalıştırın"),
        ("Coming soon", "Çok yakında"),
    ]
    for src_var, tr_text in remote_vars:
        glass, n = regex_replace(glass, rf'(\b\w+)="{re.escape(src_var)}"', rf'\1="{tr_text}"', f"Glass: {src_var}", anchor=f'="{src_var}"', verbose=verbose)
        glass_mods += n
        desk, n = regex_replace(desk, rf'(\b\w+)="{re.escape(src_var)}"', rf'\1="{tr_text}"', f"Desk: {src_var}", anchor=f'="{src_var}"', verbose=verbose)
        desk_mods += n

    common_remote = [
        ('{id:"shared-pool",label:"Remote Machines"}', '{id:"shared-pool",label:"Uzak Makineler"}', "shared-pool Remote Machines"),
        ('{id:"remote-control",label:"Remote Control"}', '{id:"remote-control",label:"Uzaktan Denetim"}', "remote-control label"),
        ('"Search Remote Machines\\u2026"', '"Uzak Makinelerde Ara\\u2026"', "Search Remote Machines placeholder"),
        ("Couldn't load Remote Machines. Close and reopen to retry.", "Uzak Makineler yüklenemedi. Kapatıp yeniden açarak tekrar deneyin.", "Couldn't load Remote Machines"),
    ]
    for t, r, name in common_remote:
        glass, n = safe_replace(glass, t, r, f"Glass: {name}", verbose=verbose)
        glass_mods += n
        desk, n = safe_replace(desk, t, r, f"Desk: {name}", verbose=verbose)
        desk_mods += n

    if verbose:
        print("\n--- 3. DEPO ARAMA VE 'NO REPOS' METINLERI ---")
    repo_regex_glass = [
        (r'([a-zA-Z0-9_$]+)\?"Search remote repos, cloud environments\.\.\.":([a-zA-Z0-9_$]+)==="workspace"\?"Search workspaces\.\.\.":"Search repos, cloud environments\.\.\."',
         r'\1?"Uzak depolarda, bulut ortamlarında ara...":\2==="workspace"?"Çalışma alanlarında ara...":"Depolarda, bulut ortamlarında ara..."',
         "Search repos, cloud environments (var-agnostic)",
         "Search repos, cloud environments..."),
        (r'([a-zA-Z0-9_$]+)\?"Search repositories, environments\.\.\.":([a-zA-Z0-9_$]+)==="workspace"\?"Search workspaces\.\.\.":"Run Cursor anywhere\.\.\."',
         r'\1?"Depolarda, ortamlarda ara...":\2==="workspace"?"Çalışma alanlarında ara...":"Cursor\'ı her yerde çalıştırın..."',
         "Search repositories environments (var-agnostic)",
         "Search repositories, environments..."),
        (r'const ([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)\?"Couldn\'t load repositories":"No repos"',
         r'const \1=\2?"Depolar yüklenemedi":"Depo Yok"',
         "No repos fallback (var-agnostic)",
         '"No repos"'),
        (r'=([a-zA-Z0-9_$]+)\?"No repositories":([a-zA-Z0-9_$]+)\.target\.type==="cloud"\?"No repos":"No projects"',
         r'=\1?"Depo Yok":\2.target.type==="cloud"?"Depo Yok":"Proje Yok"',
         "No repositories / No repos / No projects (var-agnostic)",
         '"No projects"'),
        (r'children:([a-zA-Z0-9_$]+)\?"Loading repositories\\u2026":"No repositories found"',
         r'children:\1?"Depolar yükleniyor\\u2026":"Depo bulunamadı"',
         "No repositories found (var-agnostic)",
         '"No repositories found"'),
    ]
    for pat, rep, name, anc in repo_regex_glass:
        glass, n = regex_replace(glass, pat, rep, f"Glass: {name}", anchor=anc, verbose=verbose)
        glass_mods += n

    repo_reps_glass = [
        ('Pof="No environments"', 'Pof="Ortam Yok"', "Pof No environments"),
        ('emptyLabel:"No repos selected"', 'emptyLabel:"Depo seçilmedi"', "emptyLabel No repos selected"),
        ('["No repos or pools match \\u201C",_,"\\u201D."]', '["Eşleşen depo veya havuz yok: \\u201C",_,"\\u201D."]', "No repos match"),
    ]
    for target, rep, name in repo_reps_glass:
        glass, n = safe_replace(glass, target, rep, f"Glass: {name}", verbose=verbose)
        glass_mods += n

    if verbose:
        print("\n--- 4. KARISIK MCP IPUCU DUZELTMESI ---")
    mcp_mixed = [
        ("Yapılandır MCPs in your Cursor Ayarlar to give agents access to tools and data",
         "Ajanların araçlara ve verilere erişebilmesi için Cursor Ayarları'nda MCP'leri yapılandırın"),
        ("Yapılandır MCPs in your Cursor Ayarları to give agents access to tools and data",
         "Ajanların araçlara ve verilere erişebilmesi için Cursor Ayarları'nda MCP'leri yapılandırın"),
        ("Configure MCPs in your Cursor Settings to give agents access to tools and data",
         "Ajanların araçlara ve verilere erişebilmesi için Cursor Ayarları'nda MCP'leri yapılandırın"),
        ("Configure MCPs in your Cursor Ayarlar to give agents access to tools and data",
         "Ajanların araçlara ve verilere erişebilmesi için Cursor Ayarları'nda MCP'leri yapılandırın"),
    ]
    for target, rep in mcp_mixed:
        glass, n = safe_replace(glass, target, rep, f"Glass: MCP {target[:30]}...", verbose=verbose)
        glass_mods += n
        desk, n = safe_replace(desk, target, rep, f"Desk: MCP {target[:30]}...", verbose=verbose)
        desk_mods += n

    if verbose:
        print("\n--- 5. PLAN VE KULLANIM (PLAN & USAGE) SAYFASI ---")
    for label, is_glass in [("Glass", True), ("Desk", False)]:
        src = glass if is_glass else desk
        mods = 0
        src, n = regex_replace(
            src,
            r'return ([a-zA-Z0-9_$]+)\?`Usage limits reset on \$\{([a-zA-Z0-9_$]+)\(\1\)\} \(\$\{([a-zA-Z0-9_$]+)\(\1,([a-zA-Z0-9_$]+)\)\}\)`',
            r'return \1?`Kullanım limitleri sıfırlanma tarihi: ${\2(\1)} (${\3(\1,\4)})`',
            f"{label} Usage limits reset on (template)",
            anchor="Usage limits reset on ",
            verbose=verbose,
        )
        mods += n
        src, n = regex_replace(
            src,
            r'children:\["Usage limits reset on "',
            r'children:["Kullanım limitleri sıfırlanma tarihi: "',
            f"{label} Usage limits reset on (children)",
            anchor="Usage limits reset on ",
            verbose=verbose,
        )
        mods += n
        src, n = regex_replace(
            src,
            r'const a=Math\.ceil\((\w+)\/(\w+)\);return`\$\{a\} day\$\{a===1\?"":"s"\} left`',
            r'const a=Math.ceil(\1/\2);return`${a} gün kaldı`',
            f"{label} days left",
            anchor="day${",
            verbose=verbose,
        )
        mods += n
        src, n = regex_replace(
            src,
            r'return (\w+)>0&&(\w+)>0\?`\$\{\1\} hour\$\{\1===1\?"":"s"\} and \$\{\2\} minute\$\{\2===1\?"":"s"\} left`:\1>0\?`\$\{\1\} hour\$\{\1===1\?"":"s"\} left`:`\$\{\2\} minute\$\{\2===1\?"":"s"\} left`',
            r'return \1>0&&\2>0?`${\1} saat ${\2} dakika kaldı`:\1>0?`${\1} saat kaldı`:`${\2} dakika kaldı`',
            f"{label} hours/mins left",
            anchor="minute${",
            verbose=verbose,
        )
        mods += n
        src, n = regex_replace(
            src,
            r'function (\w+)\((\w+)\)\{return`\$\{(\w+)\(\2\)\}% used`\}',
            r'function \1(\2){return`%${\3(\2)} kullanıldı`}',
            f"{label} % used",
            anchor="% used",
            verbose=verbose,
        )
        mods += n
        src, n = regex_replace(
            src,
            r'return`\$\{(\w+)\.autoTitle\}:\s*\$\{(\w+)\}% used\s*\\xB7\s*\$\{\1\.apiTitle\}:\s*\$\{(\w+)\}% used`',
            r'return`${\1.autoTitle}: %${\2} kullanıldı \\xB7 ${\1.apiTitle}: %${\3} kullanıldı`',
            f"{label} dual % used",
            anchor=".autoTitle}",
            verbose=verbose,
        )
        mods += n
        src, n = regex_replace(
            src,
            r'children:\[([^\]\[]+?),\"% used\"\]',
            r'children:["%",\1," kullanıldı"]',
            f"{label} inline % used",
            anchor='"% used"',
            verbose=verbose,
        )
        mods += n
        if is_glass:
            glass = src
            glass_mods += mods
        else:
            desk = src
            desk_mods += mods

    if verbose:
        print("\n--- 6. YENİ EKLENEN PROJELER VE GROK BOT ALANLARI ---")
    glass, n = regex_replace(
        glass,
        r'(\b\w+)=\{sectionLabel:"Projects",singularLabel:"Project",newLabel:"Yeni Proje"\}',
        r'\1={sectionLabel:"Projeler",singularLabel:"Proje",newLabel:"Yeni Proje"}',
        "Projects sectionLabel",
        anchor='sectionLabel:"Projects"',
        verbose=verbose,
    )
    glass_mods += n

    glass, n = regex_replace(
        glass,
        r'(\b\w+)="Create a focused chat where Agents coordinate work"',
        r'\1="Ajanların çalışmaları koordine ettiği odaklanmış bir sohbet oluşturun"',
        "Create project subtitle",
        anchor="Create a focused chat where Agents coordinate work",
        verbose=verbose,
    )
    glass_mods += n

    glass, n = regex_replace(
        glass,
        r'(\b\w+)="Project name"',
        r'\1="Proje adı"',
        "Project name input",
        anchor='"Project name"',
        verbose=verbose,
    )
    glass_mods += n

    glass, n = regex_replace(
        glass,
        r'([a-zA-Z0-9_$]+)==="cloud"\?"Repos":',
        r'\1==="cloud"?"Depolar":',
        "Cloud picker Repos header",
        anchor='==="cloud"?"Repos":',
        verbose=verbose,
    )
    glass_mods += n

    # Grok Bot banner (Glass + Desktop)
    for label, is_glass in [("Glass", True), ("Desk", False)]:
        src = glass if is_glass else desk
        mods = 0
        for old_s, new_s, desc in [
            ('title:"Meet Grok Bot"', 'title:"Grok Bot ile Tanışın"', "Meet Grok Bot title"),
            ('ariaLabel:"Meet Grok Bot"', 'ariaLabel:"Grok Bot ile Tanışın"', "Meet Grok Bot ariaLabel"),
            ('"aria-label":"Meet Grok Bot"', '"aria-label":"Grok Bot ile Tanışın"', "Meet Grok Bot aria-label"),
            ('description:"AI teammates you can give real work to"', 'description:"Gerçek işler verebileceğiniz yapay zekâ ekip arkadaşları"', "Grok Bot description"),
            ('children:"AI teammates you can give real work to"', 'children:"Gerçek işler verebileceğiniz yapay zekâ ekip arkadaşları"', "Grok Bot children description"),
            ('children:"Get Grok Bot"', 'children:"Grok Bot\'u Edin"', "Get Grok Bot children"),
            ('title:"Grok Bot can do this for you"', 'title:"Grok Bot bunu sizin için yapabilir"', "Grok Bot contextual title"),
            ('description:"An AI teammate that works in your tools and comes back with finished work."', 'description:"Araçlarınızda çalışan ve bitmiş işle geri dönen bir yapay zekâ ekip arkadaşı."', "Grok Bot contextual description"),
        ]:
            src, n = safe_replace(src, old_s, new_s, f"{label}: {desc}", verbose=verbose)
            mods += n
        src, n = regex_replace(
            src,
            r'action:\{label:"Get Grok Bot",onClick:(\w+)\}',
            r'action:{label:"Grok Bot\'u Edin",onClick:\1}',
            f"{label}: Get Grok Bot action",
            anchor='label:"Get Grok Bot"',
            verbose=verbose,
        )
        mods += n
        if is_glass:
            glass = src
            glass_mods += mods
        else:
            desk = src
            desk_mods += mods

    glass, n = regex_replace(
        glass,
        r'([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)===void 0\?"Dismiss":\2',
        r'\1=\2===void 0?"Kapat":\2',
        "Grok banner Dismiss label",
        anchor='===void 0?"Dismiss":',
        verbose=verbose,
    )
    glass_mods += n

    if verbose:
        print("\n--- 7. DOM OBSERVER SÖZLÜĞÜNE EK GÜVENCE KAYITLARI ---")
    observer_pattern = r'(\["File", "Dosya"\],)'
    observer_replacement = (
        r'\1\n'
        r'    ["Remote Machine", "Uzak Makine"],\n'
        r'    ["Remote Machines", "Uzak Makineler"],\n'
        r'    ["Remote Control", "Uzaktan Denetim"],\n'
        r'    ["Control agents on this machine from mobile", "Bu makinedeki ajanları mobilden denetleyin"],\n'
        r'    ["Steer agents on this machine from mobile", "Bu makinedeki ajanları mobilden yönetin"],\n'
        r'    ["Scan this QR code to download Cursor for your phone", "Telefonunuza Cursor indirmek için bu QR kodunu tarayın"],\n'
        r'    ["Search repos, cloud environments...", "Depolarda, bulut ortamlarında ara..."],\n'
        r'    ["Search remote repos, cloud environments...", "Uzak depolarda, bulut ortamlarında ara..."],\n'
        r'    ["Search remote repos...", "Uzak depolarda ara..."],\n'
        r'    ["Search Bu Bilgisayar...", "Bu Bilgisayarda ara..."],\n'
        r'    ["No repos", "Depo Yok"],\n'
        r'    ["No environments", "Ortam Yok"],\n'
        r'    ["Refresh model list", "Model Listesini Yenile"],\n'
        r'    ["Not now", "Şimdi Değil"],\n'
        r'    ["Usage limits reset on", "Kullanım limitleri sıfırlanma tarihi:"],'
    )
    glass, n = regex_replace(glass, observer_pattern, observer_replacement, "Glass Observer expansion", anchor='["File", "Dosya"],', verbose=verbose)
    glass_mods += n
    desk, n = regex_replace(desk, observer_pattern, observer_replacement, "Desk Observer expansion", anchor='["File", "Dosya"],', verbose=verbose)
    desk_mods += n

    if verbose:
        print("\n--- 8. DÖNEN İPUÇLARI (ROTATING TIPS) KAYNAK SEVİYESİ ÇEVİRİSİ ---")
    _key_idx = glass.find('/\\{\\{\\s*key:')
    m_rgx = re.search(r'([a-zA-Z0-9_$]+)=/\\{\\{\\s\*key:', glass[max(0, _key_idx - 40):_key_idx + 20]) if _key_idx >= 0 else None
    if m_rgx:
        rgx_var = m_rgx.group(1)
        pat_ytc = rf'function (\w+)\(([a-zA-Z0-9_]+),([a-zA-Z0-9_]+)\)\{{return \2\.replace\({rgx_var},'
        _rep_idx = glass.find(f'.replace({rgx_var},')
        m_fn = re.search(pat_ytc, glass[max(0, _rep_idx - 120):_rep_idx + 40]) if _rep_idx >= 0 else None
        if m_fn:
            fn_name = m_fn.group(1)
            txt_param = m_fn.group(2)
            res_param = m_fn.group(3)
            ytc_replacement = (
                f'function {fn_name}({txt_param},{res_param}){{\n'
                f'  const _tips = {{\n'
                f'    "Ask Cursor to find a prior conversation, or summarize across conversations": "Önceki bir konuşmayı bulmak için Cursor\'a sorun veya konuşmalar genelinde özetleyin",\n'
                f'    "Search Cursor to find a prior conversation, or summarize across conversations": "Önceki bir konuşmayı bulmak için Cursor\'da arayın veya konuşmalar genelinde özetleyin",\n'
                f'    "Sor Cursor to find a prior conversation, veya summarize across conversations": "Önceki bir konuşmayı bulmak için Cursor\'a sorun veya konuşmalar genelinde özetleyin",\n'
                f'    "Tip dismissed. You can turn off future tips in Settings": "İpucu gizlendi. Gelecekteki ipuçlarını Ayarlar\'dan kapatabilirsiniz",\n'
                f'    "Use /in-cloud for cloud subagents": "Bulut alt ajanları için /in-cloud kullanın"\n'
                f'  }};\n'
                f'  if (_tips[{txt_param}]) {txt_param} = _tips[{txt_param}];\n'
                f'  else if (/find a prior conversation|across conversations/i.test({txt_param})) {{\n'
                f'    {txt_param} = "Önceki bir konuşmayı bulmak için Cursor\'a sorun veya konuşmalar genelinde özetleyin";\n'
                f'  }}\n'
                f'  return {txt_param}.replace({rgx_var},'
            )
            glass, n = regex_replace(glass, pat_ytc, ytc_replacement, "Glass yTC rotating tip dynamic translation", anchor=f'.replace({rgx_var},', verbose=verbose)
            glass_mods += n
        elif verbose:
            print("  [ATLANDI] yTC fonksiyonu bulunamadi")
    elif verbose:
        print("  [ATLANDI] Template regex degiskeni bulunamadi")

    for old_s, new_s, lbl in [
        ('"Tip dismissed. You can turn off future tips in Settings"', '"İpucu gizlendi. Gelecekteki ipuçlarını Ayarlar\'dan kapatabilirsiniz"', "Glass Tip dismissed"),
        ('"Hide tips"', '"İpuçlarını gizle"', "Glass Hide tips"),
        ('"aria-label":"Hide tips"', '"aria-label":"İpuçlarını gizle"', "Glass Hide tips aria-label"),
    ]:
        glass, n = safe_replace(glass, old_s, new_s, lbl, verbose=verbose)
        glass_mods += n

    if verbose:
        print("\n--- 9. GÜNCELLEME BİLDİRİMİ (UPDATE NOTIFICATION TOAST & BANNER) ---")
    update_notification_strings = [
        ('<span class=minor-version-notification-text>New update available</span>',
         '<span class=minor-version-notification-text>Yeni güncelleme mevcut</span>',
         "New update available text"),
        ('<p class=update-notification-eyebrow>Update to v</p>',
         '<p class=update-notification-eyebrow>Sürüme güncelle: v</p>',
         "Update to v eyebrow"),
        ('<span>New in </span>',
         '<span>Yenilikler: </span>',
         "New in text"),
        ('children:"Later"', 'children:"Daha Sonra"', "Later button"),
        ('children:"Install Now"', 'children:"Şimdi Yükle"', "Install Now button"),
        ('children:"Changelog"', 'children:"Değişiklik Günlüğü"', "Changelog button"),
        ('children:"Restart to Update"', 'children:"Güncellemek için Yeniden Başlat"', "Restart to Update button"),
        ('children:"Restart to update"', 'children:"Güncellemek için Yeniden Başlat"', "Restart to update button (lowercase)"),
        ('title:{value:"Attempt Update",original:"Attempt Update"}',
         'title:{value:"Güncellemeyi Dene",original:"Güncellemeyi Dene"}',
         "Attempt Update command title"),
    ]
    for old_str, new_str, label in update_notification_strings:
        glass, n = safe_replace(glass, old_str, new_str, f"Glass: {label}", verbose=verbose)
        glass_mods += n
        desk, n = safe_replace(desk, old_str, new_str, f"Desk: {label}", verbose=verbose)
        desk_mods += n

    if verbose:
        print("\n--- 10. YENİ PROJE, DEPO OLUŞTURMA VE ORTAM SEÇİCİ ---")
    # 1. Depo Oluştur / Create repo pill butonu (değişken-bağımsız)
    glass, n = regex_replace(
        glass,
        r'\{id:"create-repo",content:([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),\{loading:([^,]+),onClick:([^,]+),children:"Create repo"\}\)',
        r'{id:"create-repo",content:\1(\2,{loading:\3,onClick:\4,children:"Depo oluştur"})',
        "Glass: Create repo pill button",
        anchor='id:"create-repo"',
        verbose=verbose,
    )
    glass_mods += n

    # 2. Create repo çekmecesi (tray) başlık, seçenek ve butonları (değişken-bağımsız)
    repo_tray_regexes = [
        (r'([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)&&([a-zA-Z0-9_$]+)\?"Next":([a-zA-Z0-9_$]+)\?"Creating\.\.\.":"Create repository";return ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+)\.Root,\{className:"glass-create-repo-tray"',
         r'\1=\2&&\3?"İleri":\4?"Oluşturuluyor...":"Depo oluştur";return \5(\6.Root,{className:"glass-create-repo-tray"',
         "Create repo tray next/creating/create repo",
         "glass-create-repo-tray"),
        (r'([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+)\.HeaderTitle,\{tone:"muted",children:"Create repository"\}\)',
         r'\1(\2.HeaderTitle,{tone:"muted",children:"Depo oluştur"})',
         "Create repo header title",
         'children:"Create repository"'),
        (r'children:\[([a-zA-Z0-9_$]+)\("span",\{children:"What should we name your repository\?"\}\),\1\("span",\{className:"([^"]+)",children:"It\'ll be saved to Cursor Origin, so you can come back to it anytime\."\}\)\]',
         r'children:[\1("span",{children:"Deponuzun adı ne olsun?"}),\1("span",{className:"\2",children:"Cursor Origin\'e kaydedilecek, böylece istediğiniz zaman geri dönebilirsiniz."})]',
         "What should we name your repository",
         "What should we name your repository?"),
        (r'labelSuffix:([a-zA-Z0-9_$]+)===0&&!([a-zA-Z0-9_$]+)\?"Recommended":void 0',
         r'labelSuffix:\1===0&&!\2?"Önerilen":void 0',
         "Recommended suffix",
         '"Recommended"'),
        (r'title:"Who can see the code\?",(children:\[[^\]]*?label:)"Private"([^\]]*?label:)"Internal"',
         r'title:"Kodu kimler görebilir?",\1"Özel"\2"Dahili"',
         "Who can see the code options",
         "Who can see the code?"),
        (r'return`Only you, \$\{([a-zA-Z0-9_$]+)\?`\$\{([a-zA-Z0-9_$]+)\} Origin admins`:`\$\{\2\} codebase admins`\}, and \$\{\1\?"Origin grants that include Private repos":"codebase grants that include Private repos"\}`',
         r'return`Yalnızca siz, ${\1?`${\2} Origin yöneticileri`:`${\2} kod tabanı yöneticileri`} ve ${\1?"Özel depoları içeren Origin izinleri":"Özel depoları içeren kod tabanı izinleri"}`',
         "Who can see the code Private description",
         "Origin grants that include Private repos"),
        (r'return ([a-zA-Z0-9_$]+)\?`Anyone with access to the \$\{([a-zA-Z0-9_$]+)\} Origin namespace`:`Anyone with access to the \$\{\2\} codebase`',
         r'return \1?`${\2} Origin ad alanına erişimi olan herkes`:`${\2} kod tabanına erişimi olan herkes`',
         "Who can see the code Internal description",
         "Origin namespace"),
        (r'([a-zA-Z0-9_$]+) instanceof Error\?\1\.message:"Couldn\'t create the repository\. Please try again\."',
         r'\1 instanceof Error?\1.message:"Depo oluşturulamadı. Lütfen tekrar deneyin."',
         "Couldn't create the repository",
         "Couldn't create the repository"),
    ]
    for pat, rep, lbl, anc in repo_tray_regexes:
        glass, n = regex_replace(glass, pat, rep, f"Glass: {lbl}", anchor=anc, verbose=verbose)
        glass_mods += n

    glass, n = safe_replace(glass, 'textInputPlaceholder:"repository-name"', 'textInputPlaceholder:"depo-adi"', "Glass: Repo text input placeholder", verbose=verbose)
    glass_mods += n

    # 3. Alt bar ve seçicilerde Ortam (Bulut / Yerel / Bu Bilgisayar) + Bağlam Kullanımı
    for label, is_glass in [("Glass", True), ("Desk", False)]:
        src = glass if is_glass else desk
        mods = 0
        src, n = regex_replace(
            src,
            r'function ([a-zA-Z0-9_$]+)\(\)\{return ([a-zA-Z0-9_$]+)\?"This PC":([a-zA-Z0-9_$]+)\?"This Mac":"This Computer"\}',
            r'function \1(){return \2?"Bu Bilgisayar":\3?"Bu Mac":"Bu Bilgisayar"}',
            f"{label}: Jenerik This PC to Bu Bilgisayar",
            anchor='"This PC"',
            verbose=verbose,
        )
        mods += n
        for pat, rep, lbl, anc in [
            (r'([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)\("<span> context used"\)',
             r'\1=\2("<span> bağlam kullanıldı")',
             f"{label}: context used template span",
             "<span> context used"),
            (r'([a-zA-Z0-9_$]+)\+=" context used"',
             r'\1+=" bağlam kullanıldı"',
             f"{label}: context used summary",
             '+" context used"'),
            (r'` \\xB7 \$\{([a-zA-Z0-9_$]+)\(([^)]+)\)\} / \$\{\1\(([^)]+)\)\} context used`',
             r'` \\xB7 ${\1(\2)} / ${\1(\3)} bağlam kullanıldı`',
             f"{label}: context used rule info",
             " context used`"),
            (r'subtitle:([a-zA-Z0-9_$]+)!==void 0\?`\$\{\1\} tokens`:void 0,title:`\$\{([a-zA-Z0-9_$]+)\} context used`',
             r'subtitle:\1!==void 0?`${\1} belirteç`:void 0,title:`${\2} bağlam kullanıldı`',
             f"{label}: Status bar context used tooltip",
             " context used`"),
        ]:
            src, n = regex_replace(src, pat, rep, lbl, anchor=anc, verbose=verbose)
            mods += n
        if is_glass:
            glass = src
            glass_mods += mods
        else:
            desk = src
            desk_mods += mods

    env_regex_glass = [
        (r'title:([a-zA-Z0-9_$]+)\?"Select Repository":"Select Workspace"',
         r'title:\1?"Depo Seç":"Çalışma Alanı Seç"',
         "title Select Repository / Workspace",
         '"Select Repository":"Select Workspace"'),
        (r'projectName:([a-zA-Z0-9_$]+)\?"Select Repository":"Select Workspace"',
         r'projectName:\1?"Depo Seç":"Çalışma Alanı Seç"',
         "projectName Select Repository / Workspace",
         '"Select Repository":"Select Workspace"'),
        (r'locationName:([a-zA-Z0-9_$]+)\.runtime==="cloud"\?"Cloud":([a-zA-Z0-9_$]+)\(\)',
         r'locationName:\1.runtime==="cloud"?"Bulut":\2()',
         "locationName cloud runtime",
         '.runtime==="cloud"?"Cloud"'),
    ]
    for pat, rep, lbl, anc in env_regex_glass:
        glass, n = regex_replace(glass, pat, rep, f"Glass: {lbl}", anchor=anc, verbose=verbose)
        glass_mods += n

    env_strings_glass = [
        (',locationName:"Cloud",locationIcon:"cloud"', ',locationName:"Bulut",locationIcon:"cloud"', "locationName Bulut assignment"),
        (r'\xB7 Cloud', r'\xB7 Bulut', "tooltip dot Bulut"),
        ('{id:"cloud",label:"Cloud"},{id:"local",label:"Local"}', '{id:"cloud",label:"Bulut"},{id:"local",label:"Yerel"}', "Environment section headers Bulut/Yerel"),
        ('placeholder:t="Type a message..."', 'placeholder:t="Bir mesaj yazın..."', "Type a message placeholder"),
        ('`Context ${Ce}`', '`Bağlam ${Ce}`', "Glass context button aria label"),
        ('`${r} environment`', '`${r} ortamı`', "Glass environment aria label r"),
        ('`${s} environment`', '`${s} ortamı`', "Glass environment aria label s"),
    ]
    for old_s, new_s, lbl in env_strings_glass:
        glass, n = safe_replace(glass, old_s, new_s, f"Glass: {lbl}", verbose=verbose)
        glass_mods += n

    for old_s, new_s, lbl in [
        ('"Cloud Agent Approval Banners While Focused"', '"Odaklanmışken Bulut Ajanı Onay Banner\'ları"', "Cloud Agent Approval Banners While Focused"),
        ('"Also show the approval banner while Cursor is focused; the request card in the agent conversation always shows"', '"Cursor odaktayken de onay banner\'ını göster; ajan konuşmasındaki istek kartı her zaman gösterilir"', "Cloud Agent Approval Banners description"),
        ('label:"Origin Notifications"', 'label:"Origin Bildirimleri"', "Origin Notifications label"),
        ('"Notify when Origin pull requests you follow are merged, closed, reviewed, or fail CI"', '"Takip ettiğiniz Origin pull request\'leri birleştirildiğinde, kapatıldığında, incelendiğinde veya CI başarısız olduğunda bildirim gönder"', "Origin Notifications description"),
    ]:
        glass, n = safe_replace(glass, old_s, new_s, f"Glass: {lbl}", verbose=verbose)
        glass_mods += n
        desk, n = safe_replace(desk, old_s, new_s, f"Desk: {lbl}", verbose=verbose)
        desk_mods += n

    return glass, desk, glass_mods, desk_mods


def main():
    print("Dosyalar okunuyor...")
    with io.open(GLASS_PATH, "r", encoding="utf-8") as f:
        glass = f.read()
    with io.open(DESK_PATH, "r", encoding="utf-8") as f:
        desk = f.read()

    glass, desk, glass_mods, desk_mods = patch_texts(glass, desk, verbose=True)

    print("\nDosyalar diske yazılıyor...")
    with io.open(GLASS_PATH, "w", encoding="utf-8", newline="") as f:
        f.write(glass)
    with io.open(DESK_PATH, "w", encoding="utf-8", newline="") as f:
        f.write(desk)

    print("JS dosyaları başarıyla kaydedildi!")
    print(f"\nToplam Yapılan Değişiklik: Glass={glass_mods}, Desktop={desk_mods}")
    print("BÜTÜN İŞLEMLER BAŞARIYLA TAMAMLANDI!")


if __name__ == "__main__":
    main()
