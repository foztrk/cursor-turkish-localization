# -*- coding: utf-8 -*-
"""
patch_molten.py: Cursor'in modern Vite tabanli Molten arayuz varliklarini (renderer/assets)
Turkcelestirir.
- Hakkinda Modali: "Copy version info" -> "Sürüm Bilgisini Kopyala", "Version " -> "Sürüm "
- Ses Ayarlari: "Voice" -> "Ses", hiz, dil ve mikrofon aciklamalari
- Mikrofon Menusu: "System Default" -> "Sistem Varsayılanı"
- Dil Menusu: "Auto-detect" -> "Otomatik Algıla"
"""
import io
import os
import sys
import re
import glob
import json
import shutil
from concurrent.futures import ThreadPoolExecutor

DEFAULT_MOLTEN_APP = r"C:\Program Files\cursor\resources\app"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MOLTEN_REPLACEMENTS = [
    # Görsel Geri Bildirim Kuralları (14.11.2026)
    ('`Coordinator effort`', '`Composer Düşünme Düzeyi`'),
    ('var ed=`Coordinator effort`', 'var ed=`Composer Düşünme Düzeyi`'),
    ('`Cursor Marketplace`', '`Cursor Pazarı`'),
    ('nd=[{value:`low`,label:`Low`},{value:`medium`,label:`Medium`},{value:`high`,label:`High`}]', 'nd=[{value:`low`,label:`Düşük`},{value:`medium`,label:`Orta`},{value:`high`,label:`Yüksek`}]'),
    ('`Workers`', '`Çalışanlar`'),
    ('var td=`Workers`', 'var td=`Çalışanlar`'),
    ('m(`cursor`,`Cursor Marketplace`)', 'm(`cursor`,`Cursor Pazarı`)'),
    ('children:[`Voice chat with `,', 'children:[`Sesli sohbet: `,'),
    ('"aria-label":`Voice chat in progress`', '"aria-label":`Sesli sohbet sürüyor`'),
    ('"aria-label":`Voice chat transcript`', '"aria-label":`Sesli sohbet dökümü`'),
    ('label:`Voice chat transcript`', 'label:`Sesli sohbet dökümü`'),
    ('`Voice chat settings`', '`Sesli sohbet ayarları`'),
    ('`Your team admin turned off voice chat.`', '`Ekip yöneticiniz sesli sohbeti kapattı.`'),
    ('`Could not save the voice chat setting.`', '`Sesli sohbet ayarı kaydedilemedi.`'),
    ('`Words that send your prompt while you dictate. Voice chats ignore them.`', '`Dikte ederken isteminizi gönderen kelimeler. Sesli sohbetler bunları yok sayar.`'),
    ('`Usage limits reset on`', '`Kullanım limitleri sıfırlanır:`'),
    ('`Weekly usage resets on`', '`Haftalık kullanım sıfırlanır:`'),
    ('label:`Manage Origin Settings`', 'label:`Origin Ayarlarını Yönet`'),
    ('title:`Worktree Cleanup`', 'title:`Çalışma Ağacı Temizliği`'),
    ('`Cursor periodically removes old worktrees to free disk space. Tune how aggressively cleanup runs.`', '`Cursor, disk alanını boşaltmak için eski çalışma ağaçlarını düzenli olarak kaldırır. Temizliğin ne kadar agresif çalışacağını ayarlayın.`'),
    # Cursor 3.31.11 Görsel Geri Bildirim Kuralları (20.11.2026)
    ('p=`Update`,m=n.switchesApp?`Update: restart ${W}`:`Update: restart ${W} to install`', 'p=`Güncelle`,m=n.switchesApp?`Güncelle: ${W}\'ı yeniden başlat`:`Güncelle: yüklemek için ${W}\'ı yeniden başlat`'),
    ('p=`Updating`,m=`Updating: ${W} restarts when the update is ready`', 'p=`Güncelleniyor`,m=`Güncelleniyor: güncelleme hazır olduğunda ${W} yeniden başlar`'),
    ('p=`Installing`,m=n.switchesApp?`Restarting ${W}`:`Installing update`', 'p=`Yükleniyor`,m=n.switchesApp?`${W} yeniden başlatılıyor`:`Güncelleme yükleniyor`'),
    ('===void 0?`Match`:`Custom`', '===void 0?`Eşleştir`:`Özel`'),
    ('children:`Worker Model`', 'children:`Çalışan Modeli`'),
    ('"aria-label":`Worker Model`', '"aria-label":`Çalışan Modeli`'),
    ('"aria-label":`Worker models`', '"aria-label":`Çalışan modelleri`'),
    ('{value:`match`,children:`Match`}', '{value:`match`,children:`Eşleştir`}'),
    ('{value:`custom`,children:`Custom`}', '{value:`custom`,children:`Özel`}'),
    ("` (the model's default effort)`", '` (modelin varsayılan düzeyi)`'),
    # 20.11.2026 - 2. Parti: Özel Model, Uzaktan Denetim, Görevler, Ortam/Makine
    ('`Add Custom Model`', '`Özel Model Ekle`'),
    ('`Control local agents from your phone`', '`Telefonunuzdan yerel ajanları kontrol edin`'),
    ('`Control local agents on this computer from the Cursor iOS app.`', '`Bu bilgisayardaki yerel ajanları Cursor iOS uygulamasından kontrol edin.`'),
    ('`Start, check, and reply to agents running on this computer. Needs ${g} open and the computer awake.`', '`Bu bilgisayarda çalışan ajanları başlatın, kontrol edin ve yanıtlayın. ${g} açık ve bilgisayarın uyanık olması gerekir.`'),
    ('title:`This computer`', 'title:`Bu bilgisayar`'),
    ('title:`Paired devices`', 'title:`Eşleştirilmiş cihazlar`'),
    ('label:`Paired devices`', 'label:`Eşleştirilmiş cihazlar`'),
    ('var P=`Paired devices`', 'var P=`Eşleştirilmiş cihazlar`'),
    ('`Devices that can control this computer`', '`Bu bilgisayarı kontrol edebilen cihazlar`'),
    ('`No devices are currently paired with this computer.`', '`Şu anda bu bilgisayarla eşleştirilmiş cihaz yok.`'),
    ('title:`Other computers`', 'title:`Diğer bilgisayarlar`'),
    ('`Keep this computer awake`', '`Bu bilgisayarı uyanık tut`'),
    ('`Stay connected to your phone while plugged in.`', '`Şarja takılıyken telefonunuza bağlı kalın.`'),
    ('`Scan a QR code with your iPhone camera to pair.`', '`Eşleştirmek için iPhone kameranızla bir QR kodu tarayın.`'),
    ('title:`Pair a device`', 'title:`Cihaz eşleştir`'),
    ('`Pair a device`', '`Cihaz eşleştir`'),
    ('`Scan with your iPhone camera to open Cursor and pair.`', '`Cursor\'ı açıp eşleştirmek için iPhone kameranızla tarayın.`'),
    ('`Turn on Remote Control when you sign in on another computer.`', '`Başka bir bilgisayarda oturum açtığınızda Uzaktan Denetim\'i açın.`'),
    ('label:`Disable on all of my computers`', 'label:`Tüm bilgisayarlarımda devre dışı bırak`'),
    ('`You can register again later.`', '`Daha sonra tekrar kaydedebilirsiniz.`'),
    ('`Unregister all`', '`Tümünün kaydını sil`'),
    ('`Computer name`', '`Bilgisayar adı`'),
    ('`How this computer appears in the iOS app.`', '`Bu bilgisayarın iOS uygulamasında nasıl görüneceği.`'),
    ('`No devices paired yet`', '`Henüz eşleştirilmiş cihaz yok`'),
    # Uzaktan Denetim (remote-control-DCMDGsEl.js, pairing-dialog-BSKO_Szk.js, steer-dialog-DBiqQKsB.js)
    ('one:`sec`,many:`secs`', 'one:`sn`,many:`sn`'),
    ('one:`min`,many:`mins`', 'one:`dk`,many:`dk`'),
    ('one:`hr`,many:`hrs`', 'one:`sa`,many:`sa`'),
    ('one:`day`,many:`days`', 'one:`gün`,many:`gün`'),
    ('one:`wk`,many:`wks`', 'one:`hf`,many:`hf`'),
    ('one:`mo`,many:`mos`', 'one:`ay`,many:`ay`'),
    ('one:`yr`,many:`yrs`', 'one:`yıl`,many:`yıl`'),
    ('return n<-30?`in ${ie(-n)}`:n<30?`now`:`${ie(n)} ago`', 'return n<-30?`${ie(-n)} içinde`:n<30?`now`:`${ie(n)} önce`'),
    ('I=`Couldn\\u2019t load paired devices.`', 'I=`Eşleştirilmiş cihazlar yüklenemedi.`'),
    ('L=`Allow`', 'L=`İzin Ver`'),
    ('R=`Don\\u2019t allow`', 'R=`İzin Verme`'),
    ('z=`Disconnect\\u2026`', 'z=`Bağlantıyı Kes\\u2026`'),
    ('B=`Disconnect from this computer`', 'B=`Bu bilgisayarla bağlantıyı kes`'),
    ('V=`Disconnect`', 'V=`Bağlantıyı Kes`'),
    ('H=`Disconnect from all computers`', 'H=`Tüm bilgisayarlarla bağlantıyı kes`'),
    ('U=`It won\\u2019t be able to control this computer until it\\u2019s authorized here again.`', 'U=`Burada tekrar yetkilendirilene kadar bu bilgisayarı kontrol edemez.`'),
    ('W=`It won\\u2019t be able to control any of your computers. To use it again, authorize it as a new device.`', 'W=`Bilgisayarlarınızın hiçbirini kontrol edemez. Tekrar kullanmak için yeni bir cihaz olarak yetkilendirin.`'),
    ('G=`It will be able to start, check, and reply to agents on this computer. Only allow it if your device shows this code:`', 'G=`Bu bilgisayardaki ajanları başlatabilir, kontrol edebilir ve yanıtlayabilir. Yalnızca cihazınızda şu kod görünüyorsa izin verin:`'),
    ('K=`Unnamed device`', 'K=`Adsız cihaz`'),
    ('return`Waiting for approval \\u00B7 code ${e.verificationCode}`', 'return`Onay bekleniyor \\u00B7 kod ${e.verificationCode}`'),
    ('if(e.lastUsedAtMs===null)return`Not used yet`;let n=ae(e.lastUsedAtMs,t);return n===`now`?`Last used just now`:`Last used ${n}`', 'if(e.lastUsedAtMs===null)return`Henüz kullanılmadı`;let n=ae(e.lastUsedAtMs,t);return n===`now`?`Son kullanım: az önce`:`Son kullanım: ${n}`'),
    ('return`Paired with ${q(e,`the device`)}. It can now control this computer.`', 'return`${q(e,`cihaz`)} ile eşleştirildi. Artık bu bilgisayarı kontrol edebilir.`'),
    ('return`Disconnect ${q(e,`this device`)} from this computer?`', 'return`${q(e,`bu cihaz`)} cihazının bu bilgisayarla bağlantısı kesilsin mi?`'),
    ('return`Disconnect ${q(e,`this device`)} from all computers?`', 'return`${q(e,`bu cihaz`)} cihazının tüm bilgisayarlarla bağlantısı kesilsin mi?`'),
    ('let n=t?`all computers`:`this computer`;return`Couldn\\u2019t disconnect ${q(e,`the device`)} from ${n}. Try again.`', 'let n=t?`tüm bilgisayarlardan`:`bu bilgisayardan`;return`${q(e,`cihaz`)} bağlantısı ${n} kesilemedi. Tekrar deneyin.`'),
    ('return e===``?`Allow this device?`:`Allow \\u201C${e}\\u201D?`', 'return e===``?`Bu cihaza izin verilsin mi?`:`\\u201C${e}\\u201D cihazına izin verilsin mi?`'),
    ('return`A device requested control of this computer with the code ${e}, which another device already uses. It was not offered for approval.`', 'return`Bir cihaz, başka bir cihazın zaten kullandığı ${e} koduyla bu bilgisayarın denetimini istedi. Onaya sunulmadı.`'),
    ('return`Couldn\\u2019t approve ${q(e,`the device`)}. Try again from that device.`', 'return`${q(e,`cihaz`)} onaylanamadı. O cihazdan tekrar deneyin.`'),
    ('ve=`Remote Control`', 've=`Uzaktan Denetim`'),
    ('disconnected:`Offline`,connecting:`Connecting\\u2026`', 'disconnected:`Çevrimdışı`,connecting:`Bağlanıyor\\u2026`'),
    ('clockSkewed:`Check clock`', 'clockSkewed:`Saati kontrol edin`'),
    ('return e.count===1?`1 device waiting for approval`:`${e.count} devices waiting for approval`', 'return e.count===1?`1 cihaz onay bekliyor`:`${e.count} cihaz onay bekliyor`'),
    ('Ae=`Steer from Phone`', 'Ae=`Telefondan Yönet`'),
    ('`One of your organizations does not allow Remote Control`', '`Kuruluşlarınızdan biri Uzaktan Denetim\'e izin vermiyor`'),
    ('`Remote Control settings are unavailable`', '`Uzaktan Denetim ayarları kullanılamıyor`'),
    ('`Checking Remote Control settings\\u2026`', '`Uzaktan Denetim ayarları kontrol ediliyor\\u2026`'),
    ('v=`Connect ${l} to Your Phone`', 'v=`${l} Uygulamasını Telefonunuza Bağlayın`'),
    ('y=`Scan to download ${l} for iOS and steer your agents from anywhere`', 'y=`iOS için ${l} uygulamasını indirmek ve ajanlarınızı her yerden yönetmek için tarayın`'),
    ('label:`QR code linking to ${t}`', 'label:`${t} adresine yönlendiren QR kodu`'),
    ('nA={label:`Tasks`,icon:`checks`}', 'nA={label:`Görevler`,icon:`checks`}'),
    ('label:`Machines`', 'label:`Makineler`'),
    ('label:`Environments`', 'label:`Ortamlar`'),
    ('placeholder:`Search environments and repos`', 'placeholder:`Ortam ve depolarda ara`'),
    ('placeholder:`Search machines and pools`', 'placeholder:`Makine ve havuzlarda ara`'),
    ('`Environment`,`Environments`', '`Ortam`,`Ortam`'),
    ('`Repo`,`Repos`', '`Depo`,`Depo`'),
    ('`Machine`,`Machines`', '`Makine`,`Makine`'),
    ('ariaLabel:e===void 0?`Run on Cloud and ${t}`:`Run on Cloud, ${e}, and ${t}`', 'ariaLabel:e===void 0?`Bulutta ve ${t} üzerinde çalıştır`:`Bulutta, ${e} ve ${t} üzerinde çalıştır`'),
    ('z=`Run on`', 'z=`Çalıştırma yeri`'),

    # Discard ve Side Chat Kuralları (13.11.2026)
    ('`Side Chat`', '`Yan Sohbet`'),
    ('`New Side Chat`', '`Yeni Yan Sohbet`'),
    ('`Discard Changes`', '`Değişiklikleri Geri Al`'),
    ('`Discard All Changes`', '`Tüm Değişiklikleri Geri Al`'),

    # Kullanıcı Ekran Görüntüsü Düzeltmeleri (13.11.2026)
    ('label:`Task Sent`', 'label:`Görev Gönderildi`'),
    ('label:`Result Arrives`', 'label:`Sonuç Geldiğinde`'),
    ('label:`Needs Decision`', 'label:`Karar Gerektiğinde`'),
    ('`Task Sent`', '`Görev Gönderildi`'),
    ('`Result Arrives`', '`Sonuç Geldiğinde`'),
    ('`Needs Decision`', '`Karar Gerektiğinde`'),
    ('`Start voice chat`', '`Sesli sohbeti başlat`'),
    ('`Voice chat`', '`Sesli sohbet`'),
    ('`Talk with your agents out loud. Turn this off to hide voice chat everywhere you use Cursor.`', "`Ajanlarınızla sesli konuşun. Cursor'ı kullandığınız her yerde sesli sohbeti gizlemek için bunu kapatın.`"),
    ('`Library`', '`Kitaplık`'),
    ('`Invite teammates to this project`', '`Takım arkadaşlarını bu projeye davet et`'),
    ('`Invite teammates`', '`Takım arkadaşlarını davet et`'),

    # Cursor 3.30.8 Menü ve Buton Kuralları
    ('label:`&&Undo`', 'label:`&&Geri Al`'),
    ('label:`&&Redo`', 'label:`&&Yinele`'),
    ('label:`Cu&&t`', 'label:`&&Kes`'),
    ('label:`&&Copy`', 'label:`&&Kopyala`'),
    ('label:`&&Paste`', 'label:`&&Yapıştır`'),
    ('label:`Select &&All`', 'label:`&&Tümünü Seç`'),
    ('label:`&&Changes`', 'label:`&&Değişiklikler`'),
    ('label:`New &&Browser`', 'label:`Yeni &&Tarayıcı`'),
    ('label:`&&Browser`', 'label:`&&Tarayıcı`'),
    ('label:`New &&Terminal`', 'label:`Yeni &&Terminal`'),
    ('label:`&&Files`', 'label:`&&Dosyalar`'),
    ('label:`&&Terminal`', 'label:`&&Terminal`'),
    ('label:`&&Minimap`', 'label:`&&Mini Harita`'),
    ('label:`&&Status Bar`', 'label:`&&Durum Çubuğu`'),
    ('label:`&&Zoom In`', 'label:`&&Yakınlaştır`'),
    ('label:`Zoom &&Out`', 'label:`&&Uzaklaştır`'),
    ('label:`&&Reset Zoom`', 'label:`&&Yakınlaştırmayı Sıfırla`'),
    ('label:`&&Command Palette`', 'label:`&&Komut Paleti`'),
    ('label:`&&Keyboard Shortcuts`', 'label:`&&Klavye Kısayolları`'),
    ('label:`Report &&Issue`', 'label:`&&Sorun Bildir`'),
    ('label:`View &&License`', 'label:`&&Lisansı Görüntüle`'),
    ('label:`&&Export Diagnostics\\u2026`', 'label:`Tanılamaları &&Dışa Aktar\\u2026`'),
    ('label:`&&Settings`', 'label:`&&Ayarlar`'),
    ('label:`E&&xit`', 'label:`Çı&&kış`'),
    ('label:`New &&Agent`', 'label:`Yeni &&Ajan`'),
    ('label:`Open &&Folder`', 'label:`Klasör &&Aç`'),
    ('label:`&&About ${Oe}`', 'label:`${Oe} &&Hakkında`'),
    ('title:`Undo`', 'title:`Geri Al`'),
    ('title:`Redo`', 'title:`Yinele`'),
    ('title:`Cut`', 'title:`Kes`'),
    ('title:`Paste`', 'title:`Yapıştır`'),
    ('title:`Command Palette`', 'title:`Komut Paleti`'),
    ('title:`Keyboard Shortcuts`', 'title:`Klavye Kısayolları`'),
    ('title:`About Cursor`', 'title:`Cursor Hakkında`'),
    ('title:`Review Changes`', 'title:`Değişiklikleri İncele`'),
    ('title:`Reset Zoom`', 'title:`Yakınlaştırmayı Sıfırla`'),
    ('title:`Canvas: Reset Zoom`', 'title:`Tuval: Yakınlaştırmayı Sıfırla`'),
    ('var b=`Status Chimes`;', 'var b=`Durum Sesleri`;'),
    ('children:`Resume`', 'children:`Devam Et`'),
    ('title:`Commit & Push`', 'title:`Commit ve Push Et`'),
    ('`Default chooses an Explore model based on availability and cost`', '`Varsayılan, kullanılabilirlik ve maliyete göre bir Keşfet modeli seçer`'),
    ('`Model overrides will only be used in Max Mode`', '`Model geçersiz kılmaları yalnızca Maks Modunda kullanılacaktır`'),

    ("`Approve MCP tool`", "`MCP aracını onayla`"),
    ("`Approve file deletion`", "`Dosya silmeyi onayla`"),
    ("`Approve file edit`", "`Dosya düzenlemeyi onayla`"),
    ("`Approve pending action`", "`Bekleyen eylemi onayla`"),
    ("`Approve terminal command`", "`Terminal komutunu onayla`"),
    ("`Allow all`", "`Tümüne izin ver`"),
    ("`Allow Members to Publish`", "`Üyelerin Yayınlamasına İzin Ver`"),
    ("`Allow PR Approval`", "`PR Onayına İzin Ver`"),
    ("`Allowlist Options`", "`İzin Listesi Seçenekleri`"),
    ("`(Blocked by admin)`", "`(Yönetici tarafından engellendi)`"),
    ("`(Default Branch)`", "`(Varsayılan Dal)`"),
    ("`(Optional)`", "`(İsteğe bağlı)`"),
    ("`(optional)`", "`(isteğe bağlı)`"),
    ("`Awaiting Admin Approval`", "`Yönetici Onayı Bekleniyor`"),
    ("`1 minute`", "`1 dakika`"),
    ("`5 minutes`", "`5 dakika`"),
    ("`10 minutes`", "`10 dakika`"),
    ("`15 minutes`", "`15 dakika`"),
    ("`30 minutes`", "`30 dakika`"),
    ("`60 minutes`", "`60 dakika`"),
    ("`Ask Agent`", "`Ajana Sor`"),
    ("`Ask Mode`", "`Soru Modu`"),
    ("`Ask questions`", "`Sorular sorun`"),
    ("`Agent Conversations`", "`Ajan Konuşmaları`"),
    ("`Agent Instructions`", "`Ajan Talimatları`"),
    ("`Agent Mode`", "`Ajan Modu`"),
    ("`Agent Window`", "`Ajan Penceresi`"),
    ("`Agent is blocked`", "`Ajan engellendi`"),
    ("`Agent is using this terminal. It's read-only.`", "`Ajan bu terminali kullanıyor. Salt okunurdur.`"),
    ("`Background terminal is still running`", "`Arka plan terminali hâlâ çalışıyor`"),
    ("`Archive Agent with Running Subagents?`", "`Çalışan Alt Ajanları Olan Ajan Arşivlensin mi?`"),
    ("`Archive All Below`", "`Aşağıdakilerin Tümünü Arşivle`"),
    ("`Archive running agent?`", "`Çalışan ajan arşivlendi mi?`"),
    ("`Ask Before Quitting with Running Agents`", "`Çalışan Ajanlar Varken Çıkmadan Önce Sor`"),
    ("`Auto-Approve Mode Transitions`", "`Mod Geçişlerini Otomatik Onayla`"),
    ("`Add memory notes...`", "`Bellek notları ekleyin...`"),
    ("`Add single comment`", "`Tek bir yorum ekle`"),
    ("`Add to Side Chat`", "`Yan Sohbete Ekle`"),
    ("`Add to chat`", "`Sohbete ekle`"),
    ("`Add your own MCP server`", "`Kendi MCP sunucunuzu ekleyin`"),
    ("`Add Another Account`", "`Başka Bir Hesap Ekle`"),
    ("`Add Environment`", "`Ortam Ekle`"),
    ("`Add Metric`", "`Metrik Ekle`"),
    ("`Add Repositories`", "`Depolar Ekle`"),
    ("`Add Secrets`", "`Gizli Diziler Ekle`"),
    ("`Add Tool or MCP`", "`Araç veya MCP Ekle`"),
    ("`Add Trigger`", "`Tetikleyici Ekle`"),
    ("`Add a Custom MCP`", "`Özel MCP Ekle`"),
    ("`Add a comment`", "`Yorum ekle`"),
    ("`Add a comment...`", "`Yorum ekle...`"),
    ("`Add current folder`", "`Geçerli klasörü ekle`"),
    ("`Add description`", "`Açıklama ekle`"),
    ("`Add filter`", "`Filtre ekle`"),
    ("`Added or Removed`", "`Eklendi veya Kaldırıldı`"),
    ("`Adjust Plan`", "`Planı Ayarla`"),
    ("`Adjust on-demand limit`", "`İsteğe bağlı limiti ayarla`"),
    ("`Adjust your on-demand limit`", "`İsteğe bağlı limitinizi ayarlayın`"),
    ("`All Changes`", "`Tüm Değişiklikler`"),
    ("`All Commits`", "`Tüm Commit'ler`"),
    ("`All Fonts`", "`Tüm Yazı Tipleri`"),
    ("`All MCP servers added`", "`Tüm MCP sunucuları eklendi`"),
    ("`All MCP servers from this plugin are already added.`", "`Bu eklentideki tüm MCP sunucuları zaten eklendi.`"),
    ("`All Plugins`", "`Tüm Eklentiler`"),
    ("`All Runs`", "`Tüm Çalıştırmalar`"),
    ("`All issues resolved`", "`Tüm sorunlar çözüldü`"),
    # Ses Ayarları (Voice Settings)
    ("`Status chimes`", "`Durum sesleri`"),
    ("`Play subtle tones when a task is sent, a result arrives after silence, the agent needs a decision, or an error occurs.`",
     "`Bir görev gönderildiğinde, sessizlikten sonra bir sonuç geldiğinde, ajanın bir karara ihtiyacı olduğunda veya bir hata oluştuğunda hafif ses tonları çal.`"),
    # Bulut Ajanları ve Korumalı Alan (Cloud & Sandbox)
    ("`Cloud agents work in secure, isolated VMs with a clone of your repo. Connect your project and git provider to get started.`",
     "`Bulut ajanları, deponuzun bir klonuyla güvenli, yalıtılmış sanal makinelerde çalışır. Başlamak için projenizi ve git sağlayıcınızı bağlayın.`"),
    ("`Cloud agents work from a clone of your repository in a secure sandbox. Connect GitHub to get started.`",
     "`Bulut ajanları, deponuzun güvenli bir korumalı alandaki klonundan çalışır. Başlamak için GitHub'ı bağlayın.`"),
    ("`Cloud agents work in secure, isolated VMs with a clone of your repo. Connect to get started.`",
     "`Bulut ajanları, deponuzun bir klonuyla güvenli, yalıtılmış sanal makinelerde çalışır. Başlamak için bağlanın.`"),
    ("`Cloud agents work from a clone of `", "`Bulut ajanları, `"),
    ("` in a secure, isolated sandbox. Connect to get started.`", "` deposunun güvenli, yalıtılmış bir korumalı alandaki klonundan çalışır. Başlamak için bağlanın.`"),
    # Uzak Makineler (Remote Machines)
    ("`No remote machines yet.`", "`Henüz uzak makine yok.`"),
    # Kenar Çubuğu Filtre ve Gruplama (Boot Sidebar Filters & Grouping)
    ("title:`Filters`", "title:`Filtreler`"),
    ("children:`Status`", "children:`Durum`"),
    ("children:`Source`", "children:`Kaynak`"),
    ("children:`Workspace`", "children:`Çalışma Alanı`"),
    ("children:`Branch`", "children:`Dal`"),
    ("children:`Reset`", "children:`Sıfırla`"),
    ("children:`Manual`", "children:`Manuel`"),
    ("title:`Chats`", "title:`Sohbetler`"),
    ("title:`Groups`", "title:`Gruplar`"),
    ("`Expand All`", "`Tümünü Genişlet`"),
    ("`Collapse All`", "`Tümünü Daralt`"),
    # Git / Pane Chrome Eylemleri
    ("{label:`Commit & Push`,loading:`Committing...`}", "{label:`Commit ve Gönder`,loading:`Commit ve Gönderiliyor...`}"),
    ("{label:`Create Branch, Commit & Push`,loading:`Committing...`}", "{label:`Dal Oluştur, Commit ve Gönder`,loading:`Commit ve Gönderiliyor...`}"),
    ("{label:`Create Branch & Commit`,loading:`Committing...`}", "{label:`Dal Oluştur ve Commit'le`,loading:`Commit'leniyor...`}"),
    ("{label:`Create Branch`,loading:`Creating Branch...`}", "{label:`Dal Oluştur`,loading:`Dal Oluşturuluyor...`}"),
    ("{label:`Commit`,loading:`Committing...`}", "{label:`Commit'le`,loading:`Commit'leniyor...`}"),
    ("{label:`Commit & Create PR`,loading:`Creating PR...`}", "{label:`Commit ve PR Oluştur`,loading:`PR Oluşturuluyor...`}"),
    ("{label:`Push`,loading:`Pushing...`}", "{label:`Pushla`,loading:`Pushlanıyor...`}"),
    ("{label:`Create PR`,loading:`Creating PR...`}", "{label:`PR Oluştur`,loading:`PR Oluşturuluyor...`}"),
    ("{label:`Fix Merge Conflicts`,loading:`Fixing...`}", "{label:`Birleştirme Çakışmalarını Düzelt`,loading:`Düzeltiliyor...`}"),
    ("{label:`Fast Forward Branch`,loading:`Updating...`}", "{label:`Dalı Hızlı İleri Sar`,loading:`Güncelleniyor...`}"),
    ("{label:`Create PRs`,loading:`Creating PRs...`}", "{label:`PR'ları Oluştur`,loading:`PR'lar Oluşturuluyor...`}"),
    # LL / RL / zL sözlükleri
    ("{value:`repository`,label:`Repository`,icon:`folder-library`}", "{value:`repository`,label:`Depo`,icon:`folder-library`}"),
    ("{value:`workspace`,label:`Workspace`,icon:`folder`}", "{value:`workspace`,label:`Çalışma Alanı`,icon:`folder`}"),
    ("{value:`status`,label:`Status`,icon:`circle-dashed`}", "{value:`status`,label:`Durum`,icon:`circle-dashed`}"),
    ("error:{label:`Error`,icon:`x-circle`}", "error:{label:`Hata`,icon:`x-circle`}"),
    ("unread:{label:`Unread`,icon:`bell`}", "unread:{label:`Okunmadı`,icon:`bell`}"),
    ("draft:{label:`Draft`,icon:`circle-dashed`}", "draft:{label:`Taslak`,icon:`circle-dashed`}"),
    ("draft:{label:`PR Draft`,icon:`git-pull-request-draft`}", "draft:{label:`PR Taslak`,icon:`git-pull-request-draft`}"),
    ("e===`local`?{label:`Local`,icon:`laptop`}", "e===`local`?{label:`Yerel`,icon:`laptop`}"),
    ("`Already in Another Workspace`", "`Zaten Başka Bir Çalışma Alanında`"),
    ("`Always ask`", "`Her zaman sor`"),
    ("`Always run`", "`Her zaman çalıştır`"),
    ("`Any Project`", "`Herhangi Bir Proje`"),
    ("`Any Service`", "`Herhangi Bir Servis`"),
    ("`Any Team`", "`Herhangi Bir Takım`"),
    ("`Anyone with the link`", "`Bağlantıya sahip olan herkes`"),
    ("`Appearance`", "`Görünüm`"),
    ("`Are you sure you want to delete this comment?`", "`Bu yorumu silmek istediğinizden emin misiniz?`"),
    ("`Automate with Hooks`", "`Kancalarla (Hooks) Otomatikleştirin`"),
    ("`Automatically register computers`", "`Bilgisayarları otomatik kaydet`"),
    ("`Automation failed`", "`Otomasyon başarısız oldu`"),
    ("`Available repositories`", "`Kullanılabilir depolar`"),
    ("`Batch edits`", "`Toplu düzenlemeler`"),
    ("`Branch (optional)`", "`Dal (isteğe bağlı)`"),
    ("`Branch name`", "`Dal adı`"),
    ("`Copy version info`", "`Sürüm Bilgisini Kopyala`"),
    ("Copy version info", "Sürüm Bilgisini Kopyala"),
    ("[`Version `,", "[`Sürüm `,"),
    ("label:`System Default`", "label:`Sistem Varsayılanı`"),
    ("id:`voice`,label:`Voice`", "id:`voice`,label:`Ses`"),
    ("label:`Speed`,description:`How quickly the voice speaks in voice chats.`",
     "label:`Hız`,description:`Sesin sesli sohbetlerde konuşma hızı.`"),
    ("label:`Language`,description:`Language used in voice chats.`",
     "label:`Dil`,description:`Sesli sohbetlerde kullanılan dil.`"),
    ("label:`Microphone`,description:`Microphone used in voice chats.`",
     "label:`Mikrofon`,description:`Sesli sohbetlerde kullanılan mikrofon.`"),
    ("auto:`Auto-detect`", "auto:`Otomatik Algıla`"),
    ("en:`English`", "en:`İngilizce`"),
    ("tr:`Turkish`", "tr:`Türkçe`"),
    ("?`This PC`:`This Computer`", "?`Bu Bilgisayar`:`Bu Bilgisayar`"),
    ("?`This PC`:e.includes(`Mac`)?`This Mac`:`This Computer`", "?`Bu Bilgisayar`:e.includes(`Mac`)?`Bu Mac`:`Bu Bilgisayar`"),
    ("??`Select Environment`", "??`Ortam Seç`"),
    ("`No Repo`", "`Depo Yok`"),
    ("=`No Repository`", "=`Depo Yok`"),
    ("=`Start from scratch`", "=`Sıfırdan başla`"),
    ("children:`No recent agents`", "children:`Son Kullanılan Ajan Yok`"),
    ("children:`No recent agents yet.`", "children:`Henüz son kullanılan ajan yok.`"),
    ("`Search remote repos...`", "`Uzak depolarda ara...`"),
    ("title:`Computer Use`", "title:`Bilgisayar Kullanımı`"),
    ("label:`Computer Use`", "label:`Bilgisayar Kullanımı`"),
    ("=`Computer Use`", "=`Bilgisayar Kullanımı`"),
    ("`Always-allowed apps: Cursor can use these in any chat without asking. Remove one to be asked again.`",
     "`Her zaman izin verilen uygulamalar: Cursor bunları herhangi bir sohbette sormadan kullanabilir. Tekrar sorulması için birini kaldırın.`"),
    ("`No always-allowed apps yet. Choose Always Allow when Cursor asks to use an app.`",
     "`Henüz her zaman izin verilen uygulama yok. Cursor bir uygulamayı kullanmak için izin istediğinde Her Zaman İzin Ver'i seçin.`"),
    ("`Refresh model list`", "`Model Listesini Yenile`"),
    ("`Refreshing model list`", "`Model Listesi Yenileniyor`"),
    ("`Sync your local skills to use them with Cloud Agents. Any changes will update automatically.`",
     "`Bulut Ajanlarıyla kullanmak için yerel becerilerinizi eşitleyin. Yapılan değişiklikler otomatik olarak güncellenir.`"),
    ("offerAction:`Sync`", "offerAction:`Eşitle`"),
    ("offerDismiss:`Not now`", "offerDismiss:`Şimdi Değil`"),
    ("Search This PC...", "Bu Bilgisayarda Ara..."),
    ("Search skills, context, chats", "Becerilerde, bağlamda, sohbetlerde ara"),
    ("Search custom modes", "Özel modlarda ara"),

    # === Yanıt Değerlendirme Tooltipleri (Thumbs Up / Down) ===
    ("t===`up`?`Good Response`:`Bad Response`", "t===`up`?`İyi Yanıt`:`Kötü Yanıt`"),
    ('"aria-label":t===`up`?`Thumbs up`:`Thumbs down`', '"aria-label":t===`up`?`İyi yanıt`:`Kötü yanıt`'),
    ("children:`Good Response`", "children:`İyi Yanıt`"),
    ("children:`Bad Response`", "children:`Kötü Yanıt`"),
    ("s=i===void 0?`Good Response`:i,o=r===void 0?`Bad Response`:r", "s=i===void 0?`İyi Yanıt`:i,o=r===void 0?`Kötü Yanıt`:r"),

    # === Proje ve Ortamlar / Makineler Açılır Menüleri ===
    ("label:`Environments`", "label:`Ortamlar`"),
    ("title:`Environments`", "title:`Ortamlar`"),
    ("children:`Environments`", "children:`Ortamlar`"),
    ("placeholder:`Search environments`", "placeholder:`Ortamlarda ara...`"),
    ("placeholder:`Search environments...`", "placeholder:`Ortamlarda ara...`"),
    ('"aria-label":`Search environments`', '"aria-label":`Ortamlarda ara`'),
    ('"aria-label":`Environments`', '"aria-label":`Ortamlar`'),
    ("ee=`Machines`", "ee=`Makineler`"),
    ("children:`Machines`", "children:`Makineler`"),
    ('"aria-label":`Remote Machines`', '"aria-label":`Uzak Makineler`'),
    ("children:`Remote Machines`", "children:`Uzak Makineler`"),
    ("N=`Search machines and pools`", "N=`Makinelerde ve havuzlarda ara...`"),
    ("title:`My Machines`", "title:`Makinelerim`"),
    ("title:`Pools`", "title:`Havuzlar`"),
    ("[`My Machines`,", "[`Makinelerim`,"),
    ("[`Other Pools`,", "[`Diğer Havuzlar`,"),
    ("[`Any Repo`,", "[`Herhangi Bir Depo`,"),
    ("`Other Pools`", "`Diğer Havuzlar`"),
    ("`Any Repo`", "`Herhangi Bir Depo`"),
    ("`My Machines`", "`Makinelerim`"),

    # === Alt Çubuk Cloud Butonu ===
    ("let n=e??`Cloud`", "let n=e??`Bulut`"),
    ("ariaLabel:e===void 0?`Run on Cloud`:`Run on Cloud and ${e}`", "ariaLabel:e===void 0?`Bulutta Çalıştır`:`Bulutta ve ${e} üzerinde çalıştır`"),
    ("ariaLabel:e===void 0?`Run on Cloud and ${t}`:`Run on Cloud, ${e}`", "ariaLabel:e===void 0?`Bulutta ve ${t} üzerinde çalıştır`:`Bulutta, ${e} üzerinde çalıştır`"),
    ("title:`Target environment: cloud`", "title:`Hedef ortam: bulut`"),
    ("label:`Continue in Cloud`", "label:`Bulutta Devam Et`"),
    (":`Move to Cloud`", ":`Buluta Taşı`"),
    ("label:`Cloud`", "label:`Bulut`"),

    # === Ajan / Proje Menü Aksiyonları ve Kopyalama ===
    ("children:`Copy Branch`", "children:`Dalı Kopyala`"),
    ("children:`Copy Web Link`", "children:`Bağlantıyı Kopyala`"),
    ("children:`Copy Deep Link`", "children:`Derin Bağlantıyı Kopyala`"),
    ("children:`Copy Request ID`", "children:`İstek Kimliğini Kopyala`"),
    ("children:`Copy Transcript`", "children:`Dökümü Kopyala`"),
    ("children:`Open in Web`", "children:`Web'de Aç`"),
    ('{"aria-label":`Move to`', '{"aria-label":`Taşı`'),
    ("children:`Move to`", "children:`Taşı`"),
    ("children:`No destinations available`", "children:`Kullanılabilir hedef yok`"),
    ('{"aria-label":`Add to Project`', '{"aria-label":`Projeye Ekle`'),
    ("children:`Add to Project`", "children:`Projeye Ekle`"),
    ("title:`Couldn't add the agent to the project`", "title:`Ajan projeye eklenemedi`"),
    ("children:`Move to Side Chat`", "children:`Yan Sohbete Taşı`"),
    ("children:`Move to cloud and keep working there.`", "children:`Buluta taşıyın ve orada çalışmaya devam edin.`"),
    ("Move to Recycle Bin", "Geri Dönüşüm Kutusuna Taşı"),
    ("Move to Trash", "Çöp Kutusuna Taşı"),
    ("Move to this machine", "Bu makineye taşı"),
    ("Move to my Cursor account", "Cursor hesabıma taşı"),
    ("Z(`copyLink`,`Copy Link`", "Z(`copyLink`,`Bağlantıyı Kopyala`"),
    ("Z(`copyLink`,`Copy Web Link`", "Z(`copyLink`,`Bağlantıyı Kopyala`"),
    ("case`project`:return`Add to Project`", "case`project`:return`Projeye Ekle`"),
    ("project:`Add to Project`", "project:`Projeye Ekle`"),
    ("children:`New Agent in`", "children:`Şurada Yeni Ajan:`"),

    # === Eklenti Pazarı ve Yönetim (Done / Bitti Butonu) ===
    ("children:l?`Done`:`Edit`", "children:l?`Bitti`:`Düzenle`"),
    ("children:l?\"Done\":\"Edit\"", "children:l?\"Bitti\":\"Düzenle\""),
    ("doneAction:`Done`", "doneAction:`Bitti`"),
    ("doneAction:\"Done\"", "doneAction:\"Bitti\""),
    ("label:`Done`", "label:`Bitti`"),
    ("label:\"Done\"", "label:\"Bitti\""),

    # === Tam Ekran Tooltipleri (Molten) ===
    ("Exit Full Screen", "Tam Ekrandan Çık"),
    ("Enter Full Screen", "Tam Ekrana Geç"),

    # === Eklenti Pazarı Açıklamaları (Google Workspace vb.) ===
    ("Search, read, draft, and manage email.", "E-postaları arayın, okuyun, taslak oluşturun ve yönetin."),
    ("Search events and schedule meetings.", "Etkinlikleri arayın ve toplantıları planlayın."),
    ("Search, read, create, and share files.", "Dosyaları arayın, okuyun, oluşturun ve paylaşın."),
    ("Read, draft, and edit docs.", "Belgeleri okuyun, taslak oluşturun ve düzenleyin."),
    ("Read, write, and format spreadsheets.", "Elektronik tabloları okuyun, yazın ve biçimlendirin."),
    ("Read, edit, and export presentations.", "Sunumları okuyun, düzenleyin ve dışa aktarın."),
    ("Send, receive, and search chat messages.", "Sohbet mesajlarını gönderin, alın ve arayın."),
    ("Slack AI tools for users and developers: interact with messages, channels, and workflows.", "Kullanıcılar ve geliştiriciler için Slack yapay zekâ araçları: mesajlar, kanallar ve iş akışlarıyla etkileşim kurun."),

    # === Molten Sohbet Turu Eylemleri & Çalışma Grubu (startup-packages) ===
    ('workedFor:e=>`Worked for ${e}`,reply:`Reply`', 'workedFor:e=>`${e} boyunca çalıştı`,reply:`Yanıtla`'),
    ('thumbsUp:`Thumbs up`,thumbsDown:`Thumbs down`', 'thumbsUp:`Beğen`,thumbsDown:`Beğenme`'),
    ('copiedExclaim:`Copied!`', 'copiedExclaim:`Kopyalandı!`'),
    ('forkingChat:`Forking chat`', 'forkingChat:`Sohbet çatallanıyor`'),
    ('workGroup:{working:`Working`,worked:`Worked`,initializedProject:`Initialized project`', 'workGroup:{working:`Çalışıyor`,worked:`Çalıştı`,initializedProject:`Proje başlatıldı`'),
    ('forDuration:e=>`${e} boyunca`', 'forDuration:e=>`· ${e}`'),
    ('forDuration:e=>`for ${e}`', 'forDuration:e=>`· ${e}`'),

    # === Otomasyonlar & Özelleştir Fallback Nesneleri (AutomationRunSummaryDialog / view-xGt-s7ZX / startup-packages) ===
    ('getStartedBanner:{eyebrow:`Managed Agents`,title:`Codebase protection, built in`,description:e=>`Agents that watch every pull request and catch problems before they merge. ${e} maintains them, and you see every run and decision.`,cta:`Get started`,dismiss:`Dismiss and show all agents`}',
     'getStartedBanner:{eyebrow:`Yönetilen Ajanlar`,title:`Yerleşik kod tabanı koruması`,description:e=>`Her pull request\'i izleyen ve birleştirilmeden önce sorunları yakalayan ajanlar. Bunları ${e} yönetir; siz de her çalıştırmayı ve kararı görürsünüz.`,cta:`Başlayın`,dismiss:`Kapat ve tüm ajanları göster`}'),
    ('emptyDescription:`Run agents on a schedule or automatically in response to events. Billed at plan rates.`,nameColumn:`Automations`,createButton:`New Automation`,noResults:`No Results Found`,loadingAutomations:`Loading automations`,model:`Model`,createdBy:`Created By`,status:`Status`,tools:`Tools`,active:`Active`,inactive:`Inactive`,untitled:`Untitled`,editDetails:`Edit Details`,duplicate:`Duplicate`',
     'emptyDescription:`Ajanları belirli bir takvime göre veya olaylara yanıt olarak otomatik çalıştırın. Plan tarifesinden faturalandırılır.`,nameColumn:`Otomasyonlar`,createButton:`Yeni Otomasyon`,noResults:`Sonuç Bulunamadı`,loadingAutomations:`Otomasyonlar Yükleniyor`,model:`Model`,createdBy:`Oluşturan`,status:`Durum`,tools:`Araçlar`,active:`Etkin`,inactive:`Devre Dışı`,untitled:`Adsız`,editDetails:`Ayrıntıları Düzenle`,duplicate:`Çoğalt`'),
    ('searchEverything:`Search Plugins, Skills, MCPs...`',
     'searchEverything:`Eklenti, Beceri ve MCP\'lerde ara...`'),
    ('manage:`Manage`,browseMarketplace:`Browse Marketplace`',
     'manage:`Yönet`,browseMarketplace:`Pazar Yerine Göz At`'),
    ('customize:`Customize`,marketplace:`Marketplace`',
     'customize:`Özelleştir`,marketplace:`Pazar Yeri`'),
    ('filterAll:`All`,filterCursorMarketplace:`Cursor Pazarı`,filterTeam:`Team`,filterPersonal:`Personal`',
     'filterAll:`Tümü`,filterCursorMarketplace:`Cursor Pazarı`,filterTeam:`Ekip`,filterPersonal:`Kişisel`'),
    ('removeMarketplaceDescription:`This marketplace will be removed from your account. The source repository won\'t be affected.`',
     'removeMarketplaceDescription:`Bu pazar yeri hesabınızdan kaldırılacak. Kaynak depo bundan etkilenmez.`'),
    ('groupLabels:{MCPs:`MCPs`,Skills:`Skills`,Subagents:`Subagents`,Rules:`Rules`,Commands:`Commands`,Hooks:`Hooks`}',
     'groupLabels:{MCPs:`MCP\'ler`,Skills:`Beceriler`,Subagents:`Alt Ajanlar`,Rules:`Kurallar`,Commands:`Komutlar`,Hooks:`Kancalar`}'),
    ('teamPluginRequired:`Team Plugins cannot be uninstalled`,extensionPluginManaged:`This plugin is managed by a VS Code extension`,teamPluginConfigureDisabled:`Plugin configuration is managed by your team`',
     'teamPluginRequired:`Ekip Eklentileri kaldırılamaz`,extensionPluginManaged:`Bu eklenti bir VS Code uzantısı tarafından yönetiliyor`,teamPluginConfigureDisabled:`Eklenti yapılandırması ekibiniz tarafından yönetiliyor`'),
    ('tabs:{plugins:`Plugins`,mcps:`MCPs`,skills:`Skills`,agents:`Subagents`,rules:`Rules`,commands:`Commands`,hooks:`Hooks`}',
     'tabs:{plugins:`Eklentiler`,mcps:`MCP\'ler`,skills:`Beceriler`,agents:`Alt Ajanlar`,rules:`Kurallar`,commands:`Komutlar`,hooks:`Kancalar`}'),
    ('`This marketplace and its access settings will be removed. The source repository won\'t be affected.`',
     '`Bu pazar yeri ve erişim ayarları kaldırılacak. Kaynak depo bundan etkilenmez.`'),

    # === Güvenlik Ajanları Fallback Dizgileri (security-agents) ===
    ("repo_unreachable:`Can't reach repo`",
     "repo_unreachable:`Depoya ulaşılamıyor`"),
    ("repositoryUnreachable:`Cursor couldn't reach this repository, so no cloud agent could start. Check that the finding's repository URL is the repository's clone URL, and that your team's source control integration can access it.`",
     "repositoryUnreachable:`Cursor bu depoya ulaşamadığı için bulut ajanı başlatılamadı. Bulgunun depo URL'sinin deponun klonlama URL'si olduğunu ve ekibinizin kaynak denetimi tümleştirmesinin buna erişebildiğini doğrulayın.`"),
    ("customInstructionScannerDescription:`Tell the scanner where and how to scan, such as what to focus on, what to skip, or context about your project.`",
     "customInstructionScannerDescription:`Tarayıcıya neleri ve nasıl tarayacağını bildirin; örneğin nelere odaklanacağı, neleri atlayacağı veya projenizle ilgili bağlam bilgileri.`"),
    ("customInstructionReviewerCaption:`To add threat modeling instructions for a repository, check in a .grok/SECURITY_REVIEW.md file.`",
     "customInstructionReviewerCaption:`Bir depo için tehdit modelleme yönergeleri eklemek amacıyla .grok/SECURITY_REVIEW.md dosyasını depoya işleyin.`"),
    ("customInstructionScannerCaption:`To add threat modeling instructions for a repository, check in a .grok/VULNERABILITY_SCAN.md file.`",
     "customInstructionScannerCaption:`Bir depo için tehdit modelleme yönergeleri eklemek amacıyla .grok/VULNERABILITY_SCAN.md dosyasını depoya işleyin.`"),

    # === WSL Bağlantı İletişim Kutusu Fallback (wsl-connect-dialog) ===
    ('id:`wsl-distros.recent`,message:`Recent`',
     'id:`wsl-distros.recent`,message:`Son Kullanılanlar`'),

    # === Yönetilen Ajanlar Başlangıç Fallback (managed-agents-onboarding-copy) ===
    ('steps:{general:{label:`General`,title:`Get Started`},bugbot:{label:`Bugbot`,title:`Bugbot`,prompt:`Catch real bugs in PRs before review.`},security:{label:e[`security-reviewer`],title:e[`security-reviewer`],prompt:`Catch risky security issues in every PR.`},[o]:{label:e[`vulnerability-scanner`],title:e[`vulnerability-scanner`],prompt:`Continuously find and fix vulnerabilities.`},"pr-routing":{label:`PR Routing & Approval`,title:`PR Routing & Approval`,prompt:`Route PRs to reviewers & approve low-risk changes.`},[a]:{label:i.title,title:i.title,prompt:`Investigate production alerts and find the root cause.`},"change-monitor":{label:r.title,title:r.title,prompt:r.description}}',
     'steps:{general:{label:`Genel`,title:`Başlayın`},bugbot:{label:`Bugbot`,title:`Bugbot`,prompt:`İnceleme öncesinde PR\'lardaki gerçek hataları yakalayın.`},security:{label:e[`security-reviewer`],title:e[`security-reviewer`],prompt:`Her PR\'daki riskli güvenlik sorunlarını yakalayın.`},[o]:{label:e[`vulnerability-scanner`],title:e[`vulnerability-scanner`],prompt:`Güvenlik açıklarını sürekli olarak bulun ve düzeltin.`},"pr-routing":{label:`PR Yönlendirme ve Onay`,title:`PR Yönlendirme ve Onay`,prompt:`PR\'ları inceleyicilere yönlendirin ve düşük riskli değişiklikleri onaylayın.`},[a]:{label:i.title,title:i.title,prompt:`Üretim uyarılarını araştırın ve kök nedeni bulun.`},"change-monitor":{label:r.title,title:r.title,prompt:r.description}}'),
    ('contactAdminToOnboard:`Contact your team admin to onboard agents.`',
     'contactAdminToOnboard:`Ajanları eklemek için ekip yöneticinizle iletişime geçin.`'),
    ('generalSubtitleIndividual:`Connect code access and Slack for your account.`',
     'generalSubtitleIndividual:`Hesabınız için kod erişimini ve Slack\'i bağlayın.`'),
    ('generalSubtitleTeam:e=>`Connect code access and Slack for Team ${e}.`',
     'generalSubtitleTeam:e=>`${e} Ekibi için kod erişimini ve Slack\'i bağlayın.`'),
    ('generalSubtitleYourTeam:`Connect code access and Slack for your team.`',
     'generalSubtitleYourTeam:`Ekibiniz için kod erişimini ve Slack\'i bağlayın.`'),
    ('onlyAdminCanOnboard:`Only a team admin can onboard agents.`',
     'onlyAdminCanOnboard:`Ajanları yalnızca bir ekip yöneticisi ekleyebilir.`'),
    ('checkingSourceControl:`Checking your source control connections...`',
     'checkingSourceControl:`Kaynak denetimi bağlantılarınız denetleniyor...`'),
    ('connectSourceControlToContinue:`Connect at least one source control provider to continue`',
     'connectSourceControlToContinue:`Devam etmek için en az bir kaynak denetimi sağlayıcısı bağlayın`'),
    ('enableUsageBasedBillingToContinue:`Enable usage-based billing to continue`',
     'enableUsageBasedBillingToContinue:`Devam etmek için kullanım tabanlı faturalandırmayı etkinleştirin`'),
    ('enableOnDemandToContinue:`Enable on-demand spending to continue`',
     'enableOnDemandToContinue:`Devam etmek için isteğe bağlı harcamayı etkinleştirin`'),
    ('repositoriesStillLoading:`Repositories are still loading`',
     'repositoriesStillLoading:`Depolar hâlâ yükleniyor`'),
    ('continue:`Continue`,finish:`Get Started`,saving:`Saving...`,stepPreview:e=>`${e} preview`',
     'continue:`Devam Et`,finish:`Başlayın`,saving:`Kaydediliyor...`,stepPreview:e=>`${e} önizlemesi`'),
    ('agentBylines:{bugbot:`Review every PR for hard logic bugs`,security:`Review every PR for risky security issues`,[o]:`Scan codebases at rest for vulnerabilities`,[a]:`Investigate production alerts and report the root cause`}',
     'agentBylines:{bugbot:`Her PR\'ı zorlu mantık hatalarına karşı inceleyin`,security:`Her PR\'ı riskli güvenlik sorunlarına karşı inceleyin`,[o]:`Kod tabanlarını güvenlik açıklarına karşı tarayın`,[a]:`Üretim uyarılarını araştırın ve kök nedeni raporlayın`}'),
    ('requestReviewers:{title:`Enable PR Routing and Requests for Review`,description:`Based on code ownership and commit history`}',
     'requestReviewers:{title:`PR Yönlendirme ve İnceleme İsteklerini Etkinleştir`,description:`Kod sahipliğine ve commit geçmişine göre`}'),
    ('approvePullRequests:{title:`Automatically Approve PRs`,description:`Approve low-risk PRs after configuration`}',
     'approvePullRequests:{title:`PR\'ları Otomatik Onayla`,description:`Yapılandırma sonrasında düşük riskli PR\'ları onaylayın`}'),
    ('readonlyContent:{bugbot:{title:`Bugbot`,description:`Catch and fix real bugs before they reach production`,features:[{title:`Real bug detection`,description:`Finds logic bugs, edge cases, and more on every PR`},{title:`Reviews tailored to your team`,description:`Supports team and repo rules for custom reviews`},{title:`Adjustable review effort`,description:`Configure effort levels to balance speed and depth`}]},security:{title:e[`security-reviewer`],description:`Catch risky security issues in every PR`,features:[{title:`Secure every PR before merge`,description:`Reviews PRs for vulnerabilities`},{title:`Security tailored to your team`,description:`Reviews based on custom security practices`}]},[o]:{title:e[`vulnerability-scanner`],description:`Continuously find and fix vulnerabilities`,features:[{title:`Regularly scan codebase for risk`,description:`Scans codebases at rest for vulnerabilities`},{title:`Security tailored to your team`,description:`Scan based on custom security practices`}]},"pr-routing":{title:`PR Routing & Approval`,description:`Route PRs to reviewers & approve low-risk changes`,features:[{title:`Automatic reviewer assignment`,description:`Routes PRs to the right reviewers`},{title:`Risk-based PR approval system`,description:`Approves PRs based on the risk level`},{title:`Customization support`,description:`Customize approval rules based on custom practices`}]}}',
     'readonlyContent:{bugbot:{title:`Bugbot`,description:`Gerçek hataları üretime ulaşmadan önce yakalayın ve düzeltin`,features:[{title:`Gerçek hata algılama`,description:`Her PR\'da mantık hatalarını, uç durumları ve daha fazlasını bulur`},{title:`Ekibinize özel incelemeler`,description:`Özel incelemeler için ekip ve depo kurallarını destekler`},{title:`Ayarlanabilir inceleme düzeyi`,description:`Hız ve derinliği dengelemek için düzeyi yapılandırın`}]},security:{title:e[`security-reviewer`],description:`Her PR\'daki riskli güvenlik sorunlarını yakalayın`,features:[{title:`Birleştirmeden önce her PR\'ı güvenceye alın`,description:`PR\'ları güvenlik açıklarına karşı inceler`},{title:`Ekibinize özel güvenlik`,description:`Özel güvenlik uygulamalarına göre inceler`}]},[o]:{title:e[`vulnerability-scanner`],description:`Güvenlik açıklarını sürekli olarak bulun ve düzeltin`,features:[{title:`Kod tabanını risklere karşı düzenli tarayın`,description:`Kod tabanlarını güvenlik açıklarına karşı tarar`},{title:`Ekibinize özel güvenlik`,description:`Özel güvenlik uygulamalarına göre tarama yapar`}]},"pr-routing":{title:`PR Yönlendirme ve Onay`,description:`PR\'ları inceleyicilere yönlendirin ve düşük riskli değişiklikleri onaylayın`,features:[{title:`Otomatik inceleyici atama`,description:`PR\'ları doğru inceleyicilere yönlendirir`},{title:`Risk tabanlı PR onay sistemi`,description:`PR\'ları risk düzeyine göre onaylar`},{title:`Özelleştirme desteği`,description:`Onay kurallarını özel uygulamalara göre özelleştirin`}]}}'),
    ('noRepositoriesEnabled:`No repositories enabled`',
     'noRepositoriesEnabled:`Etkinleştirilmiş depo yok`'),
    ('enabledForReposInOrganizations:({repositoryCount:e,organizationCount:t})=>`Enabled for ${`${e.toLocaleString()} ${e===1?`repo`:`repos`}`} in ${`${t.toLocaleString()} ${t===1?`organization`:`organizations`}`}`',
     'enabledForReposInOrganizations:({repositoryCount:e,organizationCount:t})=>`${`${t.toLocaleString()} ${t===1?`kuruluş`:`kuruluş`}`} içindeki ${`${e.toLocaleString()} ${e===1?`depo`:`depo`}`} için etkin`'),
    ('loadingRepositories:`Loading repositories...`,view:`View`,viewRepositoriesWithAgentEnabled:e=>`View repositories with ${e} enabled`,enableAgent:e=>`Enable ${e}`',
     'loadingRepositories:`Depolar yükleniyor...`,view:`Görüntüle`,viewRepositoriesWithAgentEnabled:e=>`${e} etkin olan depoları görüntüle`,enableAgent:e=>`${e} Etkinleştir`'),
    ('schedule:`Schedule`,scanFrequency:`Scan frequency`,scanDay:`Scan day`,scanTime:`Scan time`,slackChannelForReports:`Slack channel to send reports`,frequencyHourly:`Hourly`,frequencyDaily:`Daily`,frequencyWeekly:`Weekly`,weekdays:[`Sunday`,`Monday`,`Tuesday`,`Wednesday`,`Thursday`,`Friday`,`Saturday`]',
     'schedule:`Zamanlama`,scanFrequency:`Tarama sıklığı`,scanDay:`Tarama günü`,scanTime:`Tarama saati`,slackChannelForReports:`Raporların gönderileceği Slack kanalı`,frequencyHourly:`Saatlik`,frequencyDaily:`Günlük`,frequencyWeekly:`Haftalık`,weekdays:[`Pazar`,`Pazartesi`,`Salı`,`Çarşamba`,`Perşembe`,`Cuma`,`Cumartesi`]'),
    ('securityStepBlocks:{"agents-loading":`Checking your team\'s security agents...`,"agents-load-failed":`Couldn\'t load your team\'s agents. Reload to finish setup.`,"team-switch-loading":`Checking your team\'s Security Agents setting...`,"team-switch-load-failed":`Couldn\'t load your team\'s Security Agents setting. Reload to finish setup.`,"team-switch-off":`Security Agents are off for your team. A team admin must turn them on first.`}',
     'securityStepBlocks:{"agents-loading":`Ekibinizin güvenlik ajanları denetleniyor...`,"agents-load-failed":`Ekibinizin ajanları yüklenemedi. Kurulumu tamamlamak için yeniden yükleyin.`,"team-switch-loading":`Ekibinizin Güvenlik Ajanları ayarı denetleniyor...`,"team-switch-load-failed":`Ekibinizin Güvenlik Ajanları ayarı yüklenemedi. Kurulumu tamamlamak için yeniden yükleyin.`,"team-switch-off":`Ekibiniz için Güvenlik Ajanları kapalı. Önce bir ekip yöneticisinin bunları açması gerekir.`}'),
    ('teamAlreadyHasAgent:`Your team already has this agent.`,manageIt:`Manage it`,securityAgentsOff:`Security Agents are off for your team.`,turnThemOn:`Turn them on`,checkingConnection:`Checking connection...`,notConnected:`Not connected`',
     'teamAlreadyHasAgent:`Ekibinizde bu ajan zaten var.`,manageIt:`Yönet`,securityAgentsOff:`Ekibiniz için Güvenlik Ajanları kapalı.`,turnThemOn:`Aç`,checkingConnection:`Bağlantı denetleniyor...`,notConnected:`Bağlı değil`'),
    ('prRoutingGitlabUnsupported:`PR Routing & Approval works with GitHub and Origin repositories. It can\'t request reviewers or approve merge requests on GitLab yet. Turn off PR Routing to finish setup.`',
     'prRoutingGitlabUnsupported:`PR Yönlendirme ve Onay, GitHub ve Origin depolarıyla çalışır. Henüz GitLab\'de inceleyici isteyemez veya birleştirme isteklerini onaylayamaz. Kurulumu tamamlamak için PR Yönlendirmeyi kapatın.`'),
    ('noProviderRepositoriesFound:e=>`No ${C.format(e)} repositories found. Connect or manage source control on the General step.`',
     'noProviderRepositoriesFound:e=>`${C.format(e)} deposu bulunamadı. Genel adımında kaynak denetimini bağlayın veya yönetin.`'),

    # === Rollouts Fallback Nesnesi (cursor-ui-copy) ===
    ('pageTitle:`Rollouts`,pageDescription:`Automatically monitor changes deployed to production.`,deployments:`Deployments`,services:`Services`,settings:`Settings`,bands:{needs:`Attention`,watching:`Monitoring`,awaiting:`Pending`,verified:`Verified`},scopes:{mine:`Mine`,all:`Team`},changeFilters:`Change filters`,loadingRollouts:`Loading rollouts`,loadingBand:e=>`Loading ${e}`,bandRegion:e=>`${e} rollouts`,couldNotLoadChanges:`Could not load changes.`,couldNotLoadBand:`Could not load these changes.`,staleNotice:`Could not load the latest changes.`,retry:`Retry`,noRollouts:`No rollouts`,statuses:{pending:`Pending`,deploying:`Deploying`,monitoring:`Monitoring`,verified:`Verified`,failed:`Deploy failed`,issue:`Issues found`,"issue-crit":`Critical issues found`},finishSetup:`Finish setup`,finishSetupTitle:`You turned on Rollouts, but it isn\'t watching your deploys yet.`,finishSetupBody:e=>`Finish setup in a couple of minutes and ${e} will start checking every rollout for problems.`,howToSendDeploymentEvents:`How to send deployment events`,elapsedSeconds:e=>`${e}s`,elapsedMinutes:e=>`${e}m`,yesterday:`Yesterday`,stampTitle:({created:e,updated:t})=>[e===null?null:`Created ${e}`,t===null?null:`Last update ${t}`].filter(e=>e!==null).join(` \\u00B7 `)',
     'pageTitle:`Yayınlamalar`,pageDescription:`Üretime dağıtılan değişiklikleri otomatik olarak izleyin.`,deployments:`Dağıtımlar`,services:`Hizmetler`,settings:`Ayarlar`,bands:{needs:`İlgi Gerekiyor`,watching:`İzleniyor`,awaiting:`Bekliyor`,verified:`Doğrulandı`},scopes:{mine:`Bana Ait`,all:`Ekip`},changeFilters:`Değişiklik filtreleri`,loadingRollouts:`Yayınlamalar yükleniyor`,loadingBand:e=>`${e} yükleniyor`,bandRegion:e=>`${e} yayınlamaları`,couldNotLoadChanges:`Değişiklikler yüklenemedi.`,couldNotLoadBand:`Bu değişiklikler yüklenemedi.`,staleNotice:`En son değişiklikler yüklenemedi.`,retry:`Tekrar Dene`,noRollouts:`Yayınlama yok`,statuses:{pending:`Bekliyor`,deploying:`Dağıtılıyor`,monitoring:`İzleniyor`,verified:`Doğrulandı`,failed:`Dağıtım başarısız`,issue:`Sorunlar bulundu`,"issue-crit":`Kritik sorunlar bulundu`},finishSetup:`Kurulumu tamamla`,finishSetupTitle:`Yayınlamaları açtınız, ancak henüz dağıtımlarınızı izlemiyor.`,finishSetupBody:e=>`Kurulumu birkaç dakika içinde tamamlayın; ${e} her yayınlamayı sorunlara karşı kontrol etmeye başlasın.`,howToSendDeploymentEvents:`Dağıtım olayları nasıl gönderilir`,elapsedSeconds:e=>`${e}sn`,elapsedMinutes:e=>`${e}dk`,yesterday:`Dün`,stampTitle:({created:e,updated:t})=>[e===null?null:`Oluşturulma: ${e}`,t===null?null:`Son güncelleme: ${t}`].filter(e=>e!==null).join(` \\u00B7 `)'),

    # === Yüksek Görünürlüklü Molten Düz JSX Metinleri (3.35.4) ===
    ('`Marketplace Settings`', '`Pazaryeri Ayarları`'),
    ('`Confirm Plugin Removal`', '`Eklenti Kaldırmayı Onayla`'),
    ('`Command palette`', '`Komut paleti`'),
    ('`Type a message...`', '`Bir mesaj yazın...`'),
    ('{label:`Checking for Updates...`,enabled:!1}', '{label:`Güncellemeler Denetleniyor...`,enabled:!1}'),
    ('{label:`Downloading Update...`,enabled:!1}', '{label:`Güncelleştirme İndiriliyor...`,enabled:!1}'),
    ('{label:`Installing Update...`,enabled:!1}', '{label:`Güncelleştirme Yükleniyor...`,enabled:!1}'),
    ('`Request Denied`', '`İstek Reddedildi`'),
    ('`Request Again`', '`Tekrar İstek Gönder`'),
    ('`Try Again`', '`Tekrar Dene`'),
    ('`Connect Again`', '`Tekrar Bağlan`'),
    ('`Use Another Workspace`', '`Başka Bir Çalışma Alanı Kullan`'),
    ('`Remove from Slack`', '`Slack\'ten Kaldır`'),
    ('`Cancel Request`', '`İsteği İptal Et`'),
    ('`Forget App`', '`Uygulamayı Unut`'),
    ('`All Reviews`', '`Tüm İncelemeler`'),
    ('`Bugbot is Disabled`', '`Bugbot Devre Dışı`'),
    ('`Upgrade to unlock Bugbot`', '`Bugbot\'un kilidini açmak için yükseltin`'),
    ('`Configure Webhooks`', '`Web Kancalarını Yapılandır`'),
    ('`Update Automation Access?`', '`Otomasyon Erişimi Güncellensin mi?`'),
    ('`Dashboard only`', '`Yalnızca pano`'),
    ('`Code + dashboard`', '`Kod + pano`'),
    ('`Open Pull Request`', '`Çekme İsteğini (PR) Aç`'),
    ('`Comment on Pull Request`', '`Çekme İsteğine Yorum Yap`'),
    ('`Request Reviewers`', '`İnceleyici İste`'),
    ('`Send to Slack`', '`Slack\'e Gönder`'),
    ('`Request limit increase`', '`Limit artışı iste`'),
    ('`Change owner`', '`Sahibi değiştir`'),
    ('`Security Review`', '`Güvenlik İncelemesi`'),
    ('`Vulnerability Remediation`', '`Güvenlik Açığı Giderme`'),
    ('`Restack`', '`Yeniden Yığ`'),
    ('`Update Stack`', '`Yığını Güncelle`'),
    ('`Update Branch`', '`Dalı Güncelle`'),
]


_MOLTEN_REP_UNSAFE_BEFORE_RE = re.compile(
    r'(?:\._\(\s*|===|!==|\bcase\s*|\b(?:sQ|XZ)\(\s*|\bid:\s*|\.get\(\s*|\.has\(\s*)$'
)
_MOLTEN_REP_UNSAFE_AFTER_RE = re.compile(r'^\s*(?:===|!==)')


def _apply_molten_replacements(content):
    hits = 0
    for old_s, new_s in MOLTEN_REPLACEMENTS:
        if old_s not in content:
            continue
        if old_s.startswith("`"):
            out = []
            last = 0
            start = 0
            olen = len(old_s)
            while True:
                idx = content.find(old_s, start)
                if idx == -1:
                    break
                before = content[max(0, idx - 16):idx]
                after = content[idx + olen:min(len(content), idx + olen + 8)]
                if _MOLTEN_REP_UNSAFE_BEFORE_RE.search(before) or _MOLTEN_REP_UNSAFE_AFTER_RE.match(after):
                    start = idx + olen
                    continue
                out.append(content[last:idx])
                out.append(new_s)
                hits += 1
                last = idx + olen
                start = last
            if last > 0:
                out.append(content[last:])
                content = "".join(out)
        else:
            c = content.count(old_s)
            content = content.replace(old_s, new_s)
            hits += c
    return content, hits


_AST_MODEL_DESCS = {
    "2.5x more expensive, but faster speeds.": "2,5 kat daha pahalı, ancak daha yüksek hız sunar.",
    "2x more expensive, but faster speeds.": "2 kat daha pahalı, ancak daha yüksek hız sunar.",
    "2x more expensive, but significantly faster speeds.": "2 kat daha pahalı, ancak belirgin biçimde daha yüksek hız sunar.",
    "6x more expensive, but significantly faster speeds.": "6 kat daha pahalı, ancak belirgin biçimde daha yüksek hız sunar.",
    "Anthropic's earlier flagship model, great for difficult tasks.": "Anthropic'in önceki amiral gemisi modeli; zorlu görevler için harika.",
    "Anthropic's large model class, great for difficult agentic tasks.": "Anthropic'in büyük model sınıfı; zorlu ajanlı görevler için harika.",
    "Anthropic's large model class, great for difficult tasks.": "Anthropic'in büyük model sınıfı; zorlu görevler için harika.",
    "Anthropic's mid-size model class, great for everyday use.": "Anthropic'in orta ölçekli model sınıfı; günlük kullanım için harika.",
    "Anthropic's most powerful model, great for difficult tasks.": "Anthropic'in en güçlü modeli; zorlu görevler için harika.",
    "Anthropic's small, fast model class, great for quick everyday tasks.": "Anthropic'in küçük ve hızlı model sınıfı; hızlı günlük görevler için harika.",
    "Anthropic's smartest model, great for difficult tasks.": "Anthropic'in en akıllı modeli; zorlu görevler için harika.",
    "Coding model from Moonshot AI for long-horizon software engineering": "Moonshot AI'dan uzun soluklu yazılım mühendisliği için kodlama modeli",
    "Complex coding, computer use, and professional work at a fraction of Astra's price.": "Astra fiyatının çok altında karmaşık kodlama, bilgisayar kullanımı ve profesyonel işler.",
    "Context size the model has available.": "Modelin kullanabileceği bağlam boyutu.",
    "Context window the model may use.": "Modelin kullanabileceği bağlam penceresi.",
    "Controls how much reasoning effort the model uses before responding.": "Modelin yanıt vermeden önce ne kadar düşünme düzeyi kullanacağını belirler.",
    "Does the model use thinking to generate its response? Thinking off is supported at effort Low, Medium and High only; Extra High and Max always think.": "Model yanıt üretirken düşünme kullansın mı? Düşünme kapalı seçeneği yalnızca Düşük, Orta ve Yüksek düzeylerde desteklenir; Çok Yüksek ve Maks her zaman düşünür.",
    "Does the model use thinking to generate its response?": "Model yanıt üretirken düşünme kullansın mı?",
    "Earlier Anthropic Fable model, for difficult tasks.": "Zorlu görevler için önceki Anthropic Fable modeli.",
    "Earlier Anthropic Opus model, for difficult tasks.": "Zorlu görevler için önceki Anthropic Opus modeli.",
    "Earlier Google Flash model, for fast daily use.": "Hızlı günlük kullanım için önceki Google Flash modeli.",
    "Earlier OpenAI model, for complex tasks.": "Karmaşık görevler için önceki OpenAI modeli.",
    "Effort the model uses to generate its response.": "Modelin yanıt üretirken kullandığı düşünme düzeyi.",
    "Fast, low-cost everyday coding tasks.": "Hızlı ve düşük maliyetli günlük kodlama görevleri.",
    "Good default for everyday tasks, balanced for quality and speed.": "Günlük görevler için iyi bir varsayılan; kalite ve hız arasında dengeli.",
    "Balanced quality and speed, recommended for most tasks": "Dengeli kalite ve hız; çoğu görev için önerilir",
    "Google's flash model, great for daily use.": "Google'ın Flash modeli; günlük kullanım için harika.",
    "Google's frontier model. Great for complex, multi-step  coding work that benefits from deeper reasoning and a large context window": "Google'ın öncü modeli. Daha derin akıl yürütme ve geniş bağlam penceresi gerektiren karmaşık, çok adımlı kodlama işleri için harika",
    "Google's frontier model. Great for complex, multi-step coding work that benefits from deeper reasoning and a large context window": "Google'ın öncü modeli. Daha derin akıl yürütme ve geniş bağlam penceresi gerektiren karmaşık, çok adımlı kodlama işleri için harika",
    "Google's latest Flash model. Fast and cost-efficient for everyday agentic coding.": "Google'ın en yeni Flash modeli. Günlük ajanlı kodlama için hızlı ve uygun maliyetli.",
    "Google's latest flagship model, great for daily use.": "Google'ın en yeni amiral gemisi modeli; günlük kullanım için harika.",
    "Google's latest flash model, great for daily use.": "Google'ın en yeni Flash modeli; günlük kullanım için harika.",
    "Google's most capable model. Great for complex software engineering, long agentic coding tasks, and document-heavy work.": "Google'ın en yetenekli modeli. Karmaşık yazılım mühendisliği, uzun ajanlı kodlama görevleri ve belge yoğun işler için harika.",
    "Great for daily use.": "Günlük kullanım için harika.",
    "Meta's flagship model, great for agentic coding.": "Meta'nın amiral gemisi modeli; ajanlı kodlama için harika.",
    "Older Google Flash model, for fast, low-cost tasks.": "Hızlı ve düşük maliyetli görevler için eski Google Flash modeli.",
    "Older OpenAI model, for planning, debugging, and coding.": "Planlama, hata ayıklama ve kodlama için eski OpenAI modeli.",
    "OpenAI's flagship GPT-5.6 model. Strongest agentic coding, biology, and cybersecurity capabilities, with a new max reasoning effort.": "OpenAI'nın amiral gemisi GPT-5.6 modeli. Yeni maks düşünme düzeyiyle en güçlü ajanlı kodlama, biyoloji ve siber güvenlik yetenekleri.",
    "OpenAI's latest flagship model. Great for complex tasks.": "OpenAI'nın en yeni amiral gemisi modeli. Karmaşık görevler için harika.",
    "OpenAI's model specifically for coding. Good for ambitious coding tasks.": "OpenAI'nın özellikle kodlama için geliştirdiği model. İddialı kodlama görevleri için uygun.",
    "OpenAI's most capable model, built for the hardest end-to-end work.": "OpenAI'nın en yetenekli modeli; en zorlu uçtan uca işler için geliştirildi.",
    "Reasoning effort sent to the provider as reasoning_effort.": "Sağlayıcıya reasoning_effort olarak gönderilen düşünme düzeyi.",
    "Reasoning effort the model uses to generate its response.": "Modelin yanıt üretirken kullandığı düşünme düzeyi.",
    "Significantly faster but consumes more usage": "Belirgin biçimde daha hızlıdır ancak daha fazla kullanım tüketir",
    "SpaceXAI's most powerful model, built for complex coding and knowledge work.": "SpaceXAI'nın en güçlü modeli; karmaşık kodlama ve bilgi işleri için geliştirildi.",
    "The cost is 2x when the input exceeds 272k tokens.": "Girdi 272k tokeni aştığında maliyet 2 katına çıkar.",
    "This model has special data retention policies.": "Bu modelin özel veri saklama politikaları vardır.",
    "Visual reasoning, computer use, and everyday coding at half Sol's price.": "Sol fiyatının yarısına görsel akıl yürütme, bilgisayar kullanımı ve günlük kodlama.",
}


def _build_tr_ast_js(fn_name, arg1, arg2, arg3):
    dm_json = json.dumps(_AST_MODEL_DESCS, ensure_ascii=False, separators=(',', ':'))
    return (
        "function __trAstStr(s){"
        "if(typeof s!=='string')return s;"
        "const d={Fast:'Hızlı',High:'Yüksek',Medium:'Orta',Low:'Düşük',Max:'Maks',Minimal:'En Az',Default:'Varsayılan',Standard:'Standart',Auto:'Otomatik','No Thinking':'Düşünme Yok','Extra High':'Çok Yüksek'};"
        "let t=s.trim();"
        "if(d[t])return s.replace(t,d[t]);"
        "if(t==='Learn more')return s.replace('Learn more','Daha fazla bilgi');"
        "let r=s.replace(/((?:^|\\s)(?:No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard))+$/g,m=>m.replace(/No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard/g,k=>d[k]??k));"
        "r=r.replace(/\\((Fast|High|Medium|Low|Max|Minimal)\\)$/gi,(_,k)=>'('+(d[k[0].toUpperCase()+k.slice(1).toLowerCase()]??k)+')');"
        "r=r.replace(/([0-9]+[kKmM]?)[ ]+context window/gi,'$1 bağlam penceresi');"
        "r=r.replace(/Version:[ ]*(extra high|high|medium|low|minimal|max|none|no thinking)(?:[ ]+(?:reasoning[ ]+)?effort)?/gi,(_,lvl)=>'Sürüm: '+({'extra high':'çok yüksek',high:'yüksek',medium:'orta',low:'düşük',minimal:'en az',max:'maks',none:'yok','no thinking':'düşünme yok'}[lvl.toLowerCase()]??lvl)+' düşünme düzeyi');"
        "r=r.replace(/Version:[ ]*preview/gi,'Sürüm: önizleme');"
        "r=r.replace(/^(?:reasoning[ ]+)?effort$/gi,'düşünme düzeyi').replace(/Version:/g,'Sürüm:');"
        f"const dm={dm_json};"
        "for(const [k,v] of Object.entries(dm)){if(r.includes(k))r=r.split(k).join(v);}"
        "r=r.replace(/The same (.+?) model at ([0-9.]+x) the price, using Anthropic's fast mode\\./g,'Anthropic\\'in hızlı modunu kullanarak $2 fiyata aynı $1 modeli.');"
        "r=r.replace(/The same (.+?) model, using OpenAI's fast priority processing at ([0-9.]+x) the price\\./g,'OpenAI\\'nın hızlı öncelikli işlemini kullanarak $2 fiyata aynı $1 modeli.');"
        "r=r.replace(/A smaller, faster (.+?) model\\. Great for simpler coding tasks\\./g,'Daha küçük ve daha hızlı bir $1 modeli. Daha basit kodlama görevleri için harika.');"
        "r=r.replace(/Balanced (.+?) model for everyday work\\./g,'Günlük işler için dengeli $1 modeli.');"
        "r=r.replace(/Roughly corresponds to (mini|nano) on earlier GPT models\\./g,'Önceki GPT modellerindeki $1 sürümüne kabaca karşılık gelir.');"
        "r=r.replace(/Fast, affordable (.+?) tier with strong capability at the lowest [^.]*?cost\\./g,'En düşük maliyetle güçlü yetenek sunan hızlı ve uygun fiyatlı $1 katmanı.');"
        "r=r.replace(/The smallest (.+?) model\\. Optimized for speed and low cost\\./g,'En küçük $1 modeli. Hız ve düşük maliyet için optimize edilmiştir.');"
        "r=r.replace(/The predecessor to ([^,]+?), built for complex coding and knowledge work\\./g,'Karmaşık kodlama ve bilgi işleri için geliştirilen $1 öncesi model.');"
        "return r}"
        f"function {fn_name}({arg1},{arg2},{arg3}){{if(typeof {arg1}=='string')return __trAstStr({arg1});"
    )


# (guard_substr, compiled_regex, replacement)
MOLTEN_GUARDED_REGEX_REPS = [
    # Model parametresi özet etiketi (startup-shared: High/Medium/No Thinking/Fast)
    ("displayName",
     re.compile(r'return ([a-zA-Z0-9_$]+)\?\.displayName!==void 0&&\1\.displayName\.trim\(\)!==``\?\1\.displayName:([a-zA-Z0-9_$]+)===`true`\?([a-zA-Z0-9_$]+)\.name:\2\b(?!;)'),
     r'let __trM={Context:`Bağlam`,Effort:`Düşünme Düzeyi`,Fast:`Hızlı`,Reasoning:`Muhakeme`,Speed:`Hız`,"No Thinking":`Düşünme Yok`,None:`Yok`,Minimal:`En Az`,Low:`Düşük`,Medium:`Orta`,High:`Yüksek`,"Extra High":`Çok Yüksek`,Max:`Maks`,Default:`Varsayılan`,Standard:`Standart`},__trV=\1?.displayName!==void 0&&\1.displayName.trim()!==``?\1.displayName:\2===`true`?\3.name:\2;return __trM[__trV]??__trV'),
    # ModelPicker fallback labels (Ee) & parametre dropdownları (fn)
    ("restoreDefaultParameters",
     re.compile(r'([a-zA-Z0-9_$]+)=\{searchPlaceholder:`Search models`,noModelsFound:`No models found`,modelSelection:`Model selection`,countOptions:`Count options`,restoreDefaultParameters:`Restore default parameters`,editParameters:`Edit`\}'),
     r'\1={searchPlaceholder:`Modellerde ara`,noModelsFound:`Model bulunamadı`,modelSelection:`Model seçimi`,countOptions:`Sayı seçenekleri`,restoreDefaultParameters:`Varsayılan parametreleri geri yükle`,editParameters:`Düzenle`}'),
    ("blockedByAdminAllowlist",
     re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{let ([a-zA-Z0-9_$]+)=\[\];for\(let ([a-zA-Z0-9_$]+) of \2\)\{let ([a-zA-Z0-9_$]+)=\5\.parameterType\?\.booleanParameter;if\(\6!==void 0\)\{let ([a-zA-Z0-9_$]+)=\6\.values!==void 0&&\6\.values\.length>0\?\6\.values:\[\{value:`true`\},\{value:`false`\}\];\4\.push\(\{kind:`boolean`,id:\5\.id,name:\5\.name,markdownTooltip:\5\.markdownTooltip,values:\7\.map\([a-zA-Z0-9_$]+=>\(\{value:[a-zA-Z0-9_$]+\.value,displayName:[a-zA-Z0-9_$]+\.displayName\?\?\([a-zA-Z0-9_$]+\.value===`true`\?\3\.on:\3\.off\),blockedByAdminAllowlist:[a-zA-Z0-9_$]+\.blockedByAdminAllowlist\}\)\)\}\);continue\}let ([a-zA-Z0-9_$]+)=\5\.parameterType\?\.enumParameter;\8!==void 0&&\4\.push\(\{kind:`enum`,id:\5\.id,name:\5\.name,markdownTooltip:\5\.markdownTooltip,values:\8\.values\.map\([a-zA-Z0-9_$]+=>\(\{value:[a-zA-Z0-9_$]+\.value,displayName:[a-zA-Z0-9_$]+\.displayName\?\?[a-zA-Z0-9_$]+\.value,markdownTooltip:[a-zA-Z0-9_$]+\.markdownTooltip,modelPickerBadges:[a-zA-Z0-9_$]+\.modelPickerBadges,blockedByAdminAllowlist:[a-zA-Z0-9_$]+\.blockedByAdminAllowlist\}\)\)\}\)\}return \4\}'),
     r'const __trP=s=>{if(typeof s!=="string")return s;const m={Context:`Bağlam`,Effort:`Düşünme Düzeyi`,Fast:`Hızlı`,Reasoning:`Muhakeme`,Speed:`Hız`,"No Thinking":`Düşünme Yok`,None:`Yok`,Minimal:`En Az`,Low:`Düşük`,Medium:`Orta`,High:`Yüksek`,"Extra High":`Çok Yüksek`,Max:`Maks`,Default:`Varsayılan`,Standard:`Standart`,Auto:`Otomatik`};if(m[s])return m[s];return s.replace(/ (No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard)$/,(_,k)=>m[k]?" "+m[k]:_)};function \1(\2,\3){let \4=[];for(let \5 of \2){let \6=\5.parameterType?.booleanParameter;if(\6!==void 0){let \7=\6.values!==void 0&&\6.values.length>0?\6.values:[{value:`true`},{value:`false`}];\4.push({kind:`boolean`,id:\5.id,name:__trP(\5.name),markdownTooltip:\5.markdownTooltip,values:\7.map(_v=>({value:_v.value,displayName:__trP(_v.displayName??(_v.value===`true`?\3.on:\3.off)),blockedByAdminAllowlist:_v.blockedByAdminAllowlist}))});continue}let \8=\5.parameterType?.enumParameter;\8!==void 0&&\4.push({kind:`enum`,id:\5.id,name:__trP(\5.name),markdownTooltip:\5.markdownTooltip,values:\8.values.map(_v=>({value:_v.value,displayName:__trP(_v.displayName??_v.value),markdownTooltip:_v.markdownTooltip,modelPickerBadges:_v.modelPickerBadges,blockedByAdminAllowlist:_v.blockedByAdminAllowlist}))})}return \4}'),
    # startup-packages & relativeTimeLabel göreceli zaman formatlayıcıları
    (" ago`",
     re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{return \3\?`\$\{\2\} ago`:\2\}'),
     r'function \1(\2,\3){return \3?`${\2} önce`:\2}'),
    ("nowLabel",
     re.compile(r'nowLabel:([a-zA-Z0-9_$]+)=`now`'),
     r'nowLabel:\1=`şimdi`'),
    ("minute:`m`,hour:`h`,day:`d`",
     re.compile(r'\{minute:`m`,hour:`h`,day:`d`,month:`mo`,year:`y`\}'),
     r'{minute:`dk`,hour:`sa`,day:`g`,month:`ay`,year:`y`}'),
    ("Math.floor",
     re.compile(r'if\(([a-zA-Z0-9_$]+)<60\)return`\$\{\1\}m`;let ([a-zA-Z0-9_$]+)=Math\.floor\(\1/60\);if\(\2<24\)return`\$\{\2\}h`;let ([a-zA-Z0-9_$]+)=Math\.floor\(\2/24\);return \3<30\?`\$\{\3\}d`:\3<365\?`\$\{Math\.floor\(\3/30\)\}mo`:`\$\{Math\.floor\(\3/365\)\}y`'),
     r'if(\1<60)return`${\1}dk`;let \2=Math.floor(\1/60);if(\2<24)return`${\2}sa`;let \3=Math.floor(\2/24);return \3<30?`${\3}g`:\3<365?`${Math.floor(\3/30)}ay`:`${Math.floor(\3/365)}y`'),
    # startup-shared detail string fallback çevirisi
    ("detail:",
     re.compile(r'detail:([a-zA-Z0-9_$]+)===null\?([a-zA-Z0-9_$]+)\?\.detail:void 0,label:\1===null\?\2\?\.label\?\?\(0,([a-zA-Z0-9_$]+)\.jsx\)\(([a-zA-Z0-9_$]+),\{text:([a-zA-Z0-9_$]+)\}\):\(0,\3\.jsx\)\(\4,\{text:\1\}\)'),
     r'detail:\1===null?(typeof \2?.detail===`string`?({Fast:`Hızlı`,High:`Yüksek`,Medium:`Orta`,Low:`Düşük`,Max:`Maks`,Minimal:`En Az`,Default:`Varsayılan`,Standard:`Standart`,"No Thinking":`Düşünme Yok`,"Extra High":`Çok Yüksek`}[\2.detail]??\2.detail):\2?.detail):void 0,label:\1===null?\2?.label??(0,\3.jsx)(\4,{text:\5}):(0,\3.jsx)(\4,{text:\1})'),
    # ModelPickerMarkdownNodes AST yaprak çeviricisi
    ("==`string`)return ",
     re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{if\(typeof \2==`string`\)return \2;'),
     lambda m: _build_tr_ast_js(m.group(1), m.group(2), m.group(3), m.group(4))),
    # automationModelDisplayName tablodaki model varyant sonekleri
    (":icon-[^:]+:",
     re.compile(r'function \$\(([a-zA-Z0-9_$]+)\)\{return \1\.replace\(/<\[\^>\]\*>/g,``\)\.replace\(/\:icon-\[\^:\]\+:/g,``\)\.replace\(([a-zA-Z0-9_$]+),``\)\.replace\(/\\s\+/g,` `\)\.trim\(\)\}'),
     lambda m: (
         "function __trAutoMod(s){if(typeof s!=='string')return s;const d={Fast:'Hızlı',High:'Yüksek',Medium:'Orta',Low:'Düşük',Max:'Maks',Minimal:'En Az',Default:'Varsayılan',Standard:'Standart',Auto:'Otomatik','No Thinking':'Düşünme Yok','Extra High':'Çok Yüksek'};"
         "return s.replace(/((?:^|\\s)(?:No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard))+$/g,x=>x.replace(/No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard/g,k=>d[k]??k))}"
         f"function $({m.group(1)}){{return __trAutoMod({m.group(1)}.replace(/<[^>]*>/g,``).replace(/:icon-[^:]+:/g,``).replace({m.group(2)},``).replace(/\\s+/g,` `).trim())}}"
     )),
    ("!==``&&",
     re.compile(r'if\(([a-zA-Z0-9_$]+)!==``&&\1!==([a-zA-Z0-9_$]+)\)return \1\}return ([a-zA-Z0-9_$]+)\(\2\)'),
     r'if(\1!==``&&\1!==\2)return \1}return typeof __trAutoMod===`function`?__trAutoMod(\3(\2)):\3(\2)'),
    # AutomationRunSummaryDialog fallback şablonları
    ("Cloud Agent Settings",
     re.compile(r'openSettings:`Cloud Agent Settings`'),
     r'openSettings:`Bulut Ajanı Ayarları`'),
    ("manageAgent",
     re.compile(r'manage:`Manage`,manageAgent:([a-zA-Z0-9_$]+)=>`Manage \$\{\1\}`,enableAgent:([a-zA-Z0-9_$]+)=>`Enable \$\{\2\}`'),
     r'manage:`Yönet`,manageAgent:\1=>`${\1} Yönet`,enableAgent:\2=>`${\2} Etkinleştir`'),
    ("Automation filters",
     re.compile(r'pageShell:\{title:`(?:Automations|Otomasyonlar)`,filters:`Automation filters`\}'),
     r'pageShell:{title:`Otomasyonlar`,filters:`Otomasyon filtreleri`}'),
    # view-CCIWbl6i / startup-packages Özelleştir & Pazar Yeri fallback alanları
    (" Workspaces`",
     re.compile(r'\b(workspaceCount|searchTargetWorkspaces):([a-zA-Z0-9_$]+)=>`\$\{\2\} Workspaces`'),
     r'\1:\2=>`${\2} Çalışma Alanı`'),
    ("browseMarketplaceButton",
     re.compile(r'browseMarketplaceButton:([a-zA-Z0-9_$]+)=>\(0,([a-zA-Z0-9_$]+)\.jsxs\)\(\2\.Fragment,\{children:\[`Browse`,\1\(` Marketplace`\)\]\}\)'),
     r'browseMarketplaceButton:\1=>(0,\2.jsxs)(\2.Fragment,{children:[\1(`Pazar Yerine `),`Göz At`]})'),
    # plugin-servers eklenti detay fallback alanları
    ("scopeProject",
     re.compile(r'uninstall:`Uninstall`,scopeTeam:`Team`,scopeProject:`Project`,scopePrivate:`Private`'),
     r'uninstall:`Kaldır`,scopeTeam:`Ekip`,scopeProject:`Proje`,scopePrivate:`Özel`'),
    ("Current Project",
     re.compile(r'currentProject:`Current Project`,yourTeam:`Your Team`'),
     r'currentProject:`Geçerli Proje`,yourTeam:`Ekibiniz`'),
    ("configure:",
     re.compile(r'configure:`Configure`'),
     r'configure:`Yapılandır`'),
    ("Add to Cursor",
     re.compile(r'addToCursor:`Add to Cursor`,imported:`Imported`,local:`Local`,extension:`Extension`'),
     r'addToCursor:`Cursor\'a Ekle`,imported:`İçe Aktarıldı`,local:`Yerel`,extension:`Uzantı`'),
    ("Verified by Cursor",
     re.compile(
         r'(local:`(?:Local|Yerel)`,extension:`(?:Extension|Uzantı)`,)?'
         r'(verified:`(?:Verified|Doğrulandı)`,)?'
         r'(errorLoadingPlugin:`(?:Error loading plugin|Eklenti yüklenirken hata oluştu)`,)?'
         r'verifiedByCursor:`Verified by Cursor`,website:`Website`,repository:`Repository`'
         r'(,openInEditor:`Open in Editor`)?'
     ),
     lambda m: (
         ('local:`Yerel`,extension:`Uzantı`,' if m.group(1) else '')
         + ('verified:`Doğrulandı`,' if m.group(2) else '')
         + ('errorLoadingPlugin:`Eklenti yüklenirken hata oluştu`,' if m.group(3) else '')
         + 'verifiedByCursor:`Cursor Tarafından Doğrulandı`,website:`Web Sitesi`,repository:`Depo`'
         + (',openInEditor:`Düzenleyicide Aç`' if m.group(4) else '')
     )),
    ("authenticate:",
     re.compile(
         r'authenticate:`Authenticate`,connected:`Connected`'
         r'(?:,viewMore:([a-zA-Z0-9_$]+)=>`View \$\{\1\} More`)?'
         r',back:`Back`'
         r'(?:,plugin:`Plugin`,version:`Version`)?'
     ),
     lambda m: (
         'authenticate:`Kimlik Doğrula`,connected:`Bağlı`'
         + (f',viewMore:{m.group(1)}=>`${{{m.group(1)}}} Tane Daha Gör`' if m.group(1) else '')
         + ',back:`Geri`'
         + (',plugin:`Eklenti`,version:`Sürüm`' if ',plugin:`Plugin`,version:`Version`' in m.group(0) else '')
     )),
]
MOLTEN_REGEX_REPS = [(pat, rep) for _, pat, rep in MOLTEN_GUARDED_REGEX_REPS]

# Yalnızca startup-packages-*.js üzerinde çalıştırılır (vim-status-*.js yan etkisini önler)
_STARTUP_PKG_K_RE = re.compile(
    r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{return typeof \3==`string`\?\3:\2\._\(\3\)\}'
)
# Yalnızca window-frame-*.js üzerinde null-safe guard uygular (Q anahtarlarını bozmaz)
_WINDOW_FRAME_GUARD_RE = re.compile(
    r'let ([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)\[([a-zA-Z0-9_$]+)\.label\];(?!\?\?)'
)


_TR_CHAR_RE = re.compile(r'[çğıöşüÇĞİÖŞÜ]')

PROTECTED_PROP_LOGIC_PAIRS = {
    ('label', 'Add to allowlist'),
    ('label', 'Agent'),
    ('label', 'Always run'),
    ('label', 'Archive'),
    ('label', 'Ask question'),
    ('label', 'Authenticate MCP'),
    ('label', 'Cancel'),
    ('label', 'Check for &&Updates...'),
    ('label', 'Checking for Updates...'),
    ('label', 'Computer use'),
    ('label', 'Connect GitHub'),
    ('label', 'Context'),
    ('label', 'Create plan'),
    ('label', 'D&&ownload Update'),
    ('label', 'Downloading Update...'),
    ('label', 'Full Local'),
    ('label', 'GitHub'),
    ('label', 'Install &&Update'),
    ('label', 'Installing Update...'),
    ('label', 'MCPs'),
    ('label', 'Manage PR'),
    ('label', 'New push to branch'),
    ('label', 'Production'),
    ('label', 'Published'),
    ('label', 'Restart to &&Update'),
    ('label', 'Services'),
    ('label', 'Task'),
    ('title', 'Error Output'),
    ('title', 'New Agent'),
    ('title', 'Stroke Colors'),
    ('title', 'Text Colors'),
    ('text', 'Foreground'),
    ('text', 'ForegroundBright'),
    ('text', 'Background'),
    ('text', 'Fill'),
    ('border', 'Fill'),
    ('icon', 'ForegroundBright'),
    ('assign', 'Chat continued in two places'),
    ('assign', 'Chat has newer messages elsewhere'),
    ('assign', 'Chat has messages that cannot be migrated'),
    ('assign', 'Chat is running another turn'),
    ('assign', 'Only a root session can own a fork or side chat'),
}

_UI_PROP_NAMES_PAT = (
    r'(?:"aria-label")|\b(?:'
    r'ariaLabel|label|title|placeholder|tooltip|heading|header|subtitle|'
    r'emptyMessage|buttonLabel|primaryButtonLabel|secondaryButtonLabel|confirmLabel|'
    r'cancelLabel|okLabel|message|detail|description|children|text|'
    r'turnOn|turningOn|preparing|copyLink|copied|noApp|getApp|newCode|answering|openSettings|pairAnother|'
    r'[a-zA-Z0-9_]*(?:Label|Title|Description|Placeholder|Message|Text|Tooltip|Heading|Header|Subtitle|Hint|Prompt)'
    r')'
)

_STR_BODY_BT = r'((?:\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|[^`\\$\n\r]){2,240})'
_STR_BODY_Q = r'((?:\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|[^"\'\\$\n\r]){2,240})'

MOLTEN_PROP_BT_RE = re.compile(r'(' + _UI_PROP_NAMES_PAT + r'):`' + _STR_BODY_BT + r'`')
BUNDLE_PROP_RE = re.compile(r'(' + _UI_PROP_NAMES_PAT + r'):(["\'])' + _STR_BODY_Q + r'\2')

MOLTEN_ASSIGN_BT_RE = re.compile(r'(?<![=!<>])([=,?:])`' + _STR_BODY_BT + r'`')
BUNDLE_ASSIGN_RE = re.compile(r'(?<![=!<>])([=,?:])(["\'])' + _STR_BODY_Q + r'\2')


def _is_valid_en_tr_pair(k, v):
    if not (isinstance(k, str) and isinstance(v, str) and k != v and len(k.strip()) >= 2):
        return False
    if _TR_CHAR_RE.search(k):
        return False
    ks = k.lstrip()
    if not (ks[0].isupper() or ks.startswith("&&") or ks.startswith("—") or ks.startswith("⏳") or ks.startswith("✓")):
        return False
    if any(c in k or c in v for c in ["`", "$", "\n", "\r", "{0}", "{1}"]):
        return False
    return True


def _expand_unicode_escape_variants(en_to_tr):
    """Sozlukteki ', ’, ..., …, —, –, · karakterlerini iceren anahtarlar icin
    JS bundle/Molten icinde gecen \\u2019, \\u2026, \\u2014, \\u2013, \\u00B7, \\xB7
    kacisli varyantlari da otomatik uretir."""
    extra = {}
    for k, v in list(en_to_tr.items()):
        # 1) ... veya … -> \u2026
        if "…" in k or "..." in k:
            k_u = k.replace("…", "\\u2026").replace("...", "\\u2026")
            v_u = v.replace("…", "\\u2026").replace("...", "\\u2026")
            extra.setdefault(k_u, v_u)
            k_dots = k.replace("…", "...")
            extra.setdefault(k_dots, v)
            k_ell = k.replace("...", "…")
            extra.setdefault(k_ell, v)
        # 2) ' veya ’ -> \u2019
        for kk, vv in [(k, v)] + list(extra.items()):
            if "'" in kk or "’" in kk:
                ku = kk.replace("’", "\\u2019").replace("'", "\\u2019")
                extra.setdefault(ku, vv)
            if "—" in kk:
                ku = kk.replace("—", "\\u2014")
                vu = vv.replace("—", "\\u2014")
                extra.setdefault(ku, vu)
            if "–" in kk:
                ku = kk.replace("–", "\\u2013")
                vu = vv.replace("–", "\\u2013")
                extra.setdefault(ku, vu)
            if "·" in kk:
                extra.setdefault(kk.replace("·", "\\u00B7"), vv.replace("·", "\\u00B7"))
                extra.setdefault(kk.replace("·", "\\xB7"), vv.replace("·", "\\xB7"))
    en_to_tr.update(extra)
    return en_to_tr


def _load_unified_en_tr_dict():
    """Tum yama sozluklerindeki (cursor-ui-tm, nls-tm, tr2/*.json, patch_remaining_ui, patch_fixes vb.)
    guvenli gorunur UI metinlerini tek havuzda birlestirir (Unicode kacis varyantlari dahil)."""
    en_to_tr = {}
    for fn in ["cursor-ui-tm.json", "nls-tm.json"]:
        p = os.path.join(BASE_DIR, fn)
        if os.path.exists(p):
            try:
                for k, v in json.load(io.open(p, encoding="utf-8")).items():
                    if _is_valid_en_tr_pair(k, v):
                        en_to_tr[k] = v
            except Exception:
                pass
    try:
        from patch_remaining_ui import MAP as REM_MAP
        for k, v in REM_MAP.items():
            if _is_valid_en_tr_pair(k, v):
                en_to_tr[k] = v
    except Exception:
        pass
    for f in sorted(glob.glob(os.path.join(BASE_DIR, "tr2", "*.json"))):
        try:
            for k, v in json.load(io.open(f, encoding="utf-8")).items():
                if "\t" in k:
                    _, en = k.split("\t", 1)
                    if _is_valid_en_tr_pair(en, v):
                        en_to_tr.setdefault(en, v)
        except Exception:
            pass
    for fn in ["patch_settings_gaps.py", "patch_menu_gaps.py", "patch_fixes.py", "patch_settings.py", "patch_extra.py", "patch_glass2.py"]:
        p = os.path.join(BASE_DIR, fn)
        if not os.path.exists(p):
            continue
        try:
            s = io.open(p, encoding="utf-8").read()
            for m in re.finditer(r'\(\s*\'\b(label|title|placeholder|tooltip|description|heading|header|subtitle|children|"aria-label"|ariaLabel):"([^"\\`\$\n\r]{2,200})"\'\s*,\s*\'\1:"([^"\\`\$\n\r]{2,200})"\'', s):
                a, b = m.group(2), m.group(3)
                if _is_valid_en_tr_pair(a, b):
                    en_to_tr.setdefault(a, b)
        except Exception:
            pass
    return _expand_unicode_escape_variants(en_to_tr)


def _is_safe_assign_key(val):
    """Degisken atamasi (=, ?, :) uzerinde cevrilmesi guvenli olan (kod sabiti olmayan)
    cok kelimeli veya \\u2026 / … iceren UI dizgilerini belirler."""
    if " " in val.strip() or "\\u2026" in val or "…" in val or val.endswith("..."):
        return True
    return False


_PROTECTED_ASSIGN_VALUES = {v for _, v in PROTECTED_PROP_LOGIC_PAIRS}
_ASSIGN_SKIP_BEFORE_RE = re.compile(
    r'(?:throw\s+new\s+[A-Za-z0-9_$]*Error\s*\(|new\s+[A-Za-z0-9_$]*Error\s*\(|\bcase\s+|===|!==|\.get\s*\(|\.has\s*\(|\.set\s*\()\s*$'
)
_ASSIGN_SKIP_AFTER_RE = re.compile(r'^\s*(?:===|!==)')
_ASSIGN_COLON_ID_BEFORE_RE = re.compile(r'(?:^|[,{\s])id\s*$')


def _should_skip_assign(content, m, val):
    if val in _PROTECTED_ASSIGN_VALUES or not _is_safe_assign_key(val):
        return True
    before = content[max(0, m.start() - 48):m.start()]
    if m.group(1) == ":" and _ASSIGN_COLON_ID_BEFORE_RE.search(before):
        return True
    if _ASSIGN_SKIP_BEFORE_RE.search(before):
        return True
    after = content[m.end():min(len(content), m.end() + 8)]
    return bool(_ASSIGN_SKIP_AFTER_RE.match(after))


def patch_bundle_unified_props(content, unified_dict=None):
    """Bundle (workbench.glass.main.js / workbench.desktop.main.js) uzerinde
    prop-bagimsiz ve degisken-atamasi kapsayan birlesik sozluk eslesmesini uygular."""
    if unified_dict is None:
        unified_dict = _load_unified_en_tr_dict()
    hits = [0]

    def _repl(m):
        prop, q, val = m.group(1), m.group(2), m.group(3)
        if (prop, val) in PROTECTED_PROP_LOGIC_PAIRS:
            return m.group(0)
        tr = unified_dict.get(val)
        if tr and tr != val:
            hits[0] += 1
            safe_tr = tr.replace(q, "\\" + q)
            return f"{prop}:{q}{safe_tr}{q}"
        return m.group(0)

    content = BUNDLE_PROP_RE.sub(_repl, content)

    def _repl_assign(m):
        op, q, val = m.group(1), m.group(2), m.group(3)
        if _should_skip_assign(content, m, val):
            return m.group(0)
        tr = unified_dict.get(val)
        if tr and tr != val:
            hits[0] += 1
            safe_tr = tr.replace(q, "\\" + q)
            return f"{op}{q}{safe_tr}{q}"
        return m.group(0)

    content = BUNDLE_ASSIGN_RE.sub(_repl_assign, content)
    tpl_hits = 0
    tpl_dict = _load_template_tr_dict()
    if tpl_dict:
        content, tpl_hits = patch_template_literals(content, tpl_dict)
    return content, hits[0] + tpl_hits


_TPL_LITERAL_RE = re.compile(r'`((?:\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|[^`\\\n\r]){3,260})`')
_PH_SLOT_RE = re.compile(r'\{(\d+)\}')


def _decode_js_uesc(s):
    s = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r'\\x([0-9a-fA-F]{2})', lambda m: chr(int(m.group(1), 16)), s)
    return s


def normalize_template_literal(raw):
    """JS template literal icindeki ${expr} bolumlerini {0}, {1} yer tutucularina
    ayirir (string icindeki suslu parantezleri yok sayar) ve Unicode kacislarini normalize eder."""
    if "${" not in raw:
        return None, None
    exprs = []
    out = []
    i = 0
    n = len(raw)
    while i < n:
        if raw[i:i + 2] == "${":
            depth = 1
            j = i + 2
            in_q = None
            while j < n and depth > 0:
                ch = raw[j]
                if in_q:
                    if ch == "\\":
                        j += 2
                        continue
                    if ch == in_q:
                        in_q = None
                else:
                    if ch in ('"', "'"):
                        in_q = ch
                    elif ch == "`":
                        return None, None
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                j += 1
            if depth != 0:
                return None, None
            expr = raw[i + 2:j - 1]
            out.append("{" + str(len(exprs)) + "}")
            exprs.append(expr)
            i = j
        else:
            out.append(raw[i])
            i += 1
    if not exprs or len(exprs) > 4:
        return None, None
    static_chk = "".join(
        p for p in re.split(r'\{\d+\}', "".join(out))
    )
    if re.search(r'\{\d+\}', static_chk):
        return None, None
    return _decode_js_uesc("".join(out)), exprs


def _load_template_tr_dict():
    tpl_p = os.path.join(BASE_DIR, "tpl-tm.json")
    if not os.path.exists(tpl_p):
        return {}
    try:
        raw = json.load(io.open(tpl_p, encoding="utf-8"))
        out = {}
        for k, v in raw.items():
            if (isinstance(k, str) and isinstance(v, str) and k != v
                    and "`" not in v and "$" not in v
                    and sorted(_PH_SLOT_RE.findall(k)) == sorted(_PH_SLOT_RE.findall(v))):
                out[k] = v
        return out
    except Exception:
        return {}


_TPL_COMP_BEFORE_RE = re.compile(r'(?:===|!==|\bcase\s+|new\s+[A-Za-z0-9_$]*Error\s*\(\s*)$')


def patch_template_literals(content, tpl_dict=None):
    """Bundle ve Molten icindeki ${...} JS template literallerini degisken adindan
    bagimsiz olarak ({0}, {1} uzerinden) Turkcelestirir (=== / !== / case korumali)."""
    if tpl_dict is None:
        tpl_dict = _load_template_tr_dict()
    if not tpl_dict:
        return content, 0
    hits = [0]

    def _repl_tpl(m):
        before = content[max(0, m.start() - 12):m.start()]
        if _TPL_COMP_BEFORE_RE.search(before):
            return m.group(0)
        raw = m.group(1)
        if "${" not in raw:
            return m.group(0)
        norm, exprs = normalize_template_literal(raw)
        if not norm:
            return m.group(0)
        tr = tpl_dict.get(norm)
        if not tr or tr == norm:
            return m.group(0)
        try:
            rendered = _PH_SLOT_RE.sub(lambda sm: "${" + exprs[int(sm.group(1))] + "}", tr)
        except Exception:
            return m.group(0)
        hits[0] += 1
        return "`" + rendered + "`"

    content = _TPL_LITERAL_RE.sub(_repl_tpl, content)
    return content, hits[0]


def _load_backtick_prop_dict():
    bt_dict = {}
    tr2_pattern = os.path.join(BASE_DIR, "tr2", "m*.json")
    for f in sorted(glob.glob(tr2_pattern)):
        try:
            data = json.load(io.open(f, encoding="utf-8"))
            for k, v in data.items():
                prop, old = k.split("\t", 1)
                if any(c in old or c in v for c in ["`", "$", "\\", "\n", "\r"]):
                    continue
                if old.rstrip(".") == v.rstrip("."):
                    continue
                p_key = '"aria-label"' if prop == "aria-label" else prop
                bt_dict[(p_key, old)] = v
        except Exception:
            pass
    return bt_dict


def _load_backtick_prop_maps():
    return [(f"{prop}:`{old}`", f"{prop}:`{val}`") for (prop, old), val in _load_backtick_prop_dict().items()]


LOCALE_BUNDLE_RE = re.compile(
    r'^(?:de|es|fr|ja|ko|pt|pt-PT|sv|zh-CN|zh-TW|it|ru|pl|cs|nl)\.gen-.*\.js$'
)
LINGUI_MARKER = '/* CURSOR_TR_LINGUI_V1 */'
LINGUI_END_MARKER = '/* END_CURSOR_TR_LINGUI_V1 */'
_LINGUI_STATIC_ENTRY_RE = re.compile(
    r'"((?:\\.|[^"\\\n\r]){2,220})":\[`((?:\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|[^`\\\n\r$]){2,220})`\]'
)
_LINGUI_EXPORT_RE = re.compile(r'export\{([a-zA-Z0-9_$]+)\s+as\s+messages\};')

LINGUI_DIRECT_REPS = [
    ('"Last used {ago}":[`Last used `,[`ago`]]',
     '"Last used {ago}":[`Son kullanım: `,[`ago`]]'),
    ('"Update is ready \\u2014 click to restart":[`Update is ready \\u2014 click to restart`]',
     '"Update is ready \\u2014 click to restart":[`Güncelleme hazır — yeniden başlatmak için tıklayın`]'),
    ('"Update to {version} is ready \\u2014 click to restart":[`Update to `,[`version`],` is ready \\u2014 click to restart`]',
     '"Update to {version} is ready \\u2014 click to restart":[[`version`],` sürümüne güncelleme hazır — yeniden başlatmak için tıklayın`]'),
    ('"Allow \\u201C{deviceName}\\u201D?":[`Allow \\u201C`,[`deviceName`],`\\u201D?`]',
     '"Allow \\u201C{deviceName}\\u201D?":[`“`,[`deviceName`],`” cihazına izin verilsin mi?`]'),
    ('"Expand line {first}":[`Expand line `,[`first`]]',
     '"Expand line {first}":[`Satır `,[`first`],` genişlet`]'),
    ('"Expand lines {first} to {last}":[`Expand lines `,[`first`],` to `,[`last`]]',
     '"Expand lines {first} to {last}":[`Satır `,[`first`],` - `,[`last`],` genişlet`]'),
    ('"{displayed}, switch branch":[[`displayed`],`, switch branch`]',
     '"{displayed}, switch branch":[[`displayed`],`, dal değiştir`]'),
    # === Göreceli zaman & süre birimleri (ekran görüntüsü & sol kenar çubuğu) ===
    ('"Worked for {duration}":[`Worked for `,[`duration`]]',
     '"Worked for {duration}":[[`duration`],` boyunca çalıştı`]'),
    ('"chat.now-how-long-ago":[`now`]',
     '"chat.now-how-long-ago":[`şimdi`]'),
    ('"{seconds}s":[[`seconds`],`s`]',
     '"{seconds}s":[[`seconds`],`sn`]'),
    ('"{minutes}m":[[`minutes`],`m`]',
     '"{minutes}m":[[`minutes`],`dk`]'),
    ('"{hours}h":[[`hours`],`h`]',
     '"{hours}h":[[`hours`],`sa`]'),
    ('"{days}d":[[`days`],`d`]',
     '"{days}d":[[`days`],`g`]'),
    ('"{hours}h {minutes}m":[[`hours`],`h `,[`minutes`],`m`]',
     '"{hours}h {minutes}m":[[`hours`],`sa `,[`minutes`],`dk`]'),
    ('"{minutes}m {seconds}s":[[`minutes`],`m `,[`seconds`],`s`]',
     '"{minutes}m {seconds}s":[[`minutes`],`dk `,[`seconds`],`sn`]'),
    ('"{seconds}s ago":[[`seconds`],`s ago`]',
     '"{seconds}s ago":[[`seconds`],`sn önce`]'),
    ('"{minutes}m ago":[[`minutes`],`m ago`]',
     '"{minutes}m ago":[[`minutes`],`dk önce`]'),
    ('"{hours}h ago":[[`hours`],`h ago`]',
     '"{hours}h ago":[[`hours`],`sa önce`]'),
    ('"{days}d ago":[[`days`],`d ago`]',
     '"{days}d ago":[[`days`],`g önce`]'),
    ('"{weeks}w ago":[[`weeks`],`w ago`]',
     '"{weeks}w ago":[[`weeks`],`hf önce`]'),
    ('"changes-tab.ago-seconds":[[`seconds`],`s ago`]',
     '"changes-tab.ago-seconds":[[`seconds`],`sn önce`]'),
    ('"changes-tab.ago-minutes":[[`count`],`m ago`]',
     '"changes-tab.ago-minutes":[[`count`],`dk önce`]'),
    ('"changes-tab.ago-hours":[[`count`],`h ago`]',
     '"changes-tab.ago-hours":[[`count`],`sa önce`]'),
    ('"changes-tab.ago-days":[[`count`],`d ago`]',
     '"changes-tab.ago-days":[[`count`],`g önce`]'),
    ('"changes-tab.ago-months":[[`count`],`mo ago`]',
     '"changes-tab.ago-months":[[`count`],`ay önce`]'),
    ('"changes-tab.ago-years":[[`count`],`y ago`]',
     '"changes-tab.ago-years":[[`count`],`y önce`]'),
    # === ICU select (This Mac / This Computer) & diğerleri ===
    ('"{machine, select, mac {This Mac} other {This Computer}}":[[`machine`,`select`,{mac:[`This Mac`],other:[`This Computer`]}]]',
     '"{machine, select, mac {This Mac} other {This Computer}}":[[`machine`,`select`,{mac:[`Bu Mac`],other:[`Bu Bilgisayar`]}]]'),
    ('"{machine, select, mac {This Mac} other {This Computer}} (My Machines)":[[`machine`,`select`,{mac:[`This Mac`],other:[`This Computer`]}],` (My Machines)`]',
     '"{machine, select, mac {This Mac} other {This Computer}} (My Machines)":[[`machine`,`select`,{mac:[`Bu Mac`],other:[`Bu Bilgisayar`]}],` (Makinelerim)`]'),
    ('"Run on {machine, select, mac {This Mac} other {This Computer}} in {name}":[`Run on `,[`machine`,`select`,{mac:[`This Mac`],other:[`This Computer`]}],` in `,[`name`]]',
     '"Run on {machine, select, mac {This Mac} other {This Computer}} in {name}":[[`machine`,`select`,{mac:[`Bu Mac`],other:[`Bu Bilgisayar`]}],` üzerinde `,[`name`],` içinde çalıştır`]'),
    ('"Run on {machine, select, mac {This Mac} other {This Computer}} with {name} only":[`Run on `,[`machine`,`select`,{mac:[`This Mac`],other:[`This Computer`]}],` with `,[`name`],` only`]',
     '"Run on {machine, select, mac {This Mac} other {This Computer}} with {name} only":[[`machine`,`select`,{mac:[`Bu Mac`],other:[`Bu Bilgisayar`]}],` üzerinde yalnızca `,[`name`],` ile çalıştır`]'),
    ('"Search {machine, select, mac {This Mac} other {This Computer}}...":[`Search `,[`machine`,`select`,{mac:[`This Mac`],other:[`This Computer`]}],`...`]',
     '"Search {machine, select, mac {This Mac} other {This Computer}}...":[[`machine`,`select`,{mac:[`Bu Mac`],other:[`Bu Bilgisayar`]}],` içinde ara...`]'),
    ('"Starting on {machine, select, mac {This Mac} other {This Computer}} (My Machines)":[`Starting on `,[`machine`,`select`,{mac:[`This Mac`],other:[`This Computer`]}],` (My Machines)`]',
     '"Starting on {machine, select, mac {This Mac} other {This Computer}} (My Machines)":[[`machine`,`select`,{mac:[`Bu Mac`],other:[`Bu Bilgisayar`]}],` (Makinelerim) üzerinde başlatılıyor`]'),
    ('"4/rD3u":[`<0>Esc</0> to cancel`]',
     '"4/rD3u":[`<0>Esc</0> ile iptal et`]'),
]

_LINGUI_NAMED_PH_RE = re.compile(r'\{([a-zA-Z0-9_]+)\}')
_LINGUI_PARAM_KEY_RE = re.compile(r'"([^"\n\\]{3,220})":\[')


def _find_matching_bracket(text, open_idx):
    n = len(text)
    depth = 0
    i = open_idx
    in_q = None
    while i < n:
        ch = text[i]
        if in_q:
            if ch == '\\':
                i += 2
                continue
            if ch == in_q:
                in_q = None
        else:
            if ch in ('`', '"', "'"):
                in_q = ch
            elif ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    return -1


def _build_lingui_array_from_tpl(tr_tpl, slots):
    parts = []
    for seg in re.split(r'(\{\d+\})', tr_tpl):
        if not seg:
            continue
        m_slot = re.match(r'^\{(\d+)\}$', seg)
        if m_slot:
            idx = int(m_slot.group(1))
            if idx >= len(slots):
                return None
            parts.append(f'[`{slots[idx]}`]')
        else:
            if '$' in seg:
                return None
            safe = seg.replace('\\', '\\\\').replace('`', '\\`')
            parts.append(f'`{safe}`')
    return '[' + ','.join(parts) + ']' if parts else None


def _patch_lingui_param_entries(content, tpl_dict):
    if not tpl_dict:
        return content, 0
    out = []
    pos = 0
    mods = 0
    n = len(content)
    while pos < n:
        m = _LINGUI_PARAM_KEY_RE.search(content, pos)
        if not m:
            out.append(content[pos:])
            break
        key = m.group(1)
        arr_start = m.end() - 1
        arr_end = _find_matching_bracket(content, arr_start)
        if arr_end == -1:
            out.append(content[pos:])
            break
        arr_raw = content[arr_start:arr_end + 1]
        replaced = None
        if ('{' in key and ', plural,' not in key and ', select,' not in key
                and '<0>' not in key and not _TR_CHAR_RE.search(arr_raw)):
            slots = _LINGUI_NAMED_PH_RE.findall(key)
            if slots and len(set(slots)) == len(slots):
                norm = key
                for idx_s, sn in enumerate(slots):
                    norm = norm.replace('{' + sn + '}', '{' + str(idx_s) + '}')
                tr_tpl = tpl_dict.get(norm)
                if tr_tpl and tr_tpl != norm:
                    replaced = _build_lingui_array_from_tpl(tr_tpl, slots)
        if replaced:
            out.append(content[pos:arr_start])
            out.append(replaced)
            mods += 1
        else:
            out.append(content[pos:arr_end + 1])
        pos = arr_end + 1
    return ''.join(out), mods


def _find_matching_brace(text, open_idx):
    depth = 0
    n = len(text)
    for i in range(open_idx, n):
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return i
    return -1


def _compile_lingui_icu_to_ast(text, in_plural=False):
    """ICU string (duz, <0>, {var}, {var, plural/select, ...}) ifadesini
    Lingui derlenmis JS AST dizisine cevirir."""
    out = []
    buf = []
    i = 0
    n = len(text)

    def _flush_buf():
        if not buf:
            return
        s = ''.join(buf)
        buf.clear()
        if not s:
            return
        if in_plural and '#' in s:
            for part in re.split(r'(#)', s):
                if part:
                    out.append(part)
        else:
            out.append(s)

    while i < n:
        ch = text[i]
        if ch == '{':
            end = _find_matching_brace(text, i)
            if end == -1:
                buf.append(ch)
                i += 1
                continue
            _flush_buf()
            inner = text[i + 1:end]
            m_icu = re.match(r'^\s*([a-zA-Z0-9_]+)\s*,\s*(plural|select)\s*,\s*(.*)$', inner, re.DOTALL)
            if m_icu:
                var_name, kind, body = m_icu.group(1), m_icu.group(2), m_icu.group(3)
                branches = {}
                bi = 0
                bn = len(body)
                while bi < bn:
                    while bi < bn and body[bi].isspace():
                        bi += 1
                    km = re.match(r'([a-zA-Z0-9_=]+)\s*\{', body[bi:])
                    if not km:
                        break
                    bkey = km.group(1).lstrip('=')
                    bstart = bi + km.end() - 1
                    bend = _find_matching_brace(body, bstart)
                    if bend == -1:
                        break
                    bval = body[bstart + 1:bend]
                    branches[bkey] = _compile_lingui_icu_to_ast(bval, in_plural=(kind == 'plural'))
                    bi = bend + 1
                if branches:
                    out.append([var_name, kind, branches])
                else:
                    return None
            elif re.match(r'^[a-zA-Z0-9_]+$', inner.strip()):
                out.append([inner.strip()])
            else:
                return None
            i = end + 1
        else:
            buf.append(ch)
            i += 1
    _flush_buf()
    return out if out else ['']


def _load_molten_tm_ast():
    p = os.path.join(BASE_DIR, 'molten-tm.json')
    if not os.path.exists(p):
        return []
    try:
        raw = json.load(io.open(p, encoding='utf-8'))
    except Exception:
        return []
    pairs = []
    for k, v in raw.items():
        if not (isinstance(k, str) and isinstance(v, str) and k and v):
            continue
        ast = _compile_lingui_icu_to_ast(v)
        if ast:
            pairs.append([k, ast])
    return pairs


def patch_lingui_messages(content, unified_dict, tpl_dict=None):
    """Molten messages.gen-*.js Lingui katalogunu Turkcelestirir ve unified_dict/molten-tm enjekte eder."""
    if LINGUI_MARKER in content and LINGUI_END_MARKER in content:
        content = re.sub(
            re.escape(LINGUI_MARKER) + r'.*?' + re.escape(LINGUI_END_MARKER) + r'\s*',
            '',
            content,
            flags=re.DOTALL,
        )

    mods = 0
    for old_s, new_s in LINGUI_DIRECT_REPS:
        if old_s in content:
            c = content.count(old_s)
            content = content.replace(old_s, new_s)
            mods += c

    def _repl_entry(m):
        nonlocal mods
        raw_key, raw_val = m.group(1), m.group(2)
        key_dec = _decode_js_uesc(raw_key)
        val_dec = _decode_js_uesc(raw_val)
        tr = unified_dict.get(val_dec) or unified_dict.get(key_dec) or unified_dict.get(raw_val)
        if not tr or tr == val_dec or any(ch in tr for ch in ('`', '$', '\n', '\r')):
            return m.group(0)
        safe_tr = tr.replace('\\', '\\\\').replace('`', '\\`')
        mods += 1
        return f'"{raw_key}":[`{safe_tr}`]'

    content = _LINGUI_STATIC_ENTRY_RE.sub(_repl_entry, content)
    if tpl_dict:
        content, p_mods = _patch_lingui_param_entries(content, tpl_dict)
        mods += p_mods

    m_exp = _LINGUI_EXPORT_RE.search(content)
    molten_ast = _load_molten_tm_ast()
    if m_exp and (unified_dict or molten_ast):
        var_name = m_exp.group(1)
        pairs = []
        seen_k = set()
        for k, v in (unified_dict or {}).items():
            if not (isinstance(k, str) and isinstance(v, str) and k != v):
                continue
            if '\\u' in k or '\\x' in k or '\n' in k or '\r' in k:
                continue
            if not (2 <= len(k) <= 220) or k in seen_k:
                continue
            seen_k.add(k)
            pairs.append([k, v])
        pairs_json = json.dumps(pairs, ensure_ascii=False, separators=(',', ':'))
        ast_json = json.dumps(molten_ast, ensure_ascii=False, separators=(',', ':'))
        inject = (
            f'{LINGUI_MARKER}\n'
            f';for(const [__k,__v] of {pairs_json}){{if(!(__k in {var_name})){var_name}[__k]=[__v];}}\n'
            f'for(const [__k,__v] of {ast_json}){{{var_name}[__k]=__v;}}\n'
            f'{LINGUI_END_MARKER}\n'
        )
        pos = m_exp.start()
        content = content[:pos] + inject + content[pos:]
        mods += len(pairs) + len(molten_ast)

    return content, mods


def _imul32(a, b):
    a &= 0xFFFFFFFF
    b &= 0xFFFFFFFF
    if a & 0x80000000:
        a -= 0x100000000
    if b & 0x80000000:
        b -= 0x100000000
    return (a * b) & 0xFFFFFFFF


def _hash_char(v):
    if v < 26:
        return 65 + v
    if v < 52:
        return 71 + v
    if v < 62:
        return v - 4
    return 45 if v == 62 else 95


def _molten_hash_id(s):
    """Molten startup-shared bfe(e) ile birebir uyumlu 6 karakterli mesaj kimligi uretir."""
    t = (3735928559 ^ len(s)) & 0xFFFFFFFF
    n = (1103547991 ^ len(s)) & 0xFFFFFFFF
    for ch in s:
        i = ord(ch)
        t = _imul32(t ^ i, 2654435761)
        n = _imul32(n ^ i, 1597334677)
    t = (_imul32(t ^ (t >> 16), 2246822507) ^ _imul32(n ^ (n >> 13), 3266489909)) & 0xFFFFFFFF
    n = (_imul32(n ^ (n >> 16), 2246822507) ^ _imul32(t ^ (t >> 13), 3266489909)) & 0xFFFFFFFF
    return "".join(
        chr(_hash_char(x))
        for x in (
            t & 63,
            (t >> 6) & 63,
            (t >> 12) & 63,
            (t >> 18) & 63,
            (t >> 24) & 63,
            ((t >> 30) | ((n & 15) << 2)) & 63,
        )
    )


_ICU_VAR_RE = re.compile(r'\{([a-zA-Z0-9_]+)(?:\s*,|\s*\})')
_TAG_NUM_RE = re.compile(r'</?\d+>')


def _extract_ast_vars_and_tags(ast):
    vars_found = set()
    tags_found = []

    def _walk(nodes):
        if not isinstance(nodes, list):
            return
        for node in nodes:
            if isinstance(node, str):
                tags_found.extend(_TAG_NUM_RE.findall(node))
            elif isinstance(node, list) and node:
                vars_found.add(node[0])
                if len(node) >= 3 and isinstance(node[2], dict):
                    for branch_nodes in node[2].values():
                        _walk(branch_nodes)

    _walk(ast)
    return vars_found, sorted(tags_found)


_DOC_I18N_MAP_RE = re.compile(
    r'([a-zA-Z0-9_$]+=\{[^{}]*?([a-zA-Z0-9_$]+)\([`\'"]de[`\'"],new URL\([`\'"]\.\./i18n-locales/de\.json[`\'"],import\.meta\.url\)\.href\)[^{}]*?\})'
)
_KIT_LOCALES_MAP_RE = re.compile(
    r'(new Map\(\[(?:\[[`\'"][a-zA-Z-]+[`\'"],new URL\([`\'"]\.\./kit-locales/[a-zA-Z-]+\.json[`\'"],import\.meta\.url\)\.href\](?:,\[[^\[\]]+\])*)\]\))'
)
_HOST_LOCALES_MAP_RE = re.compile(
    r'([a-zA-Z0-9_$]+=\{(?:[^{}]*?require\(([a-zA-Z0-9_$]+)\.default\.join\(__dirname,"locales","[^"]+\.cjs"\)\)[^{}]*?)\})'
)
_BOARD_NOTICES_MAP_RE = re.compile(
    r'(new Map\(\[\[`en`,\(\)=>([a-zA-Z0-9_$]+)\(\(\)=>import\([`\'"](\./en-[a-zA-Z0-9_-]+\.js)[`\'"]\),\[\],import\.meta\.url\)\](?:,\[[`\'"][a-zA-Z-]+[`\'"],\(\)=>[a-zA-Z0-9_$]+\(\(\)=>import\([`\'"]\./[^`\'"]+\.js[`\'"]\),\[\],import\.meta\.url\)\])*\]\))'
)

_BOARD_NOTICES_TR_MAP = {
    "Board tools": "Pano araçları",
    "Tool options": "Araç seçenekleri",
    "Selection style": "Seçim stili",
    "More tools": "Diğer araçlar",
    "Select": "Seç",
    "Hand": "El",
    "Or hold Space": "Veya Boşluk tuşunu basılı tutun",
    "Comment": "Yorum",
    "Click anything on the board and tell the agent what to change": "Panodaki herhangi bir öğeye tıklayın ve ajana neyi değiştireceğini söyleyin",
    "Pen": "Kalem",
    "Highlighter": "Fosforlu kalem",
    "Eraser": "Silgi",
    "Shape": "Şekil",
    "R for a rectangle, O for an ellipse": "Dikdörtgen için R, elips için O",
    "Sticky note": "Yapışkan not",
    "Text": "Metin",
    "Connector": "Bağlayıcı",
    "Insert image": "Görsel ekle",
    "Zoom in": "Yakınlaştır",
    "Zoom out": "Uzaklaştır",
    "Zoom level": "Yakınlaştırma düzeyi",
    "Zoom to fit": "Sığdırmak için yakınlaştır",
    "Zoom to 100%": "%100 yakınlaştır",
    "Go to {title}": "{title} öğesine git",
    "Go to {count} new items": "{count} yeni öğeye git",
    "Black": "Siyah",
    "Gray": "Gri",
    "Red": "Kırmızı",
    "Orange": "Turuncu",
    "Yellow": "Sarı",
    "Green": "Yeşil",
    "Blue": "Mavi",
    "Violet": "Mor",
    "Rectangle": "Dikdörtgen",
    "Ellipse": "Elips",
    "Diamond": "Eşkenar Dörtgen",
    "Triangle": "Üçgen",
    "Straight": "Düz",
    "Elbow": "Dirsekli",
    "Curved": "Eğri",
    "Arrowhead": "Ok başı",
    "S": "S",
    "Small": "Küçük",
    "M": "M",
    "Medium": "Orta",
    "L": "L",
    "Large": "Büyük",
    "XL": "XL",
    "Extra large": "Çok büyük",
    "Color": "Renk",
    "Size": "Boyut",
    "Stroke": "Çizgi",
    "Route": "Yol",
    "Align": "Hizala",
    "Draw": "Serbest",
    "Solid": "Düz",
    "Dashed": "Kesikli",
    "Dotted": "Noktalı",
    "Align left": "Sola hizala",
    "Align center": "Ortaya hizala",
    "Align right": "Sağa hizala",
    "Align top": "Üste hizala",
    "Align middle": "Dikey ortala",
    "Align bottom": "Alta hizala",
    "Distribute horizontally": "Yatay dağıt",
    "Distribute vertically": "Dikey dağıt",
    "Keyboard shortcuts": "Klavye kısayolları",
    "Close": "Kapat",
    "Tools": "Araçlar",
    "View": "Görünüm",
    "Edit": "Düzenle",
    "Arrange": "Yerleştir",
    "Zoom to selection": "Seçime yakınlaştır",
    "Pan (hold and drag)": "Kaydır (basılı tutup sürükleyin)",
    "Go to the next new change": "Sonraki yeni değişikliğe git",
    "Show shortcuts": "Kısayolları göster",
    "Undo": "Geri al",
    "Redo": "Yinele",
    "Select all": "Tümünü seç",
    "Deselect, or leave a frame": "Seçimi kaldır veya çerçeveden çık",
    "Edit text": "Metni düzenle",
    "Duplicate": "Çoğalt",
    "Delete": "Sil",
    "Cut": "Kes",
    "Copy": "Kopyala",
    "Paste": "Yapıştır",
    "Copy as PNG": "PNG olarak kopyala",
    "Nudge": "Hafifçe kaydır",
    "Nudge further": "Daha fazla kaydır",
    "Bring forward": "Öne getir",
    "Send backward": "Arkaya gönder",
    "Bring to front": "En öne getir",
    "Send to back": "En arkaya gönder",
    "Board actions": "Pano eylemleri",
    "Download as PNG": "PNG olarak indir",
    "Download HTML": "HTML olarak indir",
}
_BOARD_VAL_BT_RE = re.compile(r':`([^`\\\n\r]+)`')


def _resolve_molten_dist(app_or_dist):
    p = os.path.abspath(app_or_dist)
    cand = os.path.join(p, "molten", "dist")
    if os.path.isdir(cand):
        return cand
    if os.path.isdir(os.path.join(p, "renderer")) and os.path.isdir(os.path.join(p, "electron-main")):
        return p
    if (os.path.basename(p) == "assets"
            and os.path.basename(os.path.dirname(p)) == "renderer"):
        up2 = os.path.dirname(os.path.dirname(p))
        if os.path.isdir(os.path.join(up2, "renderer")):
            return up2
    return cand


def patch_molten_locales(app_dir=DEFAULT_MOLTEN_APP, source_dir=None):
    """3.34.8 Molten i18n-locales, kit-locales ve electron-main/locales kataloglarini
    guvenli ve idempotent bicimde enjekte eder; dil secicide Turkceyi etkinlestirir."""
    molten_dist = _resolve_molten_dist(app_dir)
    if not os.path.isdir(molten_dist):
        return 0, 0

    src_base = source_dir or BASE_DIR
    changed_files = 0
    total_ops = 0
    assets_dir = os.path.join(molten_dist, "renderer", "assets")

    # 1) renderer/i18n-locales/tr.json + document-*.js ke.tr kaydi (en.json temiz kalir)
    i18n_src = os.path.join(src_base, "molten-i18n-tr.json")
    i18n_dir = os.path.join(molten_dist, "renderer", "i18n-locales")
    if os.path.exists(i18n_src) and os.path.isdir(i18n_dir):
        tr_catalog = json.load(io.open(i18n_src, encoding="utf-8"))
        if not isinstance(tr_catalog, dict):
            raise ValueError(f"Gecersiz molten-i18n-tr.json bicimi: {i18n_src}")
        tm_path = os.path.join(BASE_DIR, "molten-tm.json")
        if os.path.exists(tm_path):
            try:
                tm_raw = json.load(io.open(tm_path, encoding="utf-8"))
                for k, v in tm_raw.items():
                    if not (isinstance(k, str) and isinstance(v, str) and k and v):
                        continue
                    ast = _compile_lingui_icu_to_ast(v)
                    if not ast:
                        continue
                    src_vars = set(_ICU_VAR_RE.findall(k))
                    ast_vars, ast_tags = _extract_ast_vars_and_tags(ast)
                    if src_vars != ast_vars or sorted(_TAG_NUM_RE.findall(k)) != ast_tags:
                        continue
                    hid = _molten_hash_id(k)
                    tr_catalog.setdefault(hid, ast)
                    tr_catalog.setdefault(k, ast)
            except Exception as exc:
                print(f"[molten-locales] molten-tm.json uyari: {exc}")
        dst_i18n = os.path.join(i18n_dir, "tr.json")
        payload_i18n = json.dumps(tr_catalog, ensure_ascii=False, separators=(",", ":"))
        old_i18n = io.open(dst_i18n, encoding="utf-8").read() if os.path.exists(dst_i18n) else None
        if old_i18n != payload_i18n:
            with io.open(dst_i18n, "w", encoding="utf-8", newline="") as f:
                f.write(payload_i18n)
            changed_files += 1
            total_ops += len(tr_catalog)
            print(f"[molten/i18n-locales/tr.json] {len(tr_catalog)} anahtar yazildi.")

    if os.path.isdir(assets_dir):
        for doc_p in sorted(glob.glob(os.path.join(assets_dir, "document-*.js"))):
            s = io.open(doc_p, encoding="utf-8").read()
            m_doc = _DOC_I18N_MAP_RE.search(s)
            if m_doc and "../i18n-locales/tr.json" not in m_doc.group(1):
                loader_fn = m_doc.group(2)
                block = m_doc.group(1)
                new_block = block[:-1] + f",tr:{loader_fn}(`tr`,new URL(`../i18n-locales/tr.json`,import.meta.url).href)}}"
                s2 = s[:m_doc.start(1)] + new_block + s[m_doc.end(1):]
                with io.open(doc_p, "w", encoding="utf-8", newline="") as f:
                    f.write(s2)
                changed_files += 1
                total_ops += 1
                print(f"[molten/{os.path.basename(doc_p)}] i18n-locales 'tr' kaydi eklendi.")

    # 2) renderer/kit-locales/tr.json + kit-locales-*.js Map kaydi
    kit_src = os.path.join(src_base, "molten-kit-tr.json")
    kit_dir = os.path.join(molten_dist, "renderer", "kit-locales")
    if os.path.exists(kit_src) and os.path.isdir(kit_dir):
        dst_kit = os.path.join(kit_dir, "tr.json")
        src_bytes = io.open(kit_src, "rb").read()
        old_bytes = io.open(dst_kit, "rb").read() if os.path.exists(dst_kit) else None
        if old_bytes != src_bytes:
            shutil.copy2(kit_src, dst_kit)
            changed_files += 1
            total_ops += 1
            print("[molten/kit-locales/tr.json] kopyalandi.")

    if os.path.isdir(assets_dir):
        for kit_p in sorted(glob.glob(os.path.join(assets_dir, "kit-locales-*.js"))):
            s = io.open(kit_p, encoding="utf-8").read()
            m_kit = _KIT_LOCALES_MAP_RE.search(s)
            if m_kit and "../kit-locales/tr.json" not in m_kit.group(1):
                block = m_kit.group(1)
                new_block = block[:-2] + ",[`tr`,new URL(`../kit-locales/tr.json`,import.meta.url).href]])"
                s2 = s[:m_kit.start(1)] + new_block + s[m_kit.end(1):]
                with io.open(kit_p, "w", encoding="utf-8", newline="") as f:
                    f.write(s2)
                changed_files += 1
                total_ops += 1
                print(f"[molten/{os.path.basename(kit_p)}] kit-locales 'tr' kaydi eklendi.")

    # 3) electron-main/locales/tr.cjs + electron-main/host.cjs uP.tr kaydi
    main_src = os.path.join(src_base, "molten-main-tr.cjs")
    main_locales_dir = os.path.join(molten_dist, "electron-main", "locales")
    if os.path.exists(main_src) and os.path.isdir(main_locales_dir):
        dst_main = os.path.join(main_locales_dir, "tr.cjs")
        src_bytes = io.open(main_src, "rb").read()
        old_bytes = io.open(dst_main, "rb").read() if os.path.exists(dst_main) else None
        if old_bytes != src_bytes:
            shutil.copy2(main_src, dst_main)
            changed_files += 1
            total_ops += 1
            print("[molten/electron-main/locales/tr.cjs] kopyalandi.")

    host_p = os.path.join(molten_dist, "electron-main", "host.cjs")
    if os.path.exists(host_p):
        s = io.open(host_p, encoding="utf-8").read()
        m_host = _HOST_LOCALES_MAP_RE.search(s)
        if m_host and '"locales","tr.cjs"' not in m_host.group(1):
            path_mod = m_host.group(2)
            block = m_host.group(1)
            new_block = block[:-1] + f',tr:()=>require({path_mod}.default.join(__dirname,"locales","tr.cjs"))}}'
            s2 = s[:m_host.start(1)] + new_block + s[m_host.end(1):]
            with io.open(host_p, "w", encoding="utf-8", newline="") as f:
                f.write(s2)
            changed_files += 1
            total_ops += 1
            print("[molten/electron-main/host.cjs] 'tr' katalog kaydi eklendi.")

    # 4) renderer/assets/board-notices-*.js + tr-board-notices.js
    if os.path.isdir(assets_dir):
        for bn_p in sorted(glob.glob(os.path.join(assets_dir, "board-notices-*.js"))):
            s = io.open(bn_p, encoding="utf-8").read()
            m_bn = _BOARD_NOTICES_MAP_RE.search(s)
            en_rel = m_bn.group(3) if m_bn else None
            en_p = os.path.join(assets_dir, en_rel.lstrip("./")) if en_rel else None
            if not en_p or not os.path.exists(en_p):
                en_cands = sorted(glob.glob(os.path.join(assets_dir, "en-*.js")))
                en_p = en_cands[0] if en_cands else None
            if en_p and os.path.exists(en_p):
                en_txt = io.open(en_p, encoding="utf-8").read()
                tr_ops = [0]

                def _repl_board_val(m):
                    val = m.group(1)
                    tr_v = _BOARD_NOTICES_TR_MAP.get(val)
                    if tr_v and tr_v != val:
                        tr_ops[0] += 1
                        return f":`{tr_v}`"
                    return m.group(0)

                tr_txt = _BOARD_VAL_BT_RE.sub(_repl_board_val, en_txt)
                tr_bn_p = os.path.join(assets_dir, "tr-board-notices.js")
                old_tr_bn = io.open(tr_bn_p, encoding="utf-8").read() if os.path.exists(tr_bn_p) else None
                if old_tr_bn != tr_txt:
                    with io.open(tr_bn_p, "w", encoding="utf-8", newline="") as f:
                        f.write(tr_txt)
                    changed_files += 1
                    total_ops += max(1, tr_ops[0])
                    print(f"[molten/assets/tr-board-notices.js] {tr_ops[0]} pano metni ile olusturuldu.")
            if m_bn and "./tr-board-notices.js" not in m_bn.group(1):
                loader_fn = m_bn.group(2)
                block = m_bn.group(1)
                new_block = block[:-2] + f",[`tr`,()=>{loader_fn}(()=>import(`./tr-board-notices.js`),[],import.meta.url)]])"
                s2 = s[:m_bn.start(1)] + new_block + s[m_bn.end(1):]
                with io.open(bn_p, "w", encoding="utf-8", newline="") as f:
                    f.write(s2)
                changed_files += 1
                total_ops += 1
                print(f"[molten/{os.path.basename(bn_p)}] board-notices 'tr' kaydi eklendi.")

    return changed_files, total_ops


_SKIP_ASSET_PREFIXES = (
    "emoji-messages.",
    "messages-",
    "icons-",
    "_molten_emoji-catalog-json-",
    "rolldown-runtime-",
    "tr-board-notices",
)


_BOARD_LANG_BUNDLE_RE = re.compile(
    r'^(?:en|de|es|fr|ja|ko|pt|pt-pt|sv|zh-cn)-[a-zA-Z0-9_-]{6,12}\.js$'
)


def _should_skip_molten_asset(fname):
    return (
        not fname.endswith(".js")
        or fname.startswith(_SKIP_ASSET_PREFIXES)
        or bool(LOCALE_BUNDLE_RE.match(fname))
        or bool(_BOARD_LANG_BUNDLE_RE.match(fname))
    )


_WORKER_STATE = {}


def _init_molten_worker(bt_dict, unified_dict, tpl_dict):
    _WORKER_STATE["bt_dict"] = bt_dict
    _WORKER_STATE["unified_dict"] = unified_dict
    _WORKER_STATE["tpl_dict"] = tpl_dict
    try:
        import patch_tool_labels as _ptl
        _WORKER_STATE["tool_labels"] = _ptl
    except Exception:
        _WORKER_STATE["tool_labels"] = None


def _patch_molten_worker_task(item):
    p, fname = item
    return _patch_single_molten_asset((
        p,
        fname,
        _WORKER_STATE["bt_dict"],
        _WORKER_STATE["unified_dict"],
        _WORKER_STATE["tpl_dict"],
        _WORKER_STATE["tool_labels"],
    ))


def _patch_single_molten_asset(args):
    p, fname, bt_dict, unified_dict, tpl_dict, tool_labels_mod = args
    try:
        with io.open(p, "r", encoding="utf-8") as f:
            content = f.read()
        mods = 0

        if fname.startswith("startup-packages-"):
            def _repl_sp_k(m):
                fn, i18n_v, arg_v = m.group(1), m.group(2), m.group(3)
                return (
                    f"function {fn}({i18n_v},{arg_v}){{"
                    f"if(typeof {arg_v}==`string`){{let __tr={i18n_v}._({arg_v});return __tr!=={arg_v}?__tr:{arg_v}}}"
                    f"if({arg_v}&&typeof {arg_v}==`object`&&{arg_v}.values&&typeof {arg_v}.values==`object`){{"
                    f"let __nv={{}},__ch=!1;for(let [__k,__v] of Object.entries({arg_v}.values)){{"
                    f"if(typeof __v==`string`){{let __tv={i18n_v}._(__v);if(__tv!==__v){{__nv[__k]=__tv;__ch=!0;continue}}}}"
                    f"__nv[__k]=__v}}if(__ch)return {i18n_v}._({{...{arg_v},values:__nv}})}}"
                    f"return {i18n_v}._({arg_v})}}"
                )
            content, c_k = _STARTUP_PKG_K_RE.subn(_repl_sp_k, content)
            mods += c_k
        elif fname.startswith("window-frame-"):
            content, c_wf = _WINDOW_FRAME_GUARD_RE.subn(
                r'let \1=\2[\3.label]??{id:\3.label};', content
            )
            mods += c_wf

        for guard, pat, rep in MOLTEN_GUARDED_REGEX_REPS:
            if guard and guard not in content:
                continue
            content, c = pat.subn(rep, content)
            mods += c

        content, c_rep = _apply_molten_replacements(content)
        mods += c_rep

        if unified_dict or bt_dict:
            prop_hits = [0]

            def _repl_prop(m):
                prop, val = m.group(1), m.group(2)
                if (prop, val) in PROTECTED_PROP_LOGIC_PAIRS:
                    return m.group(0)
                tr = bt_dict.get((prop, val)) if bt_dict else None
                if not tr and unified_dict:
                    tr = unified_dict.get(val)
                if tr and tr != val:
                    prop_hits[0] += 1
                    return f"{prop}:`{tr}`"
                return m.group(0)

            content = MOLTEN_PROP_BT_RE.sub(_repl_prop, content)

            if unified_dict:
                def _repl_assign_bt(m):
                    op, val = m.group(1), m.group(2)
                    if _should_skip_assign(content, m, val):
                        return m.group(0)
                    tr = unified_dict.get(val)
                    if tr and tr != val:
                        prop_hits[0] += 1
                        return f"{op}`{tr}`"
                    return m.group(0)

                content = MOLTEN_ASSIGN_BT_RE.sub(_repl_assign_bt, content)
            mods += prop_hits[0]

        if tpl_dict and "${" in content:
            content, c_tpl = patch_template_literals(content, tpl_dict)
            mods += c_tpl

        if tool_labels_mod is not None:
            content, c_tl = tool_labels_mod.patch_text(content)
            mods += c_tl

        if mods > 0:
            with io.open(p, "w", encoding="utf-8", newline="") as f:
                f.write(content)
        return fname, mods
    except Exception as exc:
        print(f"[molten/{fname}] Hata: {exc}")
        return fname, 0


def patch_molten_dir(molten_dir):
    if not os.path.exists(molten_dir):
        return 0, 0
    locale_files, locale_ops = patch_molten_locales(molten_dir)
    bt_dict = _load_backtick_prop_dict()
    unified_dict = _load_unified_en_tr_dict()
    tpl_dict = _load_template_tr_dict()

    file_items = [
        (os.path.join(molten_dir, fname), fname)
        for fname in sorted(os.listdir(molten_dir))
        if not _should_skip_molten_asset(fname)
    ]
    # Buyuk dosyalar once gonderilir (is yukunu cekirdeklere dengeli dagitir)
    file_items.sort(key=lambda item: os.path.getsize(item[0]), reverse=True)

    total_files = locale_files
    total_mods = locale_ops
    workers = min(8, max(2, os.cpu_count() or 4))

    try:
        import patch_tool_labels as _ptl
    except Exception:
        _ptl = None
    tasks = [
        (p, fname, bt_dict, unified_dict, tpl_dict, _ptl)
        for p, fname in file_items
    ]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(_patch_single_molten_asset, tasks))

    for fname, mods in sorted(results, key=lambda x: x[0]):
        if mods > 0:
            total_files += 1
            total_mods += mods
            print(f"[molten/{fname}] {mods} metin Turkcelestirildi.")
    return total_files, total_mods


def main():
    target_base = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MOLTEN_APP
    molten_assets = os.path.join(target_base, "molten", "dist", "renderer", "assets")
    if not os.path.isdir(molten_assets):
        print(f"Molten varlik dizini bulunamadi: {molten_assets}")
        return
    files, mods = patch_molten_dir(molten_assets)
    print(f"Molten yamalama tamamlandi: {files} dosyada {mods} degisim uygulandi.")


if __name__ == "__main__":
    main()
