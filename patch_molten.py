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
    ('`Discard`', '`Vazgeç`'),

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
    ('`Board`', '`Pano`'),
    ('`List`', '`Liste`'),
    ('`Library`', '`Kitaplık`'),
    ('`Invite teammates to this project`', '`Takım arkadaşlarını bu projeye davet et`'),
    ('`Invite teammates`', '`Takım arkadaşlarını davet et`'),
    ('`Owner`', '`Sahip`'),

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

    ("`Approve`", "`Onayla`"),
    ("`Approved`", "`Onaylandı`"),
    ("`Approve MCP tool`", "`MCP aracını onayla`"),
    ("`Approve file deletion`", "`Dosya silmeyi onayla`"),
    ("`Approve file edit`", "`Dosya düzenlemeyi onayla`"),
    ("`Approve pending action`", "`Bekleyen eylemi onayla`"),
    ("`Approve terminal command`", "`Terminal komutunu onayla`"),
    ("`Allow all`", "`Tümüne izin ver`"),
    ("`Allow`", "`İzin Ver`"),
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

    # === Molten Update Menü Enum Key Koruması & Onarımı (window-frame G[t.label] -> .id TypeError önlemi) ===
    ('label:`Güncellemeleri &&Denetle...`,enabled:!0', 'label:`Check for &&Updates...`,enabled:!0'),
    ('label:`Güncelleştirmeler Denetleniyor…`,enabled:!1', 'label:`Checking for Updates...`,enabled:!1'),
    ('label:`Güncellemeyi &&İndir`,enabled:!0', 'label:`D&&ownload Update`,enabled:!0'),
    ('label:`Güncelleştirme İndiriliyor…`,enabled:!1', 'label:`Downloading Update...`,enabled:!1'),
    ('label:`Güncelleştirme Yükleniyor…`,enabled:!1', 'label:`Installing Update...`,enabled:!1'),
    ('e.downloaded===!0?`Güncellemeyi &&Yükle`:`Güncellemek için &&Yeniden Başlat`', 'e.downloaded===!0?`Install &&Update`:`Restart to &&Update`'),
    ('let n=G[t.label];', 'let n=G[t.label]??{id:t.label};'),

    # === Molten Sohbet Turu Eylemleri & Çalışma Grubu (startup-packages) ===
    ('workedFor:e=>`Worked for ${e}`,reply:`Reply`', 'workedFor:e=>`${e} boyunca çalıştı`,reply:`Yanıtla`'),
    ('thumbsUp:`Thumbs up`,thumbsDown:`Thumbs down`', 'thumbsUp:`Beğen`,thumbsDown:`Beğenme`'),
    ('copiedExclaim:`Copied!`', 'copiedExclaim:`Kopyalandı!`'),
    ('forkingChat:`Forking chat`', 'forkingChat:`Sohbet çatallanıyor`'),
    ('workGroup:{working:`Working`,worked:`Worked`,initializedProject:`Initialized project`', 'workGroup:{working:`Çalışıyor`,worked:`Çalıştı`,initializedProject:`Proje başlatıldı`'),
    ('forDuration:e=>`${e} boyunca`', 'forDuration:e=>`· ${e}`'),
    ('forDuration:e=>`for ${e}`', 'forDuration:e=>`· ${e}`'),

    # === Otomasyonlar & Özelleştir Fallback Nesneleri (AutomationRunSummaryDialog / view-z0Iyaxw0 / startup-packages) ===
    ('getStartedBanner:{title:`Ship better code, faster`,cta:`Başlayın`,dismiss:`Dismiss`',
     'getStartedBanner:{title:`Daha iyi kodu daha hızlı teslim edin`,cta:`Başlayın`,dismiss:`Kapat`'),
    ('emptyDescription:`Run agents on a schedule or automatically in response to events. Billed at plan rates.`,nameColumn:`Automations`,createButton:`Yeni Otomasyon`,noResults:`No Results Found`,loadingAutomations:`Otomasyonlar Yükleniyor`,model:`Model`,createdBy:`Created By`,status:`Status`,tools:`Tools`,active:`Active`,inactive:`Inactive`,untitled:`Untitled`,editDetails:`Ayrıntıları Düzenle`,duplicate:`Duplicate`',
     'emptyDescription:`Ajanları belirli bir takvime göre veya olaylara yanıt olarak otomatik çalıştırın. Plan tarifesinden faturalandırılır.`,nameColumn:`Otomasyonlar`,createButton:`Yeni Otomasyon`,noResults:`Sonuç Bulunamadı`,loadingAutomations:`Otomasyonlar Yükleniyor`,model:`Model`,createdBy:`Oluşturan`,status:`Durum`,tools:`Araçlar`,active:`Etkin`,inactive:`Devre Dışı`,untitled:`Adsız`,editDetails:`Ayrıntıları Düzenle`,duplicate:`Çoğalt`'),
    ('searchEverything:`Search Plugins, Skills, MCPs...`',
     'searchEverything:`Eklenti, Beceri ve MCP\'lerde ara...`'),
    ('searchTargetUser:`User`,searchTargetTeam:`Team`,searchTargetWorkspace:`Workspace`',
     'searchTargetUser:`Kullanıcı`,searchTargetTeam:`Ekip`,searchTargetWorkspace:`Çalışma Alanı`'),
    ('manage:`Manage`,browseMarketplace:`Marketplace\'e Göz At`',
     'manage:`Yönet`,browseMarketplace:`Pazar Yerine Göz At`'),
    ('customize:`Customize`,marketplace:`Marketplace`',
     'customize:`Özelleştir`,marketplace:`Pazar Yeri`'),
    ('discover:`Discover`', 'discover:`Keşfet`'),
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
]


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


MOLTEN_REGEX_REPS = [
    # Mikrofon aygıt etiketleri: "Default - ..." -> "Varsayılan - ...", "Communications - ..." -> "İletişim - ..."
    (re.compile(r'label:([a-zA-Z0-9_$]+)\.label\|\|`Microphone \$\{([a-zA-Z0-9_$]+)\+1\}`'),
     r'label:(\1.label?\1.label.replace(/^Default - /,"Varsayılan - ").replace(/^Communications - /,"İletişim - "):`Mikrofon ${\2+1}`)'),
    # Depo seçici alt menü arama kutuları
    (re.compile(r'placeholder:`Search \$\{([a-zA-Z0-9_$]+)\}\.\.\.`'),
     r'placeholder:`Bu Bilgisayarda ara...`'),
    (re.compile(r'`Search \$\{([a-zA-Z0-9_$]+)\.plural\}\.\.\.`'),
     r'`${\1.plural} içinde ara...`'),
    # Proje başlığı alt açıklaması: "Tracks the decisions, agent work, and follow-through needed to move X forward."
    (re.compile(r'`Tracks the decisions, agent work, and follow-through needed to move \$\{([a-zA-Z0-9_$]+)\} forward\.`'),
     r'`${\1} projesini ileriye taşımak için gereken kararları, ajan çalışmalarını ve takipleri izler.`'),
    # Tarih ayracı: "Today ${...}" -> "Bugün ${...}"
    (re.compile(r'\?`Today \$\{([a-zA-Z0-9_$]+)\}`:'),
     r'?`Bugün ${\1}`:'),
    # Klasör ekleme: "Add folder on ${...}" -> "${...} üzerinde klasör ekle"
    (re.compile(r'l=`Add folder on \$\{([a-zA-Z0-9_$]+)\}`'),
     r'l=`${\1} üzerinde klasör ekle`'),
    (re.compile(r'`Add folder on \$\{([a-zA-Z0-9_$]+)\}`'),
     r'`${\1} üzerinde klasör ekle`'),
    # Yeni Ajan Şablonları: "New Agent in ${...}" -> "${...} içinde Yeni Ajan"
    (re.compile(r'content:`New Agent in \$\{([a-zA-Z0-9_$]+)\.label\}`'),
     r'content:`${\1.label} içinde Yeni Ajan`'),
    (re.compile(r'content:`New Agent in \$\{([a-zA-Z0-9_$]+)\}`'),
     r'content:`${\1} içinde Yeni Ajan`'),
    (re.compile(r':`New Agent in \$\{([a-zA-Z0-9_$]+)\}`'),
     r':`${\1} içinde Yeni Ajan`'),
    # Eklenti Yönetimi "Done" / "Edit" butonu: children:l?`Done`:`Edit` -> children:l?`Bitti`:`Düzenle`
    (re.compile(r'children:([a-zA-Z0-9_$]+)\?`Done`:`Edit`'),
     r'children:\1?`Bitti`:`Düzenle`'),
    (re.compile(r'children:([a-zA-Z0-9_$]+)\?"Done":"Edit"'),
     r'children:\1?"Bitti":"Düzenle"'),
    # Uzak makine arama eşleşmesi
    (re.compile(r'`No remote machines match "\$\{([a-zA-Z0-9_$]+)\}"\.`'),
     r'`"${\1}" ile eşleşen uzak makine yok.`'),
    (re.compile(r'`No remote machines match \u201C\$\{([a-zA-Z0-9_$]+)\}\u201D\.`'),
     '`“${\\1}” ile eşleşen uzak makine yok.`'),
    # Kullanım yüzdesi: children:[x,`% used`] -> children:[`%`,x,` kullanıldı`]
    (re.compile(r'children:\[([^\]\[]+?),`% used`\]'),
     r'children:[`%`,\1,` kullanıldı`]'),
    # Guncelleme butonu minifier-bagimsiz ve kismi-yama uyumlu kurallar
    (re.compile(r'([a-zA-Z0-9_$]+)=`Update`,([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)\.switchesApp\?'),
     r'\1=`Güncelle`,\2=\3.switchesApp?'),
    (re.compile(r'if\(([a-zA-Z0-9_$]+)\)\{([a-zA-Z0-9_$]+)=`Updating`,([a-zA-Z0-9_$]+)='),
     r'if(\1){\2=`Güncelleniyor`,\3='),
    (re.compile(r'else if\(([a-zA-Z0-9_$]+)\)\{([a-zA-Z0-9_$]+)=`Installing`,([a-zA-Z0-9_$]+)='),
     r'else if(\1){\2=`Yükleniyor`,\3='),
    (re.compile(r'([a-zA-Z0-9_$]+)\.switchesApp\?`Update: restart \$\{([a-zA-Z0-9_$]+)\}`:`Update: restart \$\{\2\} to install`'),
     r'\1.switchesApp?`Güncelle: ${\2} uygulamasını yeniden başlatın`:`Güncelle: yüklemek için ${\2} uygulamasını yeniden başlatın`'),
    (re.compile(r'`Updating: \$\{([a-zA-Z0-9_$]+)\} restarts when the update is ready`'),
     r'`Güncelleniyor: güncelleme hazır olduğunda ${\1} yeniden başlatılır`'),
    (re.compile(r'([a-zA-Z0-9_$]+)\.switchesApp\?`Restarting \$\{([a-zA-Z0-9_$]+)\}`:`Installing update`'),
     r'\1.switchesApp?`${\2} yeniden başlatılıyor`:`Güncelleme yükleniyor`'),
    (re.compile(r'`Restarting \$\{([a-zA-Z0-9_$]+)\}`'),
     r'`${\1} yeniden başlatılıyor`'),
    (re.compile(r'return\s*`Restart to update`'),
     r'return`Yeniden başlatarak güncelle`'),
    # Ayarlar duzeyi listesi minifier-bagimsiz kural
    (re.compile(r'\[\{value:`low`,label:`Low`\},\{value:`medium`,label:`Medium`\},\{value:`high`,label:`High`\}\]'),
     r'[{value:`low`,label:`Düşük`},{value:`medium`,label:`Orta`},{value:`high`,label:`Yüksek`}]'),
    # Sol alt ayarlar dugmesi (fe=`Settings`)
    (re.compile(r'([a-zA-Z0-9_$]+)=`Settings`,([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)\?`Close \$\{\1\}`:\1'),
     r'\1=`Ayarlar`,\2=\3?`Ayarları Kapat`:\1'),
    # Çalışan Modeli Özeti: children:[`New workers use `,v,w]
    (re.compile(r'children:\[`New workers use `,([^\]\[]+)\]'),
     r'children:[`Yeni çalışanlar `,\1,` kullanır`]'),
    # Kısa süre formatlayıcı TB(e) (startup-packages)
    (re.compile(r'if\(([a-zA-Z0-9_$]+)<1e3\)return`1s`;if\(([a-zA-Z0-9_$]+)<60\)return`\$\{\2\}s`;if\(\2>=3600\)\{let ([a-zA-Z0-9_$]+)=Math\.floor\(\2/3600\),([a-zA-Z0-9_$]+)=Math\.floor\(\2%3600/60\);return \4>0\?`\$\{\3\}h \$\{\4\}m`:`\$\{\3\}h`\}let ([a-zA-Z0-9_$]+)=Math\.floor\(\2/60\),([a-zA-Z0-9_$]+)=\2%60;return \6>0\?`\$\{\5\}m \$\{\6\}s`:`\$\{\5\}m`'),
     r'if(\1<1e3)return`1sn`;if(\2<60)return`${\2}sn`;if(\2>=3600){let \3=Math.floor(\2/3600),\4=Math.floor(\2%3600/60);return \4>0?`${\3}sa ${\4}dk`:`${\3}sa`}let \5=Math.floor(\2/60),\6=\2%60;return \6>0?`${\5}dk ${\6}sn`:`${\5}dk`'),
    # Model parametresi özet etiketi aZ(...) (startup-shared: High/Medium/No Thinking/Fast)
    (re.compile(r'return ([a-zA-Z0-9_$]+)\?\.displayName!==void 0&&\1\.displayName\.trim\(\)!==``\?\1\.displayName:([a-zA-Z0-9_$]+)===`true`\?([a-zA-Z0-9_$]+)\.name:\2\b(?!;)'),
     r'let __trM={Context:`Bağlam`,Effort:`Düşünme Düzeyi`,Fast:`Hızlı`,Reasoning:`Muhakeme`,Speed:`Hız`,"No Thinking":`Düşünme Yok`,None:`Yok`,Minimal:`En Az`,Low:`Düşük`,Medium:`Orta`,High:`Yüksek`,"Extra High":`Çok Yüksek`,Max:`Maks`,Default:`Varsayılan`,Standard:`Standart`},__trV=\1?.displayName!==void 0&&\1.displayName.trim()!==``?\1.displayName:\2===`true`?\3.name:\2;return __trM[__trV]??__trV'),
    # ModelPicker parametre ad/değer çevirisi (fn dropdownları; model adı & tooltip ModelPickerMarkdownNodes AST katmanında çevrilir)
    (re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{let ([a-zA-Z0-9_$]+)=\[\];for\(let ([a-zA-Z0-9_$]+) of \2\)\{let ([a-zA-Z0-9_$]+)=\5\.parameterType\?\.booleanParameter;if\(\6!==void 0\)\{let ([a-zA-Z0-9_$]+)=\6\.values!==void 0&&\6\.values\.length>0\?\6\.values:\[\{value:`true`\},\{value:`false`\}\];\4\.push\(\{kind:`boolean`,id:\5\.id,name:\5\.name,markdownTooltip:\5\.markdownTooltip,values:\7\.map\([a-zA-Z0-9_$]+=>\(\{value:[a-zA-Z0-9_$]+\.value,displayName:[a-zA-Z0-9_$]+\.displayName\?\?\([a-zA-Z0-9_$]+\.value===`true`\?\3\.on:\3\.off\),blockedByAdminAllowlist:[a-zA-Z0-9_$]+\.blockedByAdminAllowlist\}\)\)\}\);continue\}let ([a-zA-Z0-9_$]+)=\5\.parameterType\?\.enumParameter;\8!==void 0&&\4\.push\(\{kind:`enum`,id:\5\.id,name:\5\.name,markdownTooltip:\5\.markdownTooltip,values:\8\.values\.map\([a-zA-Z0-9_$]+=>\(\{value:[a-zA-Z0-9_$]+\.value,displayName:[a-zA-Z0-9_$]+\.displayName\?\?[a-zA-Z0-9_$]+\.value,markdownTooltip:[a-zA-Z0-9_$]+\.markdownTooltip,modelPickerBadges:[a-zA-Z0-9_$]+\.modelPickerBadges,blockedByAdminAllowlist:[a-zA-Z0-9_$]+\.blockedByAdminAllowlist\}\)\)\}\)\}return \4\}'),
     r'const __trP=s=>{if(typeof s!=="string")return s;const m={Context:`Bağlam`,Effort:`Düşünme Düzeyi`,Fast:`Hızlı`,Reasoning:`Muhakeme`,Speed:`Hız`,"No Thinking":`Düşünme Yok`,None:`Yok`,Minimal:`En Az`,Low:`Düşük`,Medium:`Orta`,High:`Yüksek`,"Extra High":`Çok Yüksek`,Max:`Maks`,Default:`Varsayılan`,Standard:`Standart`,Auto:`Otomatik`};if(m[s])return m[s];return s.replace(/ (No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard)$/,(_,k)=>m[k]?" "+m[k]:_)};function \1(\2,\3){let \4=[];for(let \5 of \2){let \6=\5.parameterType?.booleanParameter;if(\6!==void 0){let \7=\6.values!==void 0&&\6.values.length>0?\6.values:[{value:`true`},{value:`false`}];\4.push({kind:`boolean`,id:\5.id,name:__trP(\5.name),markdownTooltip:\5.markdownTooltip,values:\7.map(_v=>({value:_v.value,displayName:__trP(_v.displayName??(_v.value===`true`?\3.on:\3.off)),blockedByAdminAllowlist:_v.blockedByAdminAllowlist}))});continue}let \8=\5.parameterType?.enumParameter;\8!==void 0&&\4.push({kind:`enum`,id:\5.id,name:__trP(\5.name),markdownTooltip:\5.markdownTooltip,values:\8.values.map(_v=>({value:_v.value,displayName:__trP(_v.displayName??_v.value),markdownTooltip:_v.markdownTooltip,modelPickerBadges:_v.modelPickerBadges,blockedByAdminAllowlist:_v.blockedByAdminAllowlist}))})}return \4}'),
    # startup-packages k_(e,t): duz stringlerde ve t.values alanlarinda i18n._(t) cevirisini dener (Plan & Usage kartlari vb.)
    (re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{return typeof \3==`string`\?\3:\2\._\(\3\)\}'),
     lambda m: (
         f"function {m.group(1)}({m.group(2)},{m.group(3)}){{"
         f"if(typeof {m.group(3)}==`string`){{let __tr={m.group(2)}._({m.group(3)});return __tr!=={m.group(3)}?__tr:{m.group(3)}}}"
         f"if({m.group(3)}&&typeof {m.group(3)}==`object`&&{m.group(3)}.values&&typeof {m.group(3)}.values==`object`){{"
         f"let __nv={{}},__ch=!1;for(let [__k,__v] of Object.entries({m.group(3)}.values)){{"
         f"if(typeof __v==`string`){{let __tv={m.group(2)}._(__v);if(__tv!==__v){{__nv[__k]=__tv;__ch=!0;continue}}}}"
         f"__nv[__k]=__v}}if(__ch)return {m.group(2)}._({{...{m.group(3)},values:__nv}})}}"
         f"return {m.group(2)}._({m.group(3)})}}"
     )),
    # view-BDLebnzW Ul() ve Pro+ karti: title ve price icin xe(i18n, ...) kullan
    (re.compile(r'=([a-zA-Z0-9_$]+)===null\?([a-zA-Z0-9_$]+):\(0,([a-zA-Z0-9_$]+)\.jsxs\)\(`span`,\{className:`([^`]+)`,children:\[\(0,\3\.jsx\)\(`span`,\{children:\2\}\),'),
     r'=\1===null?xe(c,\2):(0,\3.jsxs)(`span`,{className:`\4`,children:[(0,\3.jsx)(`span`,{children:xe(c,\2)}),'),
    (re.compile(r'([a-zA-Z0-9_$]+)\.price\?\(0,([a-zA-Z0-9_$]+)\.jsx\)\(`span`,\{([^{}]+),children:\1\.price\}\)'),
     r'\1.price?(0,\2.jsx)(`span`,{\3,children:xe(o,\1.price)})'),
    # startup-packages ham goreceli zaman formatlayicilari (ago, now, d, mo, y)
    (re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{return \3\?`\$\{\2\} ago`:\2\}'),
     r'function \1(\2,\3){return \3?`${\2} önce`:\2}'),
    (re.compile(r'nowLabel:([a-zA-Z0-9_$]+)=`now`'),
     r'nowLabel:\1=`şimdi`'),
    (re.compile(r'\$\{([a-zA-Z0-9_$]+)\}s`,([a-zA-Z0-9_$]+)\):([a-zA-Z0-9_$]+);if\(([a-zA-Z0-9_$]+)<([a-zA-Z0-9_$]+)\)return ([a-zA-Z0-9_$]+)\(`\$\{Math\.floor\(\4/([a-zA-Z0-9_$]+)\)\}m`,\2\);if\(\4<([a-zA-Z0-9_$]+)\)return \6\(`\$\{Math\.floor\(\4/\5\)\}h`,\2\);'),
     r'${\1}sn`,\2):\3;if(\4<\5)return \6(`${Math.floor(\4/\7)}dk`,\2);if(\4<\8)return \6(`${Math.floor(\4/\5)}sa`,\2);'),
    (re.compile(r':([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+)<([a-zA-Z0-9_$]+)\?`\$\{([a-zA-Z0-9_$]+)\}d`:\2<([a-zA-Z0-9_$]+)\?`\$\{Math\.floor\(\2/\3\)\}mo`:`\$\{Math\.floor\(\2/\5\)\}y`,([a-zA-Z0-9_$]+)\)'),
     r':\1(\2<\3?`${\4}g`:\2<\5?`${Math.floor(\2/\3)}ay`:`${Math.floor(\2/\5)}y`,\6)'),
    (re.compile(r'if\(([a-zA-Z0-9_$]+)<60\)return`\$\{\1\}m`;let ([a-zA-Z0-9_$]+)=Math\.floor\(\1/60\);if\(\2<24\)return`\$\{\2\}h`;let ([a-zA-Z0-9_$]+)=Math\.floor\(\2/24\);return \3<30\?`\$\{\3\}d`:\3<365\?`\$\{Math\.floor\(\3/30\)\}mo`:`\$\{Math\.floor\(\3/365\)\}y`'),
     r'if(\1<60)return`${\1}dk`;let \2=Math.floor(\1/60);if(\2<24)return`${\2}sa`;let \3=Math.floor(\2/24);return \3<30?`${\3}g`:\3<365?`${Math.floor(\3/30)}ay`:`${Math.floor(\3/365)}y`'),
    # startup-shared je detail string fallback cevirisi
    (re.compile(r'detail:([a-zA-Z0-9_$]+)===null\?([a-zA-Z0-9_$]+)\?\.detail:void 0,label:\1===null\?\2\?\.label\?\?\(0,([a-zA-Z0-9_$]+)\.jsx\)\(([a-zA-Z0-9_$]+),\{text:([a-zA-Z0-9_$]+)\}\):\(0,\3\.jsx\)\(\4,\{text:\1\}\)'),
     r'detail:\1===null?(typeof \2?.detail===`string`?({Fast:`Hızlı`,High:`Yüksek`,Medium:`Orta`,Low:`Düşük`,Max:`Maks`,Minimal:`En Az`,Default:`Varsayılan`,Standard:`Standart`,"No Thinking":`Düşünme Yok`,"Extra High":`Çok Yüksek`}[\2.detail]??\2.detail):\2?.detail):void 0,label:\1===null?\2?.label??(0,\3.jsx)(\4,{text:\5}):(0,\3.jsx)(\4,{text:\1})'),
    # ModelPickerMarkdownNodes AST yaprak ceviricisi (trigger + model listesi + tooltip HTML/Markdown AST bozmadan cevirir)
    (re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+),([a-zA-Z0-9_$]+)\)\{if\(typeof \2==`string`\)return \2;'),
     lambda m: _build_tr_ast_js(m.group(1), m.group(2), m.group(3), m.group(4))),
    # automationModelDisplayName tablodaki model varyant sonekleri (Grok 4.7 High Fast -> Grok 4.7 Yuksek Hizli)
    (re.compile(r'function \$\(([a-zA-Z0-9_$]+)\)\{return \1\.replace\(/<\[\^>\]\*>/g,``\)\.replace\(/\:icon-\[\^:\]\+:/g,``\)\.replace\(([a-zA-Z0-9_$]+),``\)\.replace\(/\\s\+/g,` `\)\.trim\(\)\}'),
     lambda m: (
         "function __trAutoMod(s){if(typeof s!=='string')return s;const d={Fast:'Hızlı',High:'Yüksek',Medium:'Orta',Low:'Düşük',Max:'Maks',Minimal:'En Az',Default:'Varsayılan',Standard:'Standart',Auto:'Otomatik','No Thinking':'Düşünme Yok','Extra High':'Çok Yüksek'};"
         "return s.replace(/((?:^|\\s)(?:No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard))+$/g,x=>x.replace(/No Thinking|Extra High|High|Medium|Low|Fast|Max|Minimal|Default|Standard/g,k=>d[k]??k))}"
         f"function $({m.group(1)}){{return __trAutoMod({m.group(1)}.replace(/<[^>]*>/g,``).replace(/:icon-[^:]+:/g,``).replace({m.group(2)},``).replace(/\\s+/g,` `).trim())}}"
     )),
    (re.compile(r'if\(([a-zA-Z0-9_$]+)!==``&&\1!==([a-zA-Z0-9_$]+)\)return \1\}return ([a-zA-Z0-9_$]+)\(\2\)'),
     r'if(\1!==``&&\1!==\2)return \1}return typeof __trAutoMod===`function`?__trAutoMod(\3(\2)):\3(\2)'),
    # AutomationRunSummaryDialog fallback şablonları
    (re.compile(r'openSettings:`Cloud Agent Settings`\},summary:\{showing:([a-zA-Z0-9_$]+)=>`Showing \$\{\1\}`\}'),
     r'openSettings:`Bulut Ajanı Ayarları`},summary:{showing:\1=>`${\1} öğe gösteriliyor`}'),
    (re.compile(r'manage:`Manage`,manageAgent:([a-zA-Z0-9_$]+)=>`Manage \$\{\1\}`,enableAgent:([a-zA-Z0-9_$]+)=>`Enable \$\{\2\}`'),
     r'manage:`Yönet`,manageAgent:\1=>`${\1} Yönet`,enableAgent:\2=>`${\2} Etkinleştir`'),
    (re.compile(r'pageShell:\{title:`Otomasyonlar`,filters:`Automation filters`\}'),
     r'pageShell:{title:`Otomasyonlar`,filters:`Otomasyon filtreleri`}'),
    # view-z0Iyaxw0 Özelleştir & Pazar Yeri fallback alanları
    (re.compile(r'searchTab:\(\{tab:([a-zA-Z0-9_$]+),target:([a-zA-Z0-9_$]+)\}\)=>`Search \$\{\1\} for \$\{\2\}\.\.\.`'),
     r'searchTab:({tab:\1,target:\2})=>`${\2} için ${\1} ara...`'),
    (re.compile(r'searchTargetWorkspaces:([a-zA-Z0-9_$]+)=>`\$\{\1\} Workspaces`'),
     r'searchTargetWorkspaces:\1=>`${\1} Çalışma Alanı`'),
    (re.compile(r'browseMarketplaceButton:([a-zA-Z0-9_$]+)=>\(0,([a-zA-Z0-9_$]+)\.jsxs\)\(\2\.Fragment,\{children:\[`Browse`,\1\(` Marketplace`\)\]\}\)'),
     r'browseMarketplaceButton:\1=>(0,\2.jsxs)(\2.Fragment,{children:[\1(`Pazar Yerine `),`Göz At`]})'),
    (re.compile(r'uninstall:`Uninstall`,scopeTeam:`Team`,scopeProject:`Project`,scopePrivate:`Private`'),
     r'uninstall:`Kaldır`,scopeTeam:`Ekip`,scopeProject:`Proje`,scopePrivate:`Özel`'),
    (re.compile(r'currentProject:`Current Project`,yourTeam:`Your Team`'),
     r'currentProject:`Geçerli Proje`,yourTeam:`Ekibiniz`'),
    (re.compile(r'configure:`Configure`'),
     r'configure:`Yapılandır`'),
    (re.compile(r'addToCursor:`Add to Cursor`,imported:`Imported`,local:`Local`,extension:`Extension`'),
     r'addToCursor:`Cursor\'a Ekle`,imported:`İçe Aktarıldı`,local:`Yerel`,extension:`Uzantı`'),
    (re.compile(r'verified:`Verified`,verifiedByCursor:`Cursor Tarafından Doğrulandı`,website:`Website`,repository:`Repository`'),
     r'verified:`Doğrulandı`,verifiedByCursor:`Cursor Tarafından Doğrulandı`,website:`Web Sitesi`,repository:`Depo`'),
    (re.compile(r'authenticate:`Authenticate`,connected:`Connected`,viewMore:([a-zA-Z0-9_$]+)=>`View \$\{\1\} More`,back:`Back`'),
     r'authenticate:`Kimlik Doğrula`,connected:`Bağlı`,viewMore:\1=>`${\1} Tane Daha Gör`,back:`Geri`'),
]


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
    r'cancelLabel|okLabel|message|detail|description|children|'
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
            for m in re.finditer(r'\b(label|title|placeholder|tooltip|description|heading|header|subtitle|children|"aria-label"|ariaLabel):"([^"\\`\$\n\r]{2,200})"\'\s*,\s*\'\1:"([^"\\`\$\n\r]{2,200})"', s):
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


def _should_skip_assign(content, m, val):
    if val in _PROTECTED_ASSIGN_VALUES or not _is_safe_assign_key(val):
        return True
    before = content[max(0, m.start() - 48):m.start()]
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


def _load_backtick_prop_maps():
    bt_maps = []
    tr2_pattern = os.path.join(BASE_DIR, "tr2", "m*.json")
    for f in sorted(glob.glob(tr2_pattern)):
        try:
            data = json.load(io.open(f, encoding="utf-8"))
            for k, v in data.items():
                prop, old = k.split("\t", 1)
                if any(c in old or c in v for c in ["`", "$", "\\", "\n", "\r"]):
                    continue
                p_str = '"aria-label"' if prop == "aria-label" else prop
                bt_maps.append((f"{p_str}:`{old}`", f"{p_str}:`{v}`"))
        except Exception:
            pass
    return bt_maps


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


def patch_molten_dir(molten_dir):
    if not os.path.exists(molten_dir):
        return 0, 0
    bt_maps = _load_backtick_prop_maps()
    unified_dict = _load_unified_en_tr_dict()
    tpl_dict = _load_template_tr_dict()
    total_files = 0
    total_mods = 0
    for fname in sorted(os.listdir(molten_dir)):
        if not fname.endswith(".js") or LOCALE_BUNDLE_RE.match(fname):
            continue
        p = os.path.join(molten_dir, fname)
        try:
            with io.open(p, "r", encoding="utf-8") as f:
                content = f.read()
            if fname.startswith("messages.gen-"):
                content, mods = patch_lingui_messages(content, unified_dict, tpl_dict)
                if mods > 0:
                    with io.open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(content)
                    total_files += 1
                    total_mods += mods
                    print(f"[molten/{fname}] {mods} Lingui mesaji Turkcelestirildi.")
                continue
            mods = 0
            for pat, rep in MOLTEN_REGEX_REPS:
                content, c = pat.subn(rep, content)
                mods += c
            for old_s, new_s in MOLTEN_REPLACEMENTS:
                if old_s in content:
                    c = content.count(old_s)
                    content = content.replace(old_s, new_s)
                    mods += c
            for old_s, new_s in bt_maps:
                if old_s in content:
                    c = content.count(old_s)
                    content = content.replace(old_s, new_s)
                    mods += c
            if unified_dict:
                prop_hits = [0]
                def _repl_prop(m):
                    prop, val = m.group(1), m.group(2)
                    if (prop, val) in PROTECTED_PROP_LOGIC_PAIRS:
                        return m.group(0)
                    tr = unified_dict.get(val)
                    if tr and tr != val:
                        prop_hits[0] += 1
                        return f"{prop}:`{tr}`"
                    return m.group(0)
                content = MOLTEN_PROP_BT_RE.sub(_repl_prop, content)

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
            if tpl_dict:
                content, c_tpl = patch_template_literals(content, tpl_dict)
                mods += c_tpl
            try:
                import patch_tool_labels
                content, c_tl = patch_tool_labels.patch_text(content)
                mods += c_tl
            except Exception as e_tl:
                print(f"[molten/{fname}] patch_tool_labels uyari: {e_tl}")
            if mods > 0:
                with io.open(p, "w", encoding="utf-8", newline="") as f:
                    f.write(content)
                total_files += 1
                total_mods += mods
                print(f"[molten/{fname}] {mods} metin Turkcelestirildi.")
        except Exception as e:
            print(f"[molten/{fname}] Hata: {e}")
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
