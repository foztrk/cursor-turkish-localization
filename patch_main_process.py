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
    (re.compile(r'label:`Open \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$.]+\))\}`'),
     r'label:`${\1} Uygulamasını Aç`'),
    ('label:"Settings",click:', 'label:"Ayarlar",click:'),
    ('label:"Quit",click:', 'label:"Çıkış",click:'),
    ('label:"No recent agents"', 'label:"Son Kullanılan Ajan Yok"'),
    ('label:"Log In",click:', 'label:"Giriş Yap",click:'),
    ('label:"Sign Up",click:', 'label:"Kaydol",click:'),
    ('label:"Unread",enabled:!1', 'label:"Okunmamış",enabled:!1'),
    (re.compile(r'return`\$\{([a-zA-Z0-9_$]+)\} more unread`'),
     r'return`${\1} okunmamış daha`'),
    ('newComposerActionLabel??"New Agent"', 'newComposerActionLabel??"Yeni Ajan"'),
    ('label:"New Chat",click:', 'label:"Yeni Sohbet",click:'),
    ('label:"Show Count",type:"checkbox"', 'label:"Sayıyı Göster",type:"checkbox"'),
    (re.compile(r'this\.createComposerMenuItem\(([a-zA-Z0-9_$]+),`Agent \$\{([a-zA-Z0-9_$]+)\+1\}`\)'),
     r'this.createComposerMenuItem(\1,`Ajan ${\2+1}`)'),
    (re.compile(r'([a-zA-Z0-9_$]+\.name)\|\|`Agent \$\{([a-zA-Z0-9_$]+)\+1\}`'),
     r'\1||`Ajan ${\2+1}`'),
    (re.compile(r'label:([a-zA-Z0-9_$]+\.label),enabled:!1([},)])'),
     r'label:\1==="No Repo"?"Depo Yok":\1==="Projects"?"Projeler":\1==="Cloud agents"?"Bulut ajanları":\1,enabled:!1\2'),
    ('label:"Cloud agents",items:', 'label:"Bulut ajanları",items:'),

    # Harici Baglanti Diyalogu
    ('buttons:["Cancel","Open"],defaultId:0,cancelId:0,title:"Open External Link",message:"Do you want to open this link?",detail:`${e}\n\nThis will open in an external application.`',
     'buttons:["İptal","Aç"],defaultId:0,cancelId:0,title:"Harici Bağlantıyı Aç",message:"Bu bağlantıyı açmak istiyor musunuz?",detail:`${e}\n\nBu bağlantı harici bir uygulamada açılacak.`'),
    (re.compile(r'buttons:\["Cancel","Open"\],defaultId:0,cancelId:0,title:"Open External Link",message:"Do you want to open this link\?",detail:`\$\{([a-zA-Z0-9_$]+)\}\n\nThis will open in the external application that handles \$\{([a-zA-Z0-9_$]+)\}: links\.`'),
     r'buttons:["İptal","Aç"],defaultId:0,cancelId:0,title:"Harici Bağlantıyı Aç",message:"Bu bağlantıyı açmak istiyor musunuz?",detail:`${\1}\n\nBu bağlantı, ${\2}: bağlantılarını işleyen harici uygulamada açılacak.`'),

    # Electron Fuses & Sistem Bildirimleri Izin Diyalogu
    (re.compile(r'title:`Can\'t Start \$\{([a-zA-Z0-9_$]+)\}`,detail:`\$\{\1\} can\'t start with \$\{([a-zA-Z0-9_$]+)\}\. Release builds don\'t allow debugger switches\. Remove \$\{\2\} from the shortcut, script, or command that starts \$\{\1\}\.`'),
     r'title:`${\1} Başlatılamıyor`,detail:`${\1}, ${\2} ile başlatılamaz. Yayın sürümleri hata ayıklayıcı anahtarlarına izin vermez. ${\1} uygulamasını başlatan kısayol, betik veya komuttan ${\2} anahtarını kaldırın.`'),
    (re.compile(r'title:`\$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} Notifications`,body:`\$\{\1\} would like to send you notifications\.`'),
     r'title:`${\1} Bildirimleri`,body:`${\1} size bildirim göndermek istiyor.`'),

    # OAuth / Proxy / Oturum Acma Bildirimleri
    ('"Sign-in on this device is restricted by your organization\'s device policy. Sign in with an allowed account to continue."',
     '"Bu cihazda oturum açma, kuruluşunuzun cihaz ilkesiyle kısıtlanmıştır. Devam etmek için izin verilen bir hesapla oturum açın."'),
    (re.compile(r'`\$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} - Sign in`'),
     r'`${\1} - Oturum Aç`'),
    (re.compile(r'\{message:`Return to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} to finish signing in\.`,hint:"You can close this tab\."\}'),
     r'{message:`Oturum açmayı tamamlamak için ${\1} uygulamasına dönün.`,hint:"Bu sekmeyi kapatabilirsiniz."}'),
    (re.compile(r'message:"This sign-in attempt has ended\.",hint:`Return to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} and sign in again\.`'),
     r'message:"Bu oturum açma girişimi sona erdi.",hint:`${\1} uygulamasına dönüp yeniden oturum açın.`'),
    (re.compile(r'message:`SpaceX\'s sign-on proxy blocked the request, so sign-in didn\'t finish\. Ask your IT team to let \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} reach the sign-in service, then try again\.`'),
     r'message:`SpaceX oturum açma proxy\'si isteği engellediği için oturum açma tamamlanamadı. BT ekibinizden ${\1} uygulamasının oturum açma hizmetine erişmesine izin vermesini isteyin ve tekrar deneyin.`'),
    (re.compile(r'message:`SpaceX\'s sign-on proxy blocked the request to renew your session\. \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} keeps retrying\. Ask your IT team to let \$\{\1\} reach the sign-in service\.`'),
     r'message:`SpaceX oturum açma proxy\'si oturumunuzu yenileme isteğini engelledi. ${\1} yeniden denemeye devam ediyor. BT ekibinizden ${\1} uygulamasının oturum açma hizmetine erişmesine izin vermesini isteyin.`'),
    (re.compile(r'message:"SpaceX\'s sign-on proxy blocked the request",hint:`Return to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} for details`'),
     r'message:"SpaceX oturum açma proxy\'si isteği engelledi",hint:`Ayrıntılar için ${\1} uygulamasına dönün`'),
    (re.compile(r'message:`\$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} could not open the browser to sign in\.`'),
     r'message:`${\1} oturum açmak için tarayıcıyı açamadı.`'),
    (re.compile(r'message:"This sign-in link is not for the current attempt\.",hint:`Return to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} and try again\.`'),
     r'message:"Bu oturum açma bağlantısı geçerli girişime ait değil.",hint:`${\1} uygulamasına dönüp tekrar deneyin.`'),
    (re.compile(r'message:"Sign-in did not complete\.",hint:`Return to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} and try again\.`'),
     r'message:"Oturum açma tamamlanamadı.",hint:`${\1} uygulamasına dönüp tekrar deneyin.`'),
    (re.compile(r'message:"Sign-in failed\.",hint:`Return to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} and try again\.`'),
     r'message:"Oturum açma başarısız oldu.",hint:`${\1} uygulamasına dönüp tekrar deneyin.`'),
    (re.compile(r'message:`The sign-in service did not return an ID token, so \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} cannot verify who signed in\.`'),
     r'message:`Oturum açma hizmeti bir kimlik belirteci döndürmediğinden ${\1} kimin oturum açtığını doğrulayamıyor.`'),
    (re.compile(r'message:`\$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} could not sign you in with this account\.`'),
     r'message:`${\1} bu hesapla oturumunuzu açamadı.`'),
    (re.compile(r'message:`Signed in to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} as \$\{([a-zA-Z0-9_$.]+)\}\.`,hint:`You can close this tab and return to \$\{\1\}\.`'),
     r'message:`${\2} olarak ${\1} içinde oturum açıldı.`,hint:`Bu sekmeyi kapatıp ${\1} uygulamasına dönebilirsiniz.`'),
    ('message:"Sign-in timed out. Try again."', 'message:"Oturum açma zaman aşımına uğradı. Tekrar deneyin."'),
    ('message:"Sign-in was cancelled."', 'message:"Oturum açma iptal edildi."'),
    ('message:"Sign-in failed unexpectedly. Try again."', 'message:"Oturum açma beklenmedik biçimde başarısız oldu. Tekrar deneyin."'),
    ('message:"Your session expired. Sign in again."', 'message:"Oturumunuzun süresi doldu. Yeniden oturum açın."'),
    ('message:"Your session ended. Sign in again."', 'message:"Oturumunuz sona erdi. Yeniden oturum açın."'),
    (re.compile(r'message:`This account has no verified email, so it can\'t sign in to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\}\. \(\$\{([a-zA-Z0-9_$.]+)\}\)`'),
     r'message:`Bu hesapta doğrulanmış bir e-posta olmadığından ${\1} içinde oturum açılamıyor. (${\2})`'),
    (re.compile(r'message:`\$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} could not verify the sign-in \(\$\{([a-zA-Z0-9_$.]+)\}\)\.`'),
     r'message:`${\1} oturum açmayı doğrulayamadı (${\2}).`'),
    (re.compile(r'`This account can\'t sign in to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} on this device\. Use an account with a verified email at: \$\{([a-zA-Z0-9_$]+)\}\.`'),
     r'`Bu hesap bu cihazda ${\1} içinde oturum açamaz. Şu etki alanında doğrulanmış e-postaya sahip bir hesap kullanın: ${\2}.`'),
    (re.compile(r'`Accounts at \$\{([a-zA-Z0-9_$.]+)\} can\'t sign in to \$\{([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\))\} on this device\. Use an account with a verified email at: \$\{([a-zA-Z0-9_$]+)\}\.`'),
     r'`${\1} hesapları bu cihazda ${\2} içinde oturum açamaz. Şu etki alanında doğrulanmış e-postaya sahip bir hesap kullanın: ${\3}.`'),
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


def patch_text(content, include_ipc=True):
    """Bellege alinan main.js icerigine MAIN_REPS ve MISSING_IPC_BLOCK uygular."""
    if MISSING_IPC_MARKER in content:
        content = content[:content.index(MISSING_IPC_MARKER)].rstrip()

    total_reps = 0
    for old_pat, new_s in MAIN_REPS:
        if isinstance(old_pat, re.Pattern):
            content, cnt = old_pat.subn(new_s, content)
            total_reps += cnt
        else:
            cnt = content.count(old_pat)
            if cnt > 0:
                content = content.replace(old_pat, new_s)
                total_reps += cnt

    if include_ipc:
        content = content.rstrip() + '\n\n' + MISSING_IPC_BLOCK
        total_reps += 1

    return content, total_reps


def patch_main(fname='main.js'):
    if not os.path.exists(fname):
        print(f'{fname} bulunamadi, atlaniyor.')
        return

    with io.open(fname, 'r', encoding='utf-8') as f:
        content = f.read()

    orig_len = len(content)
    content, total_reps = patch_text(content, include_ipc=True)

    with io.open(fname, 'w', encoding='utf-8', newline='') as f:
        f.write(content)

    print(f'[{fname}] Toplam {total_reps} degisim uygulandi (eksik-ekran IPC dahil). (Boyut farki: {len(content) - orig_len} bayt)')

    app_dir = os.path.dirname(os.path.dirname(os.path.abspath(fname)))
    if not os.path.isdir(os.path.join(app_dir, 'extensions')):
        app_dir = r'C:\Program Files\cursor\resources\app'
    if os.path.isdir(os.path.join(app_dir, 'extensions')):
        patch_mcp_windows_hide(app_dir, ignore_perm=True)


def patch_windows_hide_text(content, rules):
    """Verilen metne (pat, rep) kurallarini idempotent bicimde uygular."""
    total_cnt = 0
    for pat, rep in rules:
        content, cnt = pat.subn(rep, content)
        total_cnt += cnt
    return content, total_cnt


WINDOWS_HIDE_TARGETS = [
    (os.path.join('extensions', 'cursor-mcp', 'dist', 'main.js'), [
        (re.compile(r'windowsHide:"win32"===([a-zA-Z0-9_$]+)\.platform&&""in \1'),
         r'windowsHide:"win32"===\1.platform'),
    ]),
    (os.path.join('extensions', 'cursor-agent-host', 'dist', 'main.js'), [
        (re.compile(r'windowsHide:"win32"===([a-zA-Z0-9_$]+)\.platform&&""in \1'),
         r'windowsHide:"win32"===\1.platform'),
        (re.compile(r'([a-zA-Z0-9_$]+\.spawn)\(([a-zA-Z0-9_$]+),\["--version"\]\)'),
         r'\1(\2,["--version"],{windowsHide:!0})'),
        (re.compile(r'(if\(!this\.path\)throw new Error\("git could not be found in the system\."\);const [a-zA-Z0-9_$]+=(?:\(0,[a-zA-Z0-9_$]+\.[a-zA-Z0-9_$]+\)\()+[a-zA-Z0-9_$]+\)+,[a-zA-Z0-9_$]+=\{)(\.\.\.[a-zA-Z0-9_$]+\};)'),
         r'\1windowsHide:!0,\2'),
    ]),
    (os.path.join('extensions', 'cursor-agent-host', 'dist', 'agent-host-daemon', 'dist', 'bin', 'daemon.cjs'), [
        (re.compile(r'windowsHide:([a-zA-Z0-9_$.]+)\.platform==="win32"&&isElectron\(\)'),
         r'windowsHide:\1.platform==="win32"'),
        (re.compile(r'(spawnOptions=\{cwd:workingDirectory,env:[a-zA-Z0-9_$]+,stdio:\["pipe","pipe","pipe"\],detached:process\.platform!=="win32",windowsVerbatimArguments:process\.platform==="win32")(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(execFileOutput=async\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)=>\(await execFileAsync\(\2,\[\.\.\.\3\])(\)\)\.stdout)'),
         r'\1,{windowsHide:true}\4'),
        (re.compile(r'(\(0,import_node_child_process\d+\.spawn\)\(spawnArgs\.file,spawnArgs\.args,\{stdio:\["ignore","pipe","pipe"\],env:[a-zA-Z0-9_$]+)(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(\(0,import_node_child_process\d+\.spawn\)\(executable2,args,\{cwd:cwd2,env:mercurialEnv\(\),shell:false)(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(spawnWorkload\(import_node_child_process\d+\.spawn,"ffmpeg",args,\{stdio:\["ignore","ignore","pipe"\])(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(spawnWorkload\(spawnWithPipedOutput,request4\.command,request4\.args,\{stdio:\["ignore","pipe","pipe"\],env:disableNodeCompileCache\(\s*request4\.env\))(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(\(0,import_node_child_process\d+\.spawn\)\((?:resolveGitProgram\(\s*)?file2(?:,gitEnv\))?,hardenedArgs,\{\.\.\.rest,env:(?:withGitEnv\(hardenedArgs,env2\)|gitEnv))(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(execFileAsync\d+\((?:resolveGitProgram\(\s*)?file2(?:,gitEnv\))?,hardenedArgs,\{\.\.\.rest,(?:encoding,)?env:(?:withGitEnv\(hardenedArgs,env2\)|gitEnv))(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(spawnWorkload\(gitExecFile,"git",args,\{cwd:cwd2,timeout:timeout2,\s*killSignal:"SIGKILL",maxBuffer:8388608,env:\{GIT_OPTIONAL_LOCKS:"0"\})(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(spawnWorkload\(import_node_child_process\d+\.execFileSync,binaryPath,args,\{stdio:\["ignore","ignore","pipe"\],timeout:PREFLIGHT_PROBE_TIMEOUT_MS,env:env2,shell:false)(\})'),
         r'\1,windowsHide:true\2'),
        (re.compile(r'(spawnWorkload\(execFileUtf8Async\d+,"ffprobe",\[[^\]]+\],\{encoding:"utf8")(\})'),
         r'\1,windowsHide:true\2'),
    ]),
    (os.path.join('out', 'vs', 'code', 'electron-utility', 'mcpProcess', 'mcpProcessMain.js'), [
        (re.compile(r'(\{stdio:\["ignore","ignore","pipe"\],timeout:[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+,shell:!1)(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('molten', 'dist', 'electron-main', 'host.cjs'), [
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+,\{detached:!0,stdio:"ignore",env:[a-zA-Z0-9_$]+\(process\.env\))(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('molten', 'dist', 'pty-host', 'pty-host.cjs'), [
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.fork\)\([a-zA-Z0-9_$]+\.resolve\("\./conpty_console_list_agent"\),\[String\([a-zA-Z0-9_$]+\)\])(\))'),
         r'\1,{silent:!0,windowsHide:!0}\2'),
    ]),
    (os.path.join('molten', 'node_modules', '@lydell', 'node-pty', 'windowsPtyAgent.js'), [
        (re.compile(r"(child_process_1\.fork\(path\.join\(__dirname, 'conpty_console_list_agent'\), \[_this\._innerPid\.toString\(\)\])(\))"),
         r'\1, { silent: true, windowsHide: true }\2'),
    ]),
    (os.path.join('node_modules', 'node-pty', 'lib', 'windowsPtyAgent.js'), [
        (re.compile(r"((?:\(0,\s*)?child_process_1\.fork\)?\(path\.join\(__dirname, 'conpty_console_list_agent'\), \[_this\._innerPid\.toString\(\)\])(\))"),
         r'\1, { silent: true, windowsHide: true }\2'),
    ]),
    (os.path.join('molten', 'dist', 'cursor-files', 'cursor-files.js'), [
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.execFile\)\("git",[a-zA-Z0-9_$]+,\{cwd:[a-zA-Z0-9_$]+,maxBuffer:[a-zA-Z0-9_$]+,env:\{\.\.\.process\.env,GIT_OPTIONAL_LOCKS:"0",LC_ALL:"C"\})(\})'),
         r'\1,windowsHide:!0\2'),
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+,\{detached:!0,stdio:\["ignore",[a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\])(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('molten', 'dist', 'engine', 'engine.cjs'), [
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.promisify\)\([a-zA-Z0-9_$]+\.execFile\),[a-zA-Z0-9_$]+=async\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)=>\(await [a-zA-Z0-9_$]+\(\2,\[\.\.\.\3\])(\)\)\.stdout)'),
         r'\1,{windowsHide:!0}\4'),
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\([a-zA-Z0-9_$]+,\["--mcp-stdio","--conversation-id",[a-zA-Z0-9_$]+\],\{stdio:\["pipe","pipe","ignore"\])(\})'),
         r'\1,windowsHide:!0\2'),
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\([a-zA-Z0-9_$]+,\[[a-zA-Z0-9_$]+\],\{detached:!0,stdio:"ignore")(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('molten', 'dist', 'engine', 'grove-client.cjs'), [
        (re.compile(r'([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+,e\.command,e\.args,\{stdio:\["ignore","pipe","pipe"\],env:[a-zA-Z0-9_$]+\(e\.env\))(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('molten', 'dist', 'engine', 'local-marketplace.cjs'), [
        (re.compile(r'([a-zA-Z0-9_$]+\.spawn)\(([a-zA-Z0-9_$]+),\["--version"\]\)'),
         r'\1(\2,["--version"],{windowsHide:!0})'),
        (re.compile(r'(=[a-zA-Z0-9_$]+\((?:[a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\)|[a-zA-Z0-9_$]+),[a-zA-Z0-9_$]+,\{\.\.\.[a-zA-Z0-9_$]+,encoding:[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+(?:\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\))?)(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('molten', 'dist', 'engine', 'plugins-loader.cjs'), [
        (re.compile(r'([a-zA-Z0-9_$]+\.spawn)\(([a-zA-Z0-9_$]+),\["--version"\]\)'),
         r'\1(\2,["--version"],{windowsHide:!0})'),
        (re.compile(r'(=[a-zA-Z0-9_$]+\((?:[a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\)|[a-zA-Z0-9_$]+),[a-zA-Z0-9_$]+,\{\.\.\.[a-zA-Z0-9_$]+,encoding:[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+(?:\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\))?)(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('molten', 'dist', 'engine', 'plugins-worker.cjs'), [
        (re.compile(r'([a-zA-Z0-9_$]+\.spawn)\(([a-zA-Z0-9_$]+),\["--version"\]\)'),
         r'\1(\2,["--version"],{windowsHide:!0})'),
        (re.compile(r'(=[a-zA-Z0-9_$]+\((?:[a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\)|[a-zA-Z0-9_$]+),[a-zA-Z0-9_$]+,\{\.\.\.[a-zA-Z0-9_$]+,encoding:[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+(?:\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\))?)(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('extensions', 'cursor-checkout', 'dist', 'main.js'), [
        (re.compile(r'(=[a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\),[a-zA-Z0-9_$]+,\{\.\.\.[a-zA-Z0-9_$]+,encoding:[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+)(\})'),
         r'\1,windowsHide:!0\2'),
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+\),[a-zA-Z0-9_$]+,\{\.\.\.[a-zA-Z0-9_$]+,env:[a-zA-Z0-9_$]+)(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('extensions', 'cursor-agent-exec', 'dist', 'main.js'), [
        (re.compile(r'([a-zA-Z0-9_$]+\.spawn)\(([a-zA-Z0-9_$]+),\["--version"\]\)'),
         r'\1(\2,["--version"],{windowsHide:!0})'),
        (re.compile(r'(if\(!this\.path\)throw new Error\("git could not be found in the system\."\);const [a-zA-Z0-9_$]+=[a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\)\),[a-zA-Z0-9_$]+=\{)(\.\.\.[a-zA-Z0-9_$]+\};)'),
         r'\1windowsHide:!0,\2'),
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+,\{cwd:[a-zA-Z0-9_$]+,env:\{\.\.\.process\.env,HGPLAIN:"\+strictflags",HGRCPATH:"",HGRCSKIPREPO:"1"\},shell:!1)(\})'),
         r'\1,windowsHide:!0\2'),
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\("npx",[a-zA-Z0-9_$]+,\{cwd:\(0,[a-zA-Z0-9_$]+\.homedir\)\(\),env:[a-zA-Z0-9_$]+\(process\.env\),stdio:\["ignore","pipe","pipe"\],detached:!0)(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('extensions', 'cursor-retrieval', 'dist', 'main.js'), [
        (re.compile(r'([a-zA-Z0-9_$]+\.spawn)\(([a-zA-Z0-9_$]+),\["--version"\]\)'),
         r'\1(\2,["--version"],{windowsHide:!0})'),
        (re.compile(r'(if\(!this\.path\)throw new Error\("git could not be found in the system\."\);const [a-zA-Z0-9_$]+=[a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\)\),[a-zA-Z0-9_$]+=\{)(\.\.\.[a-zA-Z0-9_$]+\};)'),
         r'\1windowsHide:!0,\2'),
        (re.compile(r'([a-zA-Z0-9_$]+\.execFile\("git",[a-zA-Z0-9_$]+,\{cwd:[a-zA-Z0-9_$]+,maxBuffer:[a-zA-Z0-9_$.]+\?\?31457280,env:[a-zA-Z0-9_$]+\(\{command:[a-zA-Z0-9_$]+\([a-zA-Z0-9_$]+\)\}\))(\})'),
         r'\1,windowsHide:!0\2'),
        (re.compile(r'([a-zA-Z0-9_$]+\.execFile\("git",[a-zA-Z0-9_$]+,\{maxBuffer:10485760,env:[a-zA-Z0-9_$]+\(\{command:[a-zA-Z0-9_$]+\[0\]\}\))(\})'),
         r'\1,windowsHide:!0\2'),
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.spawn\)\([a-zA-Z0-9_$]+,[a-zA-Z0-9_$]+,\{cwd:[a-zA-Z0-9_$]+,env:\{\.\.\.process\.env,HGPLAIN:"\+strictflags",HGRCPATH:"",HGRCSKIPREPO:"1"\},shell:!1)(\})'),
         r'\1,windowsHide:!0\2'),
    ]),
    (os.path.join('extensions', 'cursor-agent-worker', 'dist', 'main.js'), [
        (re.compile(r'(\(0,[a-zA-Z0-9_$]+\.execSync\)\([a-zA-Z0-9_$]+,\{timeout:5e3)(\}\))'),
         r'\1,windowsHide:!0\2'),
    ]),
]


def patch_mcp_windows_hide(app_dir=r'C:\Program Files\cursor\resources\app', ignore_perm=False):
    """Cursor MCP eklentilerindeki `"" in process` / `isElectron()` windowsHide bugini ve eksik bayraklari duzeltir."""
    for rel_path, rules in WINDOWS_HIDE_TARGETS:
        p = os.path.join(app_dir, rel_path)
        if not os.path.exists(p):
            continue
        with io.open(p, 'r', encoding='utf-8') as f:
            s = f.read()
        s2, cnt = patch_windows_hide_text(s, rules)
        if cnt > 0:
            try:
                with io.open(p, 'w', encoding='utf-8', newline='') as f:
                    f.write(s2)
                print(f'[{rel_path}] {cnt} windowsHide duzeltmesi uygulandi.')
            except PermissionError:
                if not ignore_perm:
                    raise
                print(f'[{rel_path}] Yazma izni bekleniyor (dagitim sonrasinda uygulanacak).')


if __name__ == '__main__':
    patch_main('main.js')
