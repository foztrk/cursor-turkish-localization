# -*- coding: utf-8 -*-
# Uzanti dosyalari: Baglam Kullanimi (Context Usage) paneli satir etiketleri ve
# ajan yurutme/oturum hata mesajlari (cursor-agent-exec, cursor-agent-host, daemon.cjs).
import glob
import io
import os
import re

REPS = [
    # Context Window etiketleri
    ('{id:"system_prompt",label:"System prompt"}', '{id:"system_prompt",label:"Sistem istemi"}'),
    ('{id:"tools",label:"Tool definitions"}', '{id:"tools",label:"Araç tanımları"}'),
    ('{id:"rules",label:"Rules"}', '{id:"rules",label:"Kurallar"}'),
    ('{id:"skills",label:"Skills"}', '{id:"skills",label:"Beceriler"}'),
    ('{id:"mcp",label:"MCP & dynamic tools"}', '{id:"mcp",label:"MCP ve dinamik araçlar"}'),
    ('{id:"subagents",label:"Subagent definitions"}', '{id:"subagents",label:"Alt ajan tanımları"}'),
    ('{id:"summarized_conversation",label:"Summarized conversation"}', '{id:"summarized_conversation",label:"Özetlenmiş konuşma"}'),
    ('{id:"conversation",label:"Conversation"}', '{id:"conversation",label:"Konuşma"}'),
    ('{id:"user_rules",label:"User rules"}', '{id:"user_rules",label:"Kullanıcı kuralları"}'),
    ('{id:"memories",label:"Memories"}', '{id:"memories",label:"Anılar"}'),

    # Ajan Hata / Uyari Basliklari ve Ayrintilari
    ('displayInfo:{title:"Conversation data missing"', 'displayInfo:{title:"Konuşma verileri eksik"'),
    ('displayInfo:{title:"Context summarization failed"', 'displayInfo:{title:"Bağlam özetleme başarısız oldu"'),
    ('displayInfo:{title:"Model called an unavailable tool"', 'displayInfo:{title:"Model kullanılamayan bir aracı çağırdı"'),
    ('displayInfo:{title:"Session advanced elsewhere"', 'displayInfo:{title:"Oturum başka bir yerde ilerledi"'),
    ('displayInfo:{title:"Out of disk space"', 'displayInfo:{title:"Disk alanı yetersiz"'),
    ('="Out of disk space. Free some space and try again."', '="Disk alanı yetersiz. Biraz yer açıp tekrar deneyin."'),
    (re.compile(r'displayInfo:\{title:"Agent stopped retrying",detail:"The connection was interrupted repeatedly without saving progress, so the agent stopped to avoid repeating the same(?:\\\n)? work\. Retry to continue from the last saved state\."'),
     'displayInfo:{title:"Ajan yeniden denemeyi durdurdu",detail:"Bağlantı ilerleme kaydedilmeden art arda kesildiğinden ajan aynı işi tekrarlamamak için durduruldu. Son kaydedilen durumdan devam etmek için yeniden deneyin."'),
    ('details:{title:"Run limit reached"', 'details:{title:"Çalıştırma sınırına ulaşıldı"'),
    ('="Workspace Disconnected"', '="Çalışma Alanı Bağlantısı Kesildi"'),
    ('"Grok Build lost connection to the workspace while starting tool execution. Reload the window and try again."',
     '"Grok Build araç yürütmesini başlatırken çalışma alanıyla bağlantısını kaybetti. Pencereyi yeniden yükleyip tekrar deneyin."'),
    ('="Request rejected"', '="İstek reddedildi"'),
    ('="Local Provider Error"', '="Yerel Sağlayıcı Hatası"'),
    ('="Local agent request failed"', '="Yerel ajan isteği başarısız oldu"'),
    ('="Your apiKeyHelper script could not produce an API key — re-run its sign-in step (for example your SSO login) and try again."',
     '="apiKeyHelper betiğiniz bir API anahtarı üretemedi — oturum açma adımını (örneğin SSO girişinizi) yeniden çalıştırıp tekrar deneyin."'),
    (re.compile(r'`Run stopped at its step limit \(maxSteps: \$\{([a-zA-Z0-9_$.]+)\}\) after \$\{([a-zA-Z0-9_$.]+)\} model calls\.`'),
     r'`Çalıştırma, ${\2} model çağrısından sonra adım sınırında (maxSteps: ${\1}) durduruldu.`'),
    (re.compile(r'`Run stopped after \$\{([a-zA-Z0-9_$.]+)\} output tokens, at its limit \(maxOutputTokens: \$\{([a-zA-Z0-9_$.]+)\}\)\.`'),
     r'`Çalıştırma, ${\1} çıkış belirtecinden sonra sınırda (maxOutputTokens: ${\2}) durduruldu.`'),

    # Daemon ek hata basliklari
    (re.compile(r'displayInfo:\{\s*title:"(?:Connection stalled|Bağlantı takıldı)",\s*detail:`The connection stalled \$\{([^}]+)\} times\. Please check your network connection and try again\.`'),
     r'displayInfo:{title:"Bağlantı takıldı",detail:`Bağlantı ${\1} kez takıldı. Lütfen ağ bağlantınızı kontrol edip tekrar deneyin.`'),
    (re.compile(r'displayInfo:\{\s*title:"(?:Connection stalled|Bağlantı takıldı)",\s*detail:"The connection stalled\. Please try again\."'),
     'displayInfo:{title:"Bağlantı takıldı",detail:"Bağlantı takıldı. Lütfen tekrar deneyin."'),
    ('displayInfo:{title:"Connection stalled"', 'displayInfo:{title:"Bağlantı takıldı"'),
    ('displayInfo:{title:"Connection failed"', 'displayInfo:{title:"Bağlantı başarısız oldu"'),
    ('displayInfo:{title:"Step limit not supported"', 'displayInfo:{title:"Adım sınırı desteklenmiyor"'),
    ('displayInfo:{title:"Checkpoint persistence failed"', 'displayInfo:{title:"Kontrol noktası kalıcılığı başarısız oldu"'),
    ('details:{title:"Network Error"', 'details:{title:"Ağ Hatası"'),
    ('displayInfo:{title:"Local agent loop turned off",detail:"The local agent loop was turned off for your account while this turn was running. Resume to continue on the backend loop."',
     'displayInfo:{title:"Yerel ajan döngüsü kapatıldı",detail:"Bu tur çalışırken hesabınız için yerel ajan döngüsü kapatıldı. Arka uç döngüsünde devam etmek için sürdürün."'),
    ('displayInfo:{title:"Response cut off at the output limit"', 'displayInfo:{title:"Yanıt çıkış sınırında kesildi"'),
    ('displayInfo:{title:"Proxy unreachable"', 'displayInfo:{title:"Proxy erişilemiyor"'),
    ('displayInfo:{title:"Proxy requires authentication"', 'displayInfo:{title:"Proxy kimlik doğrulaması gerektiriyor"'),
    ('displayInfo:{title:"Proxy blocked the connection"', 'displayInfo:{title:"Proxy bağlantıyı engelledi"'),
    ('"Agent requests can\'t get through your proxy. Reload the window to fix this."',
     '"Ajan istekleri proxy sunucunuzdan geçemiyor. Düzeltmek için pencereyi yeniden yükleyin."'),
    ('"Please check your proxy settings and try again."',
     '"Lütfen proxy ayarlarınızı kontrol edip tekrar deneyin."'),
    ('"The web search was not sent: this model\'s web search takes no domain filter."',
     '"Web araması gönderilemedi: bu modelin web araması alan adı filtresi kabul etmez."'),
    ('"Too many redirects while fetching URL."',
     '"URL getirilirken çok fazla yönlendirme oluştu."'),

    # Agent Store dizin dogrulama mesajlari (cursor-agent-exec)
    ('message:"A configured Agent Store directory is not supported on Windows."',
     'message:"Yapılandırılmış bir Ajan Deposu dizini Windows\'ta desteklenmiyor."'),
    ('"malformed_variable","A ${ has no closing }."',
     '"malformed_variable","Bir ${ ifadesinde kapatma } karakteri eksik."'),
    (re.compile(r'`Unknown variable \\\$\{\$\{([a-zA-Z0-9_$]+)\}\}\. Use \\\$\{uid\}, \\\$\{user\}, \\\$\{hostname\} or \\\$\{home\}\.`'),
     r'`Bilinmeyen değişken \${${\1}}. \${uid}, \${user}, \${hostname} veya \${home} kullanın.`'),
    ('message:"A managed directory must contain ${uid}, ${user}, ${home} or ~/."',
     'message:"Yönetilen bir dizin ${uid}, ${user}, ${home} veya ~/ içermelidir."'),
    ('message:"The directory must be absolute: start it with /, ~/ or ${home}."',
     'message:"Dizin mutlak olmalıdır: /, ~/ veya ${home} ile başlatın."'),
    (re.compile(r'`\\\$\{\$\{([a-zA-Z0-9_$.]+)\}\} has no usable value on this machine\.`'),
     r'`\${${\1}} bu makinede kullanılabilir bir değere sahip değil.`'),
    ('message:"The directory contains a NUL byte."',
     'message:"Dizin bir NUL baytı içeriyor."'),
    ('message:"The directory must be absolute."',
     'message:"Dizin mutlak olmalıdır."'),
    ('message:"The directory cannot be the filesystem root."',
     'message:"Dizin dosya sistemi kökü olamaz."'),
    ('message:"The directory must be normalized: no .., no ., no doubled or trailing slash."',
     'message:"Dizin normalleştirilmiş olmalıdır: .., ., çift eğik çizgi veya sondaki eğik çizgi bulunmamalıdır."'),
    ('message:"The directory cannot be the home directory."',
     'message:"Dizin ev dizini olamaz."'),
    (re.compile(r'`\$\{([a-zA-Z0-9_$]+)\} is marked as a directory that is purged by age\. Agent Store cannot use such a directory yet\.`'),
     r'`${\1} zamana bağlı olarak temizlenen bir dizin olarak işaretlenmiş. Ajan Deposu henüz böyle bir dizini kullanamaz.`'),
    (re.compile(r'`\$\{([a-zA-Z0-9_$]+)\} is in a temporary directory, where the system may clean up files\. Agent Store cannot use such a directory yet\.`'),
     r'`${\1} sistemin dosyaları temizleyebileceği geçici bir dizin içinde. Ajan Deposu henüz böyle bir dizini kullanamaz.`'),
    (re.compile(r'`\$\{([a-zA-Z0-9_$]+)\} is on a filesystem that is kept in memory and cleared at reboot or logout\. Agent Store cannot use such a directory yet\.`'),
     r'`${\1} bellekte tutulan ve yeniden başlatma veya oturum kapatmada temizlenen bir dosya sisteminde. Ajan Deposu henüz böyle bir dizini kullanamaz.`'),
    (re.compile(r'`The filesystem under \$\{([a-zA-Z0-9_$]+)\} did not answer within \$\{([^}]+)\}ms\.`'),
     r'`${\1} altındaki dosya sistemi ${\2} ms içinde yanıt vermedi.`'),
    (re.compile(r'`The filesystem under \$\{([a-zA-Z0-9_$]+)\} did not say what it is within \$\{([^}]+)\}ms\.`'),
     r'`${\1} altındaki dosya sistemi ${\2} ms içinde türünü bildirmedi.`'),

    # 3.34.23 cursor-agent-host-main.js uyari ve buton etiketleri
    ('"Agent requests can\'t get through from this remote host, and this window couldn\'t send them through this computer."',
     '"Ajan istekleri bu uzak ana makineden geçemiyor ve bu pencere bunları bu bilgisayar üzerinden gönderemedi."'),
    ('"Agent requests can\'t get through from this remote host. The Remote Inference Route setting is never, so they aren\'t sent through this computer."',
     '"Ajan istekleri bu uzak ana makineden geçemiyor. Uzak Çıkarım Yolu (Remote Inference Route) ayarı never olduğundan bu bilgisayar üzerinden gönderilmiyor."'),
    ('"Agent requests can\'t get through your network or proxy, and this window couldn\'t send them itself."',
     '"Ajan istekleri ağınızdan veya proxy sunucunuzdan geçemiyor ve bu pencere bunları kendi başına gönderemedi."'),
    (re.compile(r'(?<![a-zA-Z0-9_$.])([a-zA-Z0-9_$]+)="Open Settings"'),
     r'\1="Ayarları Aç"'),
    (re.compile(r'(?<![a-zA-Z0-9_$.])([a-zA-Z0-9_$]+)="Reload Window"'),
     r'\1="Pencereyi Yeniden Yükle"'),
    ('"Agent host unavailable. Local agents can\'t run right now."',
     '"Ajan ana makinesi kullanılamıyor. Yerel ajanlar şu anda çalışamıyor."'),
    (re.compile(r'const ([a-zA-Z0-9_$]+)=void 0===([a-zA-Z0-9_$]+)\?"this computer":\2,([a-zA-Z0-9_$]+)=void 0===\2\?"":` on \$\{\2\}`;'),
     r'const \1=void 0===\2?"bu bilgisayar":\2,\3=void 0===\2?"":` ${\2} üzerinde`;'),
    ('"The agent host didn\'t start because the disk or quota is full. Free disk space or quota on this computer, then try again."',
     '"Ajan ana makinesi disk veya kota dolu olduğu için başlatılamadı. Bu bilgisayarda disk alanı veya kota boşaltıp tekrar deneyin."'),
    (re.compile(r'`The agent host didn\'t start on \$\{([a-zA-Z0-9_$]+)\} because the disk or quota is full\. Free disk space or quota on \$\{\1\}, then try again\.`'),
     r'`Ajan ana makinesi ${\1} üzerinde disk veya kota dolu olduğu için başlatılamadı. ${\1} üzerinde disk alanı veya kota boşaltıp tekrar deneyin.`'),
    (re.compile(r'`The agent host didn\'t start\$\{([a-zA-Z0-9_$]+)\} because permission was denied\. Check write permissions on %USERPROFILE%\\\\\.grok and security software settings on \$\{([a-zA-Z0-9_$]+)\}, then try again\.`'),
     r'`Ajan ana makinesi${\1} izin reddedildiği için başlatılamadı. ${\2} üzerindeki %USERPROFILE%\\\\.grok yazma izinlerini ve güvenlik yazılımı ayarlarını kontrol edip tekrar deneyin.`'),
    (re.compile(r'`The agent host didn\'t start\$\{([a-zA-Z0-9_$]+)\} because permission was denied\. Check ownership and write permissions on ~/\.grok on \$\{([a-zA-Z0-9_$]+)\}, then try again\.`'),
     r'`Ajan ana makinesi${\1} izin reddedildiği için başlatılamadı. ${\2} üzerindeki ~/.grok sahiplik ve yazma izinlerini kontrol edip tekrar deneyin.`'),
    (re.compile(r'`The agent host didn\'t start\$\{([a-zA-Z0-9_$]+)\} because the system or security software denied permission to start it\.\$\{void 0===([a-zA-Z0-9_$]+)\.logLine\?"":` Its log ends with "\$\{\2\.logLine\}"\.`\} Check file permissions and security software settings on \$\{([a-zA-Z0-9_$]+)\}, then try again\.`'),
     r'`Ajan ana makinesi${\1} sistem veya güvenlik yazılımı başlatma iznini reddettiği için başlatılamadı.${void 0===\2.logLine?"":` Günlüğün son satırı: "${\2.logLine}".`} ${\3} üzerindeki dosya izinlerini ve güvenlik yazılımı ayarlarını kontrol edip tekrar deneyin.`'),
    (re.compile(r'`The agent host didn\'t start on \$\{([a-zA-Z0-9_$]+)\}\.`'),
     r'`Ajan ana makinesi ${\1} üzerinde başlatılamadı.`'),
    (re.compile(r'` Its log ends with "\$\{([a-zA-Z0-9_$]+)\.logLine\}"\.`'),
     r'` Günlüğün son satırı: "${\1.logLine}".`'),
    ('} If this keeps happening, report the issue.`}',
     '} Bu sorun devam ederse lütfen bildirin.`}') ,

    # 3.34.23 / 3.35.4 cursor-agent-host-daemon.cjs ve uzanti hata/uyari mesajlari
    (re.compile(r"`This turn's step limit \(\$\{([a-zA-Z0-9_$]+)\}\) needs an in-process agent loop; the network client cannot sen(?:\\\n)?d it\.`"),
     r'`Bu turun adım sınırı (${\1}) işlem içi bir ajan döngüsü gerektiriyor; ağ istemcisi bunu gönderemez.`'),
    (re.compile(r'UNUSABLE_CLIENT_PROXY="The proxy this app uses is not an http://, https:// or SOCKS proxy with valid credentials, so(?:\\\n)? local agents cannot connect through it"'),
     'UNUSABLE_CLIENT_PROXY="Bu uygulamanın kullandığı proxy, geçerli kimlik bilgilerine sahip bir http://, https:// veya SOCKS proxy değil; bu nedenle yerel ajanlar bunun üzerinden bağlanamıyor"'),
    ('"Web fetch is off: the private inference network lockdown is not active in this process"',
     '"Web getirme kapalı: özel çıkarım ağ kilitlemesi bu işlemde etkin değil"'),
    (re.compile(r'`Cannot fetch from localhost \(\$\{([^}]+)\}\) in local agent mode\.`'),
     r'`Yerel ajan modunda localhost (${\1}) adresinden veri getirilemez.`'),
    (re.compile(r'`Cannot fetch from private or loopback IP \(\$\{([^}]+)\}\) in local agent mode\.`'),
     r'`Yerel ajan modunda özel veya geri döngü IP (${\1}) adresinden veri getirilemez.`'),
    (re.compile(r'`Could not resolve host \(\$\{([^}]+)\}\)\.`'),
     r'`Ana makine çözümlenemedi (${\1}).`'),

    # 3.35.4 yeni hata ve uyari metinleri (cursor-agent-exec, cursor-agent-host, daemon.cjs)
    ('TLS13_REQUIRED_TITLE="Connection requires TLS 1.3"',
     'TLS13_REQUIRED_TITLE="Bağlantı TLS 1.3 gerektiriyor"'),
    ('displayInfo:{title:"Connection requires TLS 1.3"',
     'displayInfo:{title:"Bağlantı TLS 1.3 gerektiriyor"'),
    ('"A proxy or server on your network only offered TLS 1.2, and this connection requires TLS 1.3. Ask your network administrator to turn on TLS 1.3 inspection, or to exempt *.cursor.sh and api.origin.cursor.com from inspection, then try again."',
     '"Ağınızdaki bir proxy veya sunucu yalnızca TLS 1.2 sundu ve bu bağlantı TLS 1.3 gerektiriyor. Ağ yöneticinizden TLS 1.3 denetimini açmasını veya *.cursor.sh ile api.origin.cursor.com adreslerini denetimden muaf tutmasını isteyip tekrar deneyin."'),
    (re.compile(r"`Agent store sync couldn't reset the local folder under \$\{([^}]+)\}\. Check folder permissions or locks; sync is paused until it can be cleared\.`"),
     r'`Ajan deposu eşitlemesi ${\1} altındaki yerel klasörü sıfırlayamadı. Klasör izinlerini veya kilitlerini kontrol edin; temizlenene kadar eşitleme duraklatıldı.`'),
    (re.compile(r'`Agent store sync reset this agent\'s local folder and moved its previous files to \$\{([^}]+)\} for recovery \(kept up to \$\{([a-zA-Z0-9_$]+)\} \$\{(?:1===\2|\2===1)\?"day":"days"\}\)\.`'),
     r'`Ajan deposu eşitlemesi bu ajanın yerel klasörünü sıfırladı ve önceki dosyalarını kurtarma için ${\1} konumuna taşıdı (${\2} güne kadar saklanır).`'),
    ('displayInfo:{title:"Request Failed"',
     'displayInfo:{title:"İstek Başarısız Oldu"'),
    ('MODULE_FAULT_TITLE="Request Failed",MODULE_FAULT_DETAIL="The agent stopped because of an internal error. Try again."',
     'MODULE_FAULT_TITLE="İstek Başarısız Oldu",MODULE_FAULT_DETAIL="Ajan bir dahili hata nedeniyle durduruldu. Tekrar deneyin."'),
    ('title:"Maximum steps reached"',
     'title:"Maksimum adıma ulaşıldı"'),
    (re.compile(r"`Stopped at this turn's step limit \(\$\{([a-zA-Z0-9_$]+)\}\)\.`"),
     r'`Bu turun adım sınırında (${\1}) durduruldu.`'),
    ('displayInfo:{title:"Inference gateway error"',
     'displayInfo:{title:"Çıkarım ağ geçidi hatası"'),
    (re.compile(r'"Try again, or ask your ad(?:\\\n)?m(?:\\\n)?in to check the gateway"'),
     '"Tekrar deneyin veya yöneticinizden ağ geçidini kontrol etmesini isteyin"'),
    ('displayInfo:{title:"Local loop can\'t run this model"',
     'displayInfo:{title:"Yerel döngü bu modeli çalıştıramıyor"'),
    (re.compile(r'`The server sent no prompt metadata for \$\{([a-zA-Z0-9_$]+)\}\. The backend may predate prompt-metadata delivery; retry later or disable ag(?:\\\n)?ent_host_local_loop\.`'),
     r'`Sunucu ${\1} için istem meta verisi göndermedi. Arka uç istem meta verisi dağıtımından eski olabilir; daha sonra tekrar deneyin veya agent_host_local_loop seçeneğini devre dışı bırakın.`'),
    (re.compile(r'`This build does not recognize the model family of \$\{([a-zA-Z0-9_$]+)\}\. Update Cursor or disable ag(?:\\\n)?ent_host_local_loop\.`'),
     r'`Bu derleme ${\1} model ailesini tanımıyor. Cursor\'ı güncelleyin veya agent_host_local_loop seçeneğini devre dışı bırakın.`'),
    (re.compile(r'`\$\{([a-zA-Z0-9_$]+)\} uses the Composer \(DSV3\) prompt path, which the local loop does not construct yet\. Pick a non-Composer model or disable ag(?:\\\n)?ent_host_local_loop\.`'),
     r'`${\1}, yerel döngünün henüz oluşturamadığı Composer (DSV3) istem yolunu kullanıyor. Composer olmayan bir model seçin veya agent_host_local_loop seçeneğini devre dışı bırakın.`'),
    (re.compile(r'`The server sent no self-identification persona for \$\{([a-zA-Z0-9_$]+)\}\. The backend may predate persona delivery, or this build does not recognize the persona; update Cursor, retry later, or disable ag(?:\\\n)?ent_host_local_loop\.`'),
     r'`Sunucu ${\1} için öz tanımlama kişiliği göndermedi. Arka uç kişilik dağıtımından eski olabilir veya bu derleme kişiliği tanımıyor olabilir; Cursor\'ı güncelleyin, daha sonra tekrar deneyin veya agent_host_local_loop seçeneğini devre dışı bırakın.`'),
    (re.compile(r'`The server sent no per-mode tool decisions for \$\{([a-zA-Z0-9_$]+)\}, which Plan, Ask and Debug turns need\. The backend may predate their delivery; switch to Agent mode, retry later, or disable ag(?:\\\n)?ent_host_local_loop\.`'),
     r'`Sunucu ${\1} için Plan, Ask ve Debug turlarının ihtiyaç duyduğu mod başına araç kararlarını göndermedi. Arka uç bunların dağıtımından eski olabilir; Agent moduna geçin, daha sonra tekrar deneyin veya agent_host_local_loop seçeneğini devre dışı bırakın.`'),
    ('title:"Private inference gateway unreachable"',
     'title:"Özel çıkarım ağ geçidine ulaşılamıyor"'),
    (re.compile(r'`Could not reach your private inference gateway at \$\{([^}]+)\}\. Check your network or VPN, then try again\.`'),
     r'`${\1} adresindeki özel çıkarım ağ geçidinize ulaşılamadı. Ağınızı veya VPN\'inizi kontrol edip tekrar deneyin.`'),
    ('"Check your network or VPN, then try again"',
     '"Ağınızı veya VPN\'inizi kontrol edip tekrar deneyin"'),
    ('"Check your network, proxy or VPN, then try again"',
     '"Ağınızı, proxy\'nizi veya VPN\'inizi kontrol edip tekrar deneyin"'),
    ('title:"Private inference blocked the inference gateway"',
     'title:"Özel çıkarım, çıkarım ağ geçidini engelledi"'),
    (re.compile(r'`Private inference doesn\'t allow connections to \$\{([a-zA-Z0-9_$]+)\}`'),
     r'`Özel çıkarım ${\1} adresine bağlantılara izin vermiyor`'),
    ('"Check the inference gateway in private-inference.toml, or ask your admin to allow it"',
     '"private-inference.toml dosyasındaki çıkarım ağ geçidini kontrol edin veya yöneticinizden izin vermesini isteyin"'),
]

FILES = [
    'cursor-agent-exec-main.js',
    'cursor-agent-host-main.js',
    'cursor-local-agent-runtime-main.js',
    'cursor-agent-host-daemon.cjs',
]
OPTIONAL_FILES = {'cursor-local-agent-runtime-main.js', 'cursor-agent-host-daemon.cjs'}


def patch_text(s):
    """Verilen JS/CJS metnine REPS kurallarini uygular ve (yeni_metin, degisim_sayisi) dondurur."""
    n = 0
    for old_pat, new_s in REPS:
        if isinstance(old_pat, re.Pattern):
            s, c = old_pat.subn(new_s, s)
            n += c
        else:
            c = s.count(old_pat)
            if c:
                s = s.replace(old_pat, new_s)
                n += c
    return s, n


def patch_file(fname, ignore_perm=False, silent_if_missing=False):
    if not os.path.exists(fname):
        if not silent_if_missing:
            print(fname, 'yok, atlandi')
        return 0
    s = io.open(fname, encoding='utf-8').read()
    s2, n = patch_text(s)
    if n > 0:
        try:
            io.open(fname, 'w', encoding='utf-8', newline='').write(s2)
            print(fname, 'degisim:', n)
        except PermissionError:
            if not ignore_perm:
                raise
            print(fname, 'yazma izni bekleniyor (atlandi)')
    else:
        print(fname, 'degisim:', 0)
    return n


def patch_daemon(app_dir=r'C:\Program Files\cursor\resources\app', ignore_perm=True):
    daemon_path = os.path.join(
        app_dir, 'extensions', 'cursor-agent-host', 'dist', 'agent-host-daemon', 'dist', 'bin', 'daemon.cjs'
    )
    return patch_file(daemon_path, ignore_perm=ignore_perm, silent_if_missing=True)


def patch_claude_code():
    ext_dir = os.path.expanduser(r'~/.cursor/extensions')
    if not os.path.exists(ext_dir):
        return
    targets = glob.glob(os.path.join(ext_dir, 'anthropic.claude-code-*'))
    for tdir in targets:
        for subfile in ['extension.js', 'package.json', os.path.join('webview', 'index.js')]:
            fpath = os.path.join(tdir, subfile)
            if not os.path.exists(fpath):
                continue
            content = io.open(fpath, encoding='utf-8').read()
            if 'Open Claude Code' in content:
                content = content.replace('Open Claude Code', "Claude Code'u Aç")
                io.open(fpath, 'w', encoding='utf-8', newline='').write(content)
                print(f'{fpath} -> Claude Code güncellendi')


def patch_openai_codex():
    ext_dir = os.path.expanduser(r'~/.cursor/extensions')
    if not os.path.exists(ext_dir):
        return
    targets = glob.glob(os.path.join(ext_dir, 'openai.chatgpt-*'))
    for tdir in targets:
        for root, dirs, files in os.walk(tdir):
            for fname in files:
                if fname.endswith(('.js', '.json')):
                    fpath = os.path.join(root, fname)
                    try:
                        content = io.open(fpath, encoding='utf-8').read()
                        if 'Open Codex Sidebar' in content:
                            content = content.replace('Open Codex Sidebar', 'Codex Kenar Çubuğunu Aç')
                            io.open(fpath, 'w', encoding='utf-8', newline='').write(content)
                            print(f'{fpath} -> Codex Kenar Çubuğu güncellendi')
                    except Exception:
                        pass


if __name__ == '__main__':
    for fname in FILES:
        patch_file(fname, silent_if_missing=(fname in OPTIONAL_FILES))
    patch_daemon(ignore_perm=True)
    patch_claude_code()
    patch_openai_codex()
