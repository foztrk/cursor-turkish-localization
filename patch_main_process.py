# -*- coding: utf-8 -*-
"""Electron Main Process (out/main.js) icerisindeki Windows Sistem Tepsisi (Tray Menu)
ve ana surec diyaloglarini Turkcelestirir.
"""
import io
import os
import re

MAIN_REPS = [
    # Sistem Tepsisi (Tray Menu)
    ('label:"Clear All Notifications"', 'label:"Tüm Bildirimleri Temizle"'),
    ('label:"Open Cursor"', 'label:"Cursor\'ı Aç"'),
    ('label:"Settings",click:', 'label:"Ayarlar",click:'),
    ('label:"Quit",click:', 'label:"Çıkış",click:'),
    ('label:"No recent agents"', 'label:"Son Kullanılan Ajan Yok"'),
    ('label:"Log In",click:', 'label:"Giriş Yap",click:'),
    ('label:"Sign Up",click:', 'label:"Kaydol",click:'),
    ('label:"Unread",enabled:!1', 'label:"Okunmamış",enabled:!1'),
    ('return`${e} more unread`', 'return`${e} okunmamış daha`'),
    ('newComposerActionLabel??"New Agent"', 'newComposerActionLabel??"Yeni Ajan"'),
    ('this.createComposerMenuItem(s,`Agent ${i+1}`)', 'this.createComposerMenuItem(s,`Ajan ${i+1}`)'),
    ('r.name||`Agent ${s+1}`', 'r.name||`Ajan ${s+1}`'),
    ('label:r.label,enabled:!1})', 'label:r.label==="No Repo"?"Depo Yok":r.label==="Projects"?"Projeler":r.label,enabled:!1})'),

    # Harici Baglanti Diyalogu
    ('buttons:["Cancel","Open"],defaultId:0,cancelId:0,title:"Open External Link",message:"Do you want to open this link?",detail:`${e}\n\nThis will open in an external application.`',
     'buttons:["İptal","Aç"],defaultId:0,cancelId:0,title:"Harici Bağlantıyı Aç",message:"Bu bağlantıyı açmak istiyor musunuz?",detail:`${e}\n\nBu bağlantı harici bir uygulamada açılacak.`'),
]


MISSING_IPC_MARKER = '/* CURSOR_TR_MISSING_IPC_V1 */'

MISSING_IPC_BLOCK = r'''
/* CURSOR_TR_MISSING_IPC_V1 */
import { ipcMain as __cursorTrIpcMain, app as __cursorTrApp, webContents as __cursorTrWebContents } from "electron";
import * as __cursorTrFs from "node:fs";
import * as __cursorTrPath from "node:path";
import * as __cursorTrOs from "node:os";
(() => {
  try {
    if (globalThis.__cursorTrMissingIpcBound) return;
    globalThis.__cursorTrMissingIpcBound = true;
    const repoDir = __cursorTrPath.join(__cursorTrOs.homedir(), "cursor-turkish-localization");
    const outFile = __cursorTrFs.existsSync(repoDir)
      ? __cursorTrPath.join(repoDir, "eksik-ekran-metinleri.json")
      : __cursorTrPath.join(__cursorTrApp.getPath("userData"), "cursor-tr-missing.json");
    let store = null;
    let timer = null;
    const ensureStore = () => {
      if (store) return store;
      store = {};
      try {
        if (__cursorTrFs.existsSync(outFile)) {
          const parsed = JSON.parse(__cursorTrFs.readFileSync(outFile, "utf8"));
          if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) store = parsed;
        }
      } catch {}
      return store;
    };
    const flush = () => {
      timer = null;
      try {
        if (!store) return;
        __cursorTrFs.writeFileSync(outFile, JSON.stringify(store, null, 2), "utf8");
      } catch {}
    };
    const bootFile = __cursorTrFs.existsSync(repoDir)
      ? __cursorTrPath.join(repoDir, "_boot_status.json")
      : __cursorTrPath.join(__cursorTrApp.getPath("userData"), "_boot_status.json");
    __cursorTrIpcMain.on("vscode:cursorTrBootStatus", (_ev, payload) => {
      try {
        if (!payload || typeof payload !== "object") return;
        globalThis.__cursorTrWorkbenchReported = true;
        __cursorTrFs.writeFileSync(bootFile, JSON.stringify(payload, null, 2), "utf8");
      } catch {}
    });
    const __cursorTrBootErrors = [];
    const __cursorTrNoteErr = (msg) => {
      if (!msg) return;
      const s = String(msg).slice(0, 300);
      if (__cursorTrBootErrors.length < 20 && !__cursorTrBootErrors.includes(s)) {
        __cursorTrBootErrors.push(s);
      }
    };
    const __cursorTrTrackedWc = new WeakSet();
    const __cursorTrAttachWc = (wc) => {
      try {
        if (!wc || wc.isDestroyed() || __cursorTrTrackedWc.has(wc)) return;
        __cursorTrTrackedWc.add(wc);
        wc.on("console-message", (evOrDetails, levelArg, msgArg) => {
          try {
            const isObj = evOrDetails && typeof evOrDetails === "object" && "level" in evOrDetails;
            const lvl = isObj ? evOrDetails.level : levelArg;
            const msg = isObj ? evOrDetails.message : msgArg;
            if ((lvl === "error" || lvl === 3) && msg && /missing ref|SyntaxError|ReferenceError|TypeError|uncaught/i.test(String(msg))) {
              __cursorTrNoteErr(`console.error: ${msg}`);
            }
          } catch {}
        });
        wc.on("did-fail-load", (_e, code, desc, _url, isMain) => {
          if (isMain && code !== -3) __cursorTrNoteErr(`did-fail-load(${code}): ${desc}`);
        });
        wc.on("preload-error", (_e, _pp, err) => {
          __cursorTrNoteErr(`preload-error: ${err?.message || err}`);
        });
        wc.on("render-process-gone", (_e, details) => {
          if (details?.reason && details.reason !== "clean-exit") {
            __cursorTrNoteErr(`render-process-gone: ${details.reason}`);
          }
        });
        const probeWin = () => {
          try {
            if (wc.isDestroyed() || globalThis.__cursorTrWorkbenchReported) return;
            const url = typeof wc.getURL === "function" ? wc.getURL() : "";
            const wtype = typeof wc.getType === "function" ? wc.getType() : "";
            if (wtype !== "window" && !/renderer\/index\.html|molten/i.test(url)) return;
            if (!url || url === "about:blank" || url.startsWith("data:")) return;
            wc.executeJavaScript(`(() => {
              try {
                if (!window.__cursorTrMoltenErrBound) {
                  window.__cursorTrMoltenErrBound = true;
                  window.__cursorTrMoltenErrs = [];
                  window.addEventListener("error", (ev) => {
                    const m = String(ev?.message || ev?.error?.message || "window error");
                    if (/missing ref|SyntaxError|ReferenceError|TypeError|uncaught/i.test(m)) window.__cursorTrMoltenErrs.push(m);
                  });
                  window.addEventListener("unhandledrejection", (ev) => {
                    const m = String(ev?.reason?.message || ev?.reason || "unhandledrejection");
                    if (/missing ref|SyntaxError|ReferenceError|TypeError|uncaught/i.test(m)) window.__cursorTrMoltenErrs.push(m);
                  });
                }
                const root = document.querySelector("#root");
                const wb = !!document.querySelector(".monaco-workbench");
                const bl = document.body ? document.body.innerHTML.length : 0;
                const rl = root ? root.innerHTML.length : 0;
                const errs = Array.isArray(window.__cursorTrMoltenErrs) ? window.__cursorTrMoltenErrs.slice(0, 10) : [];
                return { title: document.title || "", url: location.href, wb, bodyLen: bl, rootLen: rl, errs };
              } catch (e) {
                return { title: "", url: "", wb: false, bodyLen: 0, rootLen: 0, errs: [String(e)] };
              }
            })()`, true).then((res) => {
              if (!res || globalThis.__cursorTrWorkbenchReported || res.wb) return;
              const errs = [...__cursorTrBootErrors, ...(res.errs || [])].slice(0, 10);
              if (errs.length > 0 || (res.rootLen >= 200 && res.bodyLen >= 2000)) {
                __cursorTrFs.writeFileSync(bootFile, JSON.stringify({
                  ok: errs.length === 0 && res.rootLen >= 200 && res.bodyLen >= 2000,
                  renderer: "molten",
                  title: res.title || "",
                  url: res.url || "",
                  bodyLen: res.bodyLen || 0,
                  rootLen: res.rootLen || 0,
                  workbenchLoaded: res.rootLen >= 200,
                  collectorActive: false,
                  missingCount: 0,
                  errors: errs,
                  ts: Date.now()
                }, null, 2), "utf8");
              }
            }).catch(() => {});
          } catch {}
        };
        wc.on("did-finish-load", () => {
          for (const ms of [800, 2000, 4500, 8000]) {
            const t = setTimeout(probeWin, ms);
            if (typeof t.unref === "function") t.unref();
          }
        });
      } catch {}
    };
    __cursorTrApp.on("web-contents-created", (_ev, wc) => __cursorTrAttachWc(wc));
    const __cursorTrPoll = setInterval(() => {
      try {
        if (globalThis.__cursorTrWorkbenchReported) {
          clearInterval(__cursorTrPoll);
          return;
        }
        const wcs = typeof __cursorTrWebContents?.getAllWebContents === "function"
          ? __cursorTrWebContents.getAllWebContents()
          : [];
        for (const wc of wcs) {
          __cursorTrAttachWc(wc);
          if (!wc.isDestroyed() && typeof wc.isLoading === "function" && !wc.isLoading()) {
            const url = typeof wc.getURL === "function" ? wc.getURL() : "";
            const wtype = typeof wc.getType === "function" ? wc.getType() : "";
            if ((wtype === "window" || /renderer\/index\.html|molten/i.test(url)) && url && !url.startsWith("data:") && url !== "about:blank") {
              wc.executeJavaScript(`(() => {
                try {
                  const root = document.querySelector("#root");
                  const wb = !!document.querySelector(".monaco-workbench");
                  const bl = document.body ? document.body.innerHTML.length : 0;
                  const rl = root ? root.innerHTML.length : 0;
                  const errs = Array.isArray(window.__cursorTrMoltenErrs) ? window.__cursorTrMoltenErrs.slice(0, 10) : [];
                  return { title: document.title || "", url: location.href, wb, bodyLen: bl, rootLen: rl, errs };
                } catch (e) { return null; }
              })()`, true).then((res) => {
                if (!res || globalThis.__cursorTrWorkbenchReported || res.wb) return;
                const errs = [...__cursorTrBootErrors, ...(res.errs || [])].slice(0, 10);
                if (errs.length > 0 || (res.rootLen >= 200 && res.bodyLen >= 2000)) {
                  __cursorTrFs.writeFileSync(bootFile, JSON.stringify({
                    ok: errs.length === 0 && res.rootLen >= 200 && res.bodyLen >= 2000,
                    renderer: "molten",
                    title: res.title || "",
                    url: res.url || "",
                    bodyLen: res.bodyLen || 0,
                    rootLen: res.rootLen || 0,
                    workbenchLoaded: res.rootLen >= 200,
                    collectorActive: false,
                    missingCount: 0,
                    errors: errs,
                    ts: Date.now()
                  }, null, 2), "utf8");
                  if (errs.length === 0 && res.rootLen >= 200) clearInterval(__cursorTrPoll);
                }
              }).catch(() => {});
            }
          }
        }
      } catch {}
    }, 1000);
    if (typeof __cursorTrPoll.unref === "function") __cursorTrPoll.unref();
    __cursorTrIpcMain.on("vscode:cursorTrMissing", (_ev, batch) => {
      try {
        if (!Array.isArray(batch) || batch.length === 0) return;
        const db = ensureStore();
        let keys = Object.keys(db).length;
        const now = new Date().toISOString();
        let dirty = false;
        for (const item of batch) {
          if (!item || typeof item.text !== "string") continue;
          const text = item.text.trim();
          if (text.length < 2 || text.length > 200) continue;
          const existing = db[text];
          if (existing) {
            existing.count = (existing.count || 1) + 1;
            existing.lastSeen = now;
            dirty = true;
          } else if (keys < 2000) {
            db[text] = {
              count: 1,
              firstSeen: now,
              lastSeen: now,
              kind: typeof item.kind === "string" ? item.kind : "text",
              tag: typeof item.tag === "string" ? item.tag : "",
            };
            keys += 1;
            dirty = true;
          }
        }
        if (dirty && !timer) {
          timer = setTimeout(flush, 3000);
          if (typeof timer.unref === "function") timer.unref();
        }
      } catch {}
    });
  } catch {}
})();
'''.lstrip('\n')


def patch_main(fname='main.js'):
    if not os.path.exists(fname):
        print(f'{fname} bulunamadi, atlaniyor.')
        return

    with io.open(fname, 'r', encoding='utf-8') as f:
        content = f.read()

    if MISSING_IPC_MARKER in content:
        content = content[:content.index(MISSING_IPC_MARKER)].rstrip()

    orig_len = len(content)
    total_reps = 0

    for old_s, new_s in MAIN_REPS:
        cnt = content.count(old_s)
        if cnt > 0:
            content = content.replace(old_s, new_s)
            total_reps += cnt
        else:
            print(f'  [BILGI] Kalip bulunamadi veya zaten uygulanmis: {old_s[:40]}...')

    content = content.rstrip() + '\n\n' + MISSING_IPC_BLOCK
    total_reps += 1

    with io.open(fname, 'w', encoding='utf-8', newline='') as f:
        f.write(content)

    print(f'[{fname}] Toplam {total_reps} degisim uygulandi (eksik-ekran IPC dahil). (Boyut farki: {len(content) - orig_len} bayt)')

    app_dir = os.path.dirname(os.path.dirname(os.path.abspath(fname)))
    if not os.path.isdir(os.path.join(app_dir, 'extensions')):
        app_dir = r'C:\Program Files\cursor\resources\app'
    if os.path.isdir(os.path.join(app_dir, 'extensions')):
        patch_mcp_windows_hide(app_dir, ignore_perm=True)


def patch_mcp_windows_hide(app_dir=r'C:\Program Files\cursor\resources\app', ignore_perm=False):
    """Cursor MCP eklentilerindeki `"" in process` / `isElectron()` windowsHide bugini ve eksik bayraklari duzeltir."""
    targets = [
        (os.path.join(app_dir, 'extensions', 'cursor-mcp', 'dist', 'main.js'),
         re.compile(r'windowsHide:"win32"===([a-zA-Z0-9_$]+)\.platform&&""in \1'),
         r'windowsHide:"win32"===\1.platform'),
        (os.path.join(app_dir, 'extensions', 'cursor-agent-host', 'dist', 'main.js'),
         re.compile(r'windowsHide:"win32"===([a-zA-Z0-9_$]+)\.platform&&""in \1'),
         r'windowsHide:"win32"===\1.platform'),
        (os.path.join(app_dir, 'extensions', 'cursor-agent-host', 'dist', 'agent-host-daemon', 'dist', 'bin', 'daemon.cjs'),
         re.compile(r'windowsHide:([a-zA-Z0-9_$.]+)\.platform==="win32"&&isElectron\(\)'),
         r'windowsHide:\1.platform==="win32"'),
        (os.path.join(app_dir, 'out', 'vs', 'code', 'electron-utility', 'mcpProcess', 'mcpProcessMain.js'),
         re.compile(r'(\{stdio:\["ignore","ignore","pipe"\],timeout:[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+,shell:!1)(\})'),
         r'\1,windowsHide:!0\2'),
    ]
    for p, pat, rep in targets:
        if not os.path.exists(p):
            continue
        with io.open(p, 'r', encoding='utf-8') as f:
            s = f.read()
        s2, cnt = pat.subn(rep, s)
        if cnt > 0:
            try:
                with io.open(p, 'w', encoding='utf-8', newline='') as f:
                    f.write(s2)
                print(f'[{os.path.relpath(p, app_dir)}] {cnt} windowsHide duzeltmesi uygulandi.')
            except PermissionError:
                if not ignore_perm:
                    raise
                print(f'[{os.path.relpath(p, app_dir)}] Yazma izni bekleniyor (dagitim sonrasinda uygulanacak).')


if __name__ == '__main__':
    patch_main('main.js')
