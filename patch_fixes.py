# -*- coding: utf-8 -*-
# Kalip disi (baglamli) tekil degisimler: sohbet paneli sekme menusu, ajan eylem
# etiketleri, tarayici ayarlari, bozuk karakter onarimi, Connect butonu.
# apply_all.py tarafindan her yeni surumde yeniden calistirilir.
import io
import re

REPS = [
    ('Ajan, ba�lam, ara� ekleyin...', 'Ajan, bağlam, araç ekleyin...'),
    ('bulmas�n� veya �zetlemesini', 'bulmasını veya özetlemesini'),
    ('title:"Toggle Chat Pane"', 'title:"Sohbet Panelini Aç/Kapat"'),
    ('value:"Close Tab"', 'value:"Sekmeyi Kapat"'),
    ('value:"Close Other Tabs"', 'value:"Diğer Sekmeleri Kapat"'),
    ('value:"Close All Tabs"', 'value:"Tüm Sekmeleri Kapat"'),
    ('value:"Open Tab as Editor"', 'value:"Sekmeyi Düzenleyici Olarak Aç"'),
    ('"How did the agent do?"', '"Ajan nasıl iş çıkardı?"'),
    ('`Browser Tab: ${', '`Tarayıcı Sekmesi: ${'),
    ('"Browser Tab"', '"Tarayıcı Sekmesi"'),
    ('"Connected to Browser Tab"', '"Tarayıcı Sekmesine Bağlı"'),
    ('?"Connect":"Add"', '?"Bağlan":"Ekle"'),
    ('==="Connect")', '==="Bağlan")'),
    ('"Reconnect":"Connect"', '"Yeniden Bağlan":"Bağlan"'),
    ('children:"Connect"', 'children:"Bağlan"'),
    ('title:{value:"Connect Slack",original:"Connect Slack"}', 'title:{value:"Slack\'i Bağla",original:"Connect Slack"}'),
    ('case .85:return"Small";case 1:return"Default";case 1.15:return"Large";case 1.3:return"Extra Large"', 'case .85:return"Küçük";case 1:return"Varsayılan";case 1.15:return"Büyük";case 1.3:return"Çok Büyük"'),
    ('?"New Worktree":', '?"Yeni Çalışma Ağacı":'),
    ('?"Self-Hosted Worker":"Remote Control"', '?"Yerel Çalıştırıcı":"Uzaktan Denetim"'),
    ('label:i?"Searching...":"Loading..."', 'label:i?"Aranıyor...":"Yükleniyor..."'),
    ('row:{kind:"progress",label:"Loading..."}', 'row:{kind:"progress",label:"Yükleniyor..."}'),
    ('row:{kind:"empty",label:t.query||n?"No branches found":"No branches available"}', 'row:{kind:"empty",label:t.query||n?"Dal bulunamadı":"Kullanılabilir dal yok"}'),
    ('label:n?"Searching...":"Loading..."', 'label:n?"Aranıyor...":"Yükleniyor..."'),
    ('?"Loading more...":"Load more"', '?"Daha Fazla Yükleniyor...":"Daha Fazla Yükle"'),
    ('className:"glass-4b2ntj",children:"Current"', 'className:"glass-4b2ntj",children:"Mevcut"'),
    ('group:A.recent,title:"Recent"', 'group:A.recent,title:"Son Kullanılanlar"'),
    (':"Enter a valid Git branch name":"Enter a branch name"', ':"Geçerli bir Git dal adı girin":"Bir dal adı girin"'),
    ('`On ${', '`${'),
    ('?"Repos":"Workspaces"', '?"Depolar":"Çalışma Alanları"'),
    ('"Share Data"', '"Verileri Paylaş"'),
    ('"UI Font Family"', '"Arayüz Yazı Tipi Ailesi"'),
    ('"Code Font Family"', '"Kod Yazı Tipi Ailesi"'),
    ('"System font"', '"Sistem Yazı Tipi"'),
    ('"System monospace"', '"Sistem Eş Aralıklı"'),
    ('label:"System"', 'label:"Sistem"'),
    ('"Send Right Away"', '"Hemen Gönder"'),
    ('"Accept all changes"', '"Tüm Değişiklikleri Kabul Et"'),
    ('"Context Usage"', '"Bağlam Kullanımı"'),
    ('% Full', '% Dolu'),
    ("don't show again", 'bir daha gösterme'),
    ('children:["Click or hold ",', 'children:["Dikte etmek için tıklayın veya ",'),
    ('," to dictate"]}', '," tuşuna basılı tutun"]}'),
    ('`Voice Input (${', '`Sesli Giriş (${'),
    ('"Starting voice input\\u2026"', '"Sesli Giriş Başlatılıyor\\u2026"'),
    ('"Voice input unavailable"', '"Sesli Giriş Kullanılamıyor"'),
    ('"Start voice input"', '"Sesli Girişi Başlat"'),
    ('"Cancel recording"', '"Kaydı İptal Et"'),
    ('"Stop voice recording"', '"Ses Kaydını Durdur"'),
    ('"Voice chat is using the microphone"', '"Sesli sohbet mikrofonu kullanıyor"'),
    ('class=debug-logs-title>Debug Logs', 'class=debug-logs-title>Hata Ayıklama Günlükleri'),
    ('class=debug-logs-empty>Waiting for log entries...', 'class=debug-logs-empty>Günlük girişleri bekleniyor...'),
    ('class=composer-debug-reproduction-toolbar-title>Reproduction Steps', 'class=composer-debug-reproduction-toolbar-title>Yeniden Oluşturma Adımları'),
    ('children:"Reproduction Steps"', 'children:"Yeniden Oluşturma Adımları"'),
    ('children(){return["Proceed",', 'children(){return["İlerle",'),
    ('fallbackValues:{proceed_instructions:"Issue reproduced, please proceed"', 'fallbackValues:{proceed_instructions:"Sorun yeniden oluşturuldu, lütfen devam edin"'),
    ('??"Issue reproduced, please proceed"', '??"Sorun yeniden oluşturuldu, lütfen devam edin"'),
    ('return"Enter additional context about the issue"', 'return"Sorun hakkında ek bağlam girin"'),
    ('="Agent Voice"', '="Ajan Sesi"'),
    ('title:"Voice"', 'title:"Ses"'),
    ('accessibleLabel:"Voice"', 'accessibleLabel:"Ses"'),
    (',voice:"Voice",', ',voice:"Ses",'),
    ('placeholder:"Choose a voice"', 'placeholder:"Bir ses seçin"'),
    ('{auto:"Auto-detect"', '{auto:"Otomatik Algıla"'),
    ('description:"How quickly the voice speaks in voice chats"', 'description:"Sesin sesli sohbetlerde konuşma hızı"'),
    ('{label:"Language",description:"Language used in voice chats"', '{label:"Dil",description:"Sesli sohbetlerde kullanılan dil"'),
    ('voice:{label:"Submit Keywords",description:"Words that send your prompt while you dictate. Voice chats ignore them."}', 'voice:{label:"Gönderme Anahtar Kelimeleri",description:"Dikte ederken isteminizi gönderen kelimeler. Sesli sohbetler bunları yok sayar."}'),
    ('description:"Words that send your prompt while you dictate"', 'description:"Dikte ederken isteminizi gönderen kelimeler"'),
    ('{image:"Image",attachments:"Attach","cloud-files":"Attach"}', '{image:"Görsel",attachments:"Ekle","cloud-files":"Ekle"}'),
    ('="No Repo"', '="Depo Yok"'),
    ('"No-repo Automations"', '"Deposuz Otomasyonlar"'),
    ('??"Select Environment"', '??"Ortam Seç"'),
    (', select environment`', ', ortam seç`'),
    ('"Search remote repos..."', '"Uzak depolarda ara..."'),
    ('?"No repos":"No projects"', '?"Depo Yok":"Proje Yok"'),
    ('"Enable Computer Use"', '"Bilgisayar Kullanımını Etkinleştir"'),
    ('"Computer Use is ready"', '"Bilgisayar Kullanımı hazır"'),
    ('?"Refreshing model list":"Refresh model list"', '?"Model Listesi Yenileniyor":"Model Listesini Yenile"'),
    ('?"Refreshing...":"Refresh model list"', '?"Yenileniyor...":"Model Listesini Yenile"'),
    ('"Refresh model list"', '"Model Listesini Yenile"'),
    ('offerTitle:"Use your skills with Cloud Agents"', 'offerTitle:"Becerilerinizi Bulut Ajanlarıyla kullanın"'),
    ('offerDescription:"Sync your local skills to use them with Cloud Agents. Any changes will update automatically."', 'offerDescription:"Bulut Ajanlarıyla kullanmak için yerel becerilerinizi eşitleyin. Yapılan değişiklikler otomatik olarak güncellenir."'),
    ('offerAction:"Sync"', 'offerAction:"Eşitle"'),
    ('offerDismiss:"Not now"', 'offerDismiss:"Şimdi Değil"'),
    ('?"Syncing your skills\\u2026":"Moving your skills back to this machine\\u2026"', '?"Becerileriniz eşitleniyor\\u2026":"Becerileriniz bu makineye geri taşınıyor\\u2026"'),
    ('title:"My Machines"', 'title:"Makinelerim"'),
    ('label:"Cloud"', 'label:"Bulut"'),
    ('case"move-agent":return e.isProject?void 0:"Move to"', 'case"move-agent":return e.isProject?void 0:"Taşı"'),
    ('case"add-to-project":return"Add to Project"', 'case"add-to-project":return"Projeye Ekle"'),
    ('case"open-agent-in-web":return"Open in Web"', 'case"open-agent-in-web":return"Web\'de Aç"'),
    ('case"open-agent-in-new-window":return"Open in New Window"', 'case"open-agent-in-new-window":return"Yeni Pencerede Aç"'),
    ('case"archive-agents-below":return!e.isArchived&&i.archive?"Archive All Below":void 0', 'case"archive-agents-below":return!e.isArchived&&i.archive?"Aşağıdakilerin Tümünü Arşivle":void 0'),
    ('case"unarchive-agent":return e.isArchived?"Unarchive":void 0', 'case"unarchive-agent":return e.isArchived?"Arşivden Çıkar":void 0'),
    ('case"invite-to-project":return"Invite"', 'case"invite-to-project":return"Davet Et"'),
    ('label:"Copy Agent ID"', 'label:"Ajan Kimliğini Kopyala"'),
    ('label:"Copy Branch"', 'label:"Dalı Kopyala"'),
    ('label:"Copy PR Link"', 'label:"PR Bağlantısını Kopyala"'),
    ('label:"Copy Transcript"', 'label:"Dökümü Kopyala"'),
    ('label:"Copy Link"', 'label:"Bağlantıyı Kopyala"'),
    ('label:"Copy Deep Link"', 'label:"Derin Bağlantıyı Kopyala"'),
    ('label:"Copy Request ID"', 'label:"İstek Kimliğini Kopyala"'),
    ('case"project":return"Add to Project"', 'case"project":return"Projeye Ekle"'),
    ('case"team":return"Add to Team"', 'case"team":return"Ekibe Ekle"'),
    ('case"user":return"Add for Myself"', 'case"user":return"Kendim İçin Ekle"'),
    ('kind==="reparent"?"Add to Project"', 'kind==="reparent"?"Projeye Ekle"'),
    ('doneAction:"Done"', 'doneAction:"Bitti"'),
    ('newSecretAction:"New Secret",addAction:"Add",doneAction:"Done"', 'newSecretAction:"Yeni Gizli Dizi",addAction:"Ekle",doneAction:"Bitti"'),
    ('case"manage-environments":return{label:"Manage Environments"', 'case"manage-environments":return{label:"Ortamları Yönet"'),
    ('label:"Manage Environments"', 'label:"Ortamları Yönet"'),
    ('{show:"Show Apps",hide:"Hide Apps"}', '{show:"Uygulamaları Göster",hide:"Uygulamaları Gizle"}'),
    ('heading:"All Files"', 'heading:"Tüm Dosyalar"'),
    ('{one:"Agent",other:"Agents"}', '{one:"Ajan",other:"Ajan"}'),
    ('{one:"Terminal",other:"Terminals"}', '{one:"Terminal",other:"Terminal"}'),
    ('children:"Desktop"', 'children:"Masaüstü"'),
    ('return n===0?`Today at ${e}`:n===1?`Yesterday at ${e}`:n>=2&&n<=6?`${new Date(t).toLocaleDateString(void 0,{weekday:"long"})} at ${e}`:`${new Date(t).toLocaleDateString(void 0,{month:"short",day:"numeric",year:"numeric"})} at ${e}`', 'return n===0?`Bugün ${e}`:n===1?`Dün ${e}`:n>=2&&n<=6?`${new Date(t).toLocaleDateString("tr-TR",{weekday:"long"})} ${e}`:`${new Date(t).toLocaleDateString("tr-TR",{month:"short",day:"numeric",year:"numeric"})} ${e}`'),
    ('children:"Resume"', 'children:"Devam Et"'),
    ('label:"Resume"', 'label:"Devam Et"'),
    ('?"Resume":"Try again"', '?"Devam Et":"Yeniden dene"'),
    ('?"Stop":"Pause"', '?"Durdur":"Duraklat"'),
    ('case"background-agent":return"Cloud"', 'case"background-agent":return"Bulut"'),
    ('="Cloud agents work from a clone of your repo in a secure sandbox."', '="Bulut ajanları, güvenli bir korumalı alanda deponuzun bir kopyasıyla çalışır."'),
    ('"Cloud agents work from a clone of your repository in a secure sandbox. Connect GitHub to get started."', '"Bulut ajanları, güvenli bir korumalı alanda deponuzun bir kopyasıyla çalışır. Başlamak için GitHub\'ı bağlayın."'),
    ('"Cloud agents work in secure, isolated VMs with a clone of your repo. Connect to get started."', '"Bulut ajanları, deponuzun bir kopyasıyla güvenli, yalıtılmış sanal makinelerde çalışır. Başlamak için bağlanın."'),
    ('"Cloud agents work from a clone of "', '"Bulut ajanları, güvenli ve yalıtılmış bir korumalı alanda "'),
    ('" in a secure, isolated sandbox. Connect to get started."', '" kopyasıyla çalışır. Başlamak için bağlanın."'),
    ('"No remote machines yet."', '"Henüz uzak makine yok."'),
    ('"Loading remote machines\\u2026"', '"Uzak makineler yükleniyor\\u2026"'),
    ('title:"Filters"', 'title:"Filtreler"'),
    ('label:"Grouping"', 'label:"Gruplama"'),
    ('title:"Extend Cursor with Plugins"', 'title:"Cursor\'ı Eklentilerle Genişletin"'),
    ('description:"Plugins bundle rules, skills, subagents, commands, MCP servers, and hooks into one installable package."', 'description:"Eklentiler; kuralları, becerileri, alt ajanları, komutları, MCP sunucularını ve kancaları tek bir kurulabilir pakette birleştirir."'),
    ('description:"Model Context Protocol servers connect Cursor to external tools and data sources like Linear, Figma, and Notion."', 'description:"Model Context Protocol sunucuları Cursor\'ı Linear, Figma ve Notion gibi harici araçlara ve veri kaynaklarına bağlar."'),
    ('description:"Skills package domain-specific knowledge and workflows that Agent applies automatically when relevant."', 'description:"Beceriler, Ajanın ilgili durumlarda otomatik olarak uyguladığı alana özgü bilgileri ve iş akışlarını paketler."'),
    ('description:"Subagents are specialized assistants that run in their own context window so Agent can parallelize and stay focused."', 'description:"Alt ajanlar, Ajanın paralel çalışabilmesi ve odaklanabilmesi için kendi bağlam pencerelerinde çalışan özel yardımcılardır."'),
    ('description:"Rules give Agent persistent, system-level instructions for your coding standards and workflows."', 'description:"Kurallar, kodlama standartlarınız ve iş akışlarınız için Ajana kalıcı, sistem düzeyinde talimatlar verir."'),
    ('description:"Commands are reusable prompts you invoke with /name to standardize common workflows across your team."', 'description:"Komutlar, ekibiniz genelinde yaygın iş akışlarını standartlaştırmak için /ad ile çağırdığınız yeniden kullanılabilir istemlerdir."'),
    ('description:"Hooks run custom scripts at lifecycle events to observe, control, and extend the agent loop."', 'description:"Kancalar, ajan döngüsünü gözlemlemek, denetlemek ve genişletmek için yaşam döngüsü olaylarında özel betikler çalıştırır."'),
    ('children:"Copy link"', 'children:"Bağlantıyı kopyala"'),
    ('"Team MCPs"', '"Ekip MCP\'leri"'),
    ('commitAndPush:{label:"Commit & Push",loadingLabel:"Committing..."}', 'commitAndPush:{label:"Commit ve Gönder",loadingLabel:"Commit ve Gönderiliyor..."}'),
    ('createPrWithChanges:{label:"Commit & Create PR",loadingLabel:"Creating PR..."}', 'createPrWithChanges:{label:"Commit ve PR Oluştur",loadingLabel:"PR Oluşturuluyor..."}'),
    ('push:{label:"Push",loadingLabel:"Pushing..."}', 'push:{label:"Pushla",loadingLabel:"Pushlanıyor..."}'),
    ('createPr:{label:"Create PR",loadingLabel:"Creating PR..."}', 'createPr:{label:"PR Oluştur",loadingLabel:"PR Oluşturuluyor..."}'),
    ('===void 0?"Commit & Push":', '===void 0?"Commit ve Gönder":'),
    ('oppositeLabel:t.canSteer?e?"Interrupt":"Steer":void 0', 'oppositeLabel:t.canSteer?e?"Durdur":"Yönlendir":void 0'),
    ('oppositeDescription:t.canSteer?e?"Stop Agent and send message":"Send without interrupting the agent":void 0', 'oppositeDescription:t.canSteer?e?"Ajanı durdur ve mesaj gönder":"Ajanı kesmeden gönder":void 0'),
    ('No remote machines yet.', 'Henüz uzak makine yok.'),
    ('Only you can access', 'Yalnızca siz erişebilirsiniz'),
    ('Thank you!', 'Teşekkürler!'),
    ('The server returned no proposal for the default branch.', 'Sunucu, varsayılan dal için hiçbir öneri döndürmedi.'),
    ('Add session error logging', 'Oturum hata günlüğü kaydı ekle'),
    ('Adding a local agent to a cloud project needs a worker on this computer', 'Bir bulut projesine yerel ajan eklemek, bu bilgisayarda bir çalışan gerektirir'),
    ('Admin request denied', 'Yönetici isteği reddedildi'),
    ('Anyone on Slack', "Slack'teki herkes"),
    ('Automations start a chat in this project on a schedule or when something happens.', 'Otomasyonlar, bir zamanlamaya göre veya bir olay gerçekleştiğinde bu projede bir sohbet başlatır.'),
    ('Backfill expired sessions', 'Süresi dolmuş oturumları geriye dönük doldur'),
    ('Can open and republish this app from their agents', 'Bu uygulamayı ajanlarından açabilir ve yeniden yayınlayabilir'),
    ("Can open this app while it's private", 'Bu uygulamayı gizliyken açabilir'),
    ('Cancel the request?', 'İstek iptal edilsin mi?'),
    ('Continue in your browser', 'Tarayıcınızda devam edin'),
    ("Editors can change this app's code, including code that uses your secrets and API keys, and publish it to this app's address. Only add people you trust with those keys.", 'Düzenleyiciler, gizli dizilerinizi ve API anahtarlarınızı kullanan kodlar da dahil olmak üzere bu uygulamanın kodunu değiştirebilir ve bu uygulamanın adresine yayınlayabilir. Yalnızca bu anahtarları emanet edeceğiniz kişileri ekleyin.'),
    ('Forget the Slack app?', 'Slack uygulaması unutulsun mu?'),
    ('No automations yet', 'Henüz otomasyon yok'),
    ('Only project members', 'Yalnızca proje üyeleri'),
    ('Private to you', 'Size özel'),
    ('Remove profile photo', 'Profil fotoğrafını kaldır'),
    ('Remove the connection?', 'Bağlantı kaldırılsın mı?'),
    ('Reopen in Browser', 'Tarayıcıda Yeniden Aç'),
    ('Request timed out', 'İstek zaman aşımına uğradı'),
    ('Roll out to beta users', 'Beta kullanıcılarına kademeli dağıt'),
    ('Send your request in Slack', "İsteğinizi Slack'te gönderin"),
    ("The agent can't take a message right now. Try again in a moment.", 'Ajan şu anda mesaj alamıyor. Bir süre sonra tekrar deneyin.'),
    ('Update required', 'Güncelleme gerekli'),
    ('Waiting on admin approval', 'Yönetici onayı bekleniyor'),
    ('&&Zoom In', '&&Yakınlaştır'),
    ('Zoom &&Out', '&&Uzaklaştır'),
    ('Check for &&Updates...', '&&Güncellemeleri Denetle...'),
    ('Restart to &&Update', '&&Güncellemek için Yeniden Başlat'),
    ('New &&Agent', 'Yeni &&Ajan'),
    ('New &&Browser', 'Yeni &&Tarayıcı'),
    ('New &&Terminal', 'Yeni &&Terminal'),
    ('Open &&Folder', 'Klasör &&Aç'),
    ('Open &&IDE', "&&IDE'yi Aç"),
    ('Add Editor', 'Düzenleyici Ekle'),
    ('title:"&&Command Palette"', 'title:"&&Komut Paleti"'),
    ('title:"&&Keyboard Shortcuts"', 'title:"&&Klavye Kısayolları"'),
    ('title:"View &&License"', 'title:"Lisansı &&Görüntüle"'),
    ('title:"&&Changes"', 'title:"&&Değişiklikler"'),
    ('title:"&&Browser"', 'title:"&&Tarayıcı"'),
    ('title:"&&Files"', 'title:"&&Dosyalar"'),
    ('title:"&&Terminal"', 'title:"&&Terminal"'),
    ('title:"&&Status Bar"', 'title:"&&Durum Çubuğu"'),
    ('title:"&&Minimap"', 'title:"&&Küçük Harita"'),
    ('title:"&&Reset Zoom"', 'title:"Yakınlaştırmayı &&Sıfırla"'),
    ('title:"&&Zoom In"', 'title:"&&Yakınlaştır"'),
    ('title:"Zoom &&Out"', 'title:"&&Uzaklaştır"'),
    ('title:"Report &&Issue"', 'title:"&&Sorun Bildir"'),
    ('title:"Undo"', 'title:"Geri Al"'),
    ('title:"Redo"', 'title:"Yinele"'),
    ('title:"Cut"', 'title:"Kes"'),
    ('title:"Paste"', 'title:"Yapıştır"'),
    ('label:"Cut"', 'label:"Kes"'),
    ('label:"Paste"', 'label:"Yapıştır"'),
    ('="Default chooses an Explore model based on availability and cost"', '="Varsayılan, kullanılabilirlik ve maliyete göre bir Keşif modeli seçer"'),
    ('"Subagent model overrides will only be used in Max Mode"', '"Alt ajan model geçersiz kılmaları yalnızca Maks Modunda kullanılır"'),
    ('Open the chat and try again.', 'Sohbeti açın ve tekrar deneyin.'),
    ("The chat didn't load. Open it and try again.", 'Sohbet yüklenmedi. Sohbeti açın ve tekrar deneyin.'),
    ('Developer: Show Projects Hero on Next New Project', 'Geliştirici: Sonraki Yeni Projede Projeler Tanıtımını Göster'),
    ('Create Manually', 'El İle Oluştur'),
    ('Create new agent', 'Yeni ajan oluştur'),
    ('Filter by', 'Filtreleme ölçütü'),
    ('Sort by', 'Sıralama ölçütü'),
    ('Members can edit', 'Üyeler düzenleyebilir'),
    ('More Models', 'Daha Fazla Model'),
    ('No Chats Yet', 'Henüz Sohbet Yok'),
    ('Reading chats', 'Sohbetler okunuyor'),
    ('Reply to selection', 'Seçime yanıt ver'),
    ('Stop recording', 'Kaydı durdur'),
    ('Runs as Service Account', 'Hizmet Hesabı Olarak Çalışır'),
    ('Connection blocked by proxy', 'Bağlantı proxy tarafından engellendi'),
    ('Proxy sign-in required', 'Proxy girişi gerekli'),
    ('Plays when a result arrives after silence.', 'Sessizlikten sonra bir sonuç geldiğinde çalar.'),
    ('Plays when a task is sent.', 'Bir görev gönderildiğinde çalar.'),
    ('Plays when an error occurs.', 'Bir hata oluştuğunda çalar.'),
    ('Plays when the agent needs a decision.', 'Ajan bir karara ihtiyaç duyduğunda çalar.'),
    ('Open Origin Settings', 'Origin Ayarlarını Aç'),
    ('Multi-repo selections run in Cloud only.', 'Çoklu depo seçimleri yalnızca Bulutta çalışır.'),
    ('Could not read chats.', 'Sohbetler okunamadı.'),
    ('Ask or comment about this', 'Bunun hakkında sorun veya yorum yapın'),
    ('Which chats should be included', 'Hangi sohbetler dahil edilmeli'),
    ('Connect to Airlock', "Airlock'a Bağlan"),
    ('Stop waiting for the Airlock connection', 'Airlock bağlantısını beklemeyi durdur'),
    ('No linked agent', 'Bağlı ajan yok'),
    ('Open Agents Window and Create Project', 'Ajanlar Penceresini Aç ve Proje Oluştur'),
    ('Status Chimes', 'Durum Sesleri'),
    ('label:"Task Sent"', 'label:"Görev Gönderildi"'),
    ('label:"Result Arrives"', 'label:"Sonuç Geldiğinde"'),
    ('label:"Needs Decision"', 'label:"Karar Gerektiğinde"'),
    ('title:t??"Start voice chat"', 'title:t??"Sesli sohbeti başlat"'),
    ('title:e??"Start voice chat"', 'title:e??"Sesli sohbeti başlat"'),
    ('"Start voice chat"', '"Sesli sohbeti başlat"'),
    ('Fix in Web', "Web'de Düzelt"),
    ('id:"invite-to-project",label:"Invite"', 'id:"invite-to-project",label:"Davet Et"'),
    ('variant:"primary",children:"Invite"', 'variant:"primary",children:"Davet Et"'),
    ('variant:"text",children:"Invite"', 'variant:"text",children:"Davet Et"'),
    ('children:"Invite teammates to this project"', 'children:"Takım arkadaşlarını bu projeye davet et"'),
    ('ownerLabel,size:"sm",children:"Owner"', 'ownerLabel,size:"sm",children:"Sahip"'),
    ('`${t.name} (you)`', '`${t.name} (siz)`'),
    ('defaultLabel:"Side Chat"', 'defaultLabel:"Yan Sohbet"'),
    ('Authenticate these MCPs so this automation can use them.', "Bu otomasyonun kullanabilmesi için bu MCP'lerin kimliğini doğrulayın."),
    ('Open setup guide', 'Kurulum kılavuzunu aç'),
    ('Run local and cloud agents simultaneously', 'Yerel ve bulut ajanlarını aynı anda çalıştırın'),
    ('Search your repositories or paste a clone URL', "Depolarınızda arayın veya bir klonlama URL'si yapıştırın"),
    ('Coordinator effort', 'Composer Düşünme Düzeyi'),
    ("A new Project's coordinator starts at this effort. You can change it in the chat's model picker.", "Yeni bir projenin Composer'ı bu düşünme düzeyinde başlar. Sohbet içindeki model seçiciden değiştirebilirsiniz."),
    ('Cursor Marketplace', 'Cursor Pazarı'),
    ('"Cursor Marketplace"', '"Cursor Pazarı"'),
    ('="Voice chat"', '="Sesli sohbet"'),
    ('"aria-label":"Add a link"', '"aria-label":"Bağlantı ekle"'),
    ('"aria-label":"Add link"', '"aria-label":"Bağlantı ekle"'),
    ('title:"D&&ownload Update"', 'title:"Güncellemeyi &&İndir"'),
    ('title:"Install &&Update"', 'title:"Güncellemeyi &&Yükle"'),
    ('"aria-label":"Edit project icon"', '"aria-label":"Proje simgesini düzenle"'),
    ('ariaLabel:"Save edit"', 'ariaLabel:"Düzenlemeyi kaydet"'),
    ('"aria-label":"Save options"', '"aria-label":"Seçenekleri kaydet"'),
    ('title:"Slack settings"', 'title:"Slack ayarları"'),
    ('"aria-label":"Upload profile photo"', '"aria-label":"Profil fotoğrafı yükle"'),
    ('title:"&&Settings"', 'title:"&&Ayarlar"'),
    ('[{value:"low",label:"Low"},{value:"medium",label:"Medium"},{value:"high",label:"High"}]', '[{value:"low",label:"Düşük"},{value:"medium",label:"Orta"},{value:"high",label:"Yüksek"}]'),
    ('`Usage limits reset on ', '`Kullanım limitleri sıfırlanır: '),
    ('`Weekly usage resets on ', '`Haftalık kullanım sıfırlanır: '),
    ('unit:"used",value:', 'unit:"kullanıldı",value:'),
    ('label:"Worktree Cleanup"', 'label:"Çalışma Ağacı Temizliği"'),
    ('accessibleLabel:"Worktree Cleanup"', 'accessibleLabel:"Çalışma Ağacı Temizliği"'),
    ('title:"Update mobile auth handling"', 'title:"Mobil kimlik doğrulama işlemini güncelle"'),
    ('="Installing update"', '="Güncelleme yükleniyor"'),
    ('===void 0?"Match":"Custom"', '===void 0?"Eşleştir":"Özel"'),
    ('children:"Worker Model"', 'children:"Çalışan Modeli"'),
    ('"aria-label":"Worker Model"', '"aria-label":"Çalışan Modeli"'),
    ('"aria-label":"Worker models"', '"aria-label":"Çalışan modelleri"'),
    ('{value:"match",children:"Match"}', '{value:"match",children:"Eşleştir"}'),
    ('{value:"custom",children:"Custom"}', '{value:"custom",children:"Özel"}'),
    ('?" (the model\'s default effort)":null', '?" (modelin varsayılan düzeyi)":null'),
    ('"CPP is temporarily disabled"', '"CPP geçici olarak devre dışı bırakıldı"'),
    ('"Add Custom Model"]', '"Özel Model Ekle"]'),
    ('="Control local agents from your phone"', '="Telefonunuzdan yerel ajanları kontrol edin"'),
    ('="This computer"', '="Bu bilgisayar"'),
    ('="Other computers"', '="Diğer bilgisayarlar"'),
    ('="Paired devices"', '="Eşleştirilmiş cihazlar"'),
    ('="Turn on Remote Control when you sign in on another computer."', '="Başka bir bilgisayarda oturum açtığınızda Uzaktan Denetim\'i açın."'),
    ('="Disable on all of my computers"', '="Tüm bilgisayarlarımda devre dışı bırak"'),
    ('="You can register again later."', '="Daha sonra tekrar kaydedebilirsiniz."'),
    ('="Unregister all"', '="Tümünün kaydını sil"'),
    ('="Computer name"', '="Bilgisayar adı"'),
    ('="How this computer appears in the iOS app."', '="Bu bilgisayarın iOS uygulamasında nasıl görüneceği."'),
    ('noDevicesTitle:"No devices paired yet"', 'noDevicesTitle:"Henüz eşleştirilmiş cihaz yok"'),
    ('noDevicesDescription:"Scan a QR code with your iPhone camera to pair."', 'noDevicesDescription:"Eşleştirmek için iPhone kameranızla bir QR kodu tarayın."'),
    ('title:"Pair a device"', 'title:"Cihaz eşleştir"'),
    ('turnOn:"Turn On Remote Control"', 'turnOn:"Uzaktan Denetim\'i Aç"'),
    ('turningOn:"Turning on Remote Control\\u2026"', 'turningOn:"Uzaktan Denetim açılıyor\\u2026"'),
    ('preparing:"Preparing a code\\u2026"', 'preparing:"Kod hazırlanıyor\\u2026"'),
    ('copied:"Copied"', 'copied:"Kopyalandı"'),
    ('noApp:"Don\\u2019t have the app?"', 'noApp:"Uygulama yüklü değil mi?"'),
    ('getApp:"Get it on the App Store"', 'getApp:"App Store\'dan Edinin"'),
    ('newCode:"New Code"', 'newCode:"Yeni Kod"'),
    ('errorDescription:"Get a new code and scan it again."', 'errorDescription:"Yeni bir kod alıp tekrar tarayın."'),
    ('answering:"Allowing\\u2026"', 'answering:"İzin veriliyor\\u2026"'),
    ('openSettings:"Go to Remote Control settings"', 'openSettings:"Uzaktan Denetim ayarlarına git"'),
    ('pairAnother:"Pair another device"', 'pairAnother:"Başka cihaz eşleştir"'),
    ('done:"Done",openSettings:', 'done:"Bitti",openSettings:'),
    ('="Disconnect\\u2026"', '="Bağlantıyı Kes\\u2026"'),
    ('="Disconnect from this computer"', '="Bu bilgisayarla bağlantıyı kes"'),
    ('="Disconnect from all computers"', '="Tüm bilgisayarlarla bağlantıyı kes"'),
    ('="Allow"', '="İzin Ver"'),
    ('="Don\\u2019t allow"', '="İzin Verme"'),
    ('="It will be able to start, check, and reply to agents on this computer. Only allow it if your device shows this code:"', '="Bu bilgisayardaki ajanları başlatabilir, kontrol edebilir ve yanıtlayabilir. Yalnızca cihazınızda şu kod görünüyorsa izin verin:"'),
    ('?"Allow this device?":`Allow \\u201C${t}\\u201D?`', '?"Bu cihaza izin verilsin mi?":`\\u201C${t}\\u201D cihazına izin verilsin mi?`'),
    ('`Waiting for approval \\xB7 code ${t.code}`', '`Onay bekleniyor \\xB7 kod ${t.code}`'),
    ('?"1 device waiting for approval":`${t.count} devices waiting for approval`', '?"1 cihaz onay bekliyor":`${t.count} cihaz onay bekliyor`'),
    ('name:"Tasks",icon:', 'name:"Görevler",icon:'),
    ('headings:[void 0,"Repositories","Environments",void 0]', 'headings:[void 0,"Depolar","Ortamlar",void 0]'),
    ('title:"Add repos to this project"', 'title:"Bu projeye depo ekle"'),
    ('"aria-label":"Diff Options"', '"aria-label":"Fark Seçenekleri"'),
    ('"aria-label":"Expand visualization"', '"aria-label":"Görselleştirmeyi genişlet"'),
    ('title:"Open Project by Id"', 'title:"Kimliğe Göre Proje Aç"'),
    ('"aria-label":"Pull Request Options"', '"aria-label":"Çekme İsteği Seçenekleri"'),
    ('"Add a workspace to Cursor to see popular skills, MCPs, subagents, and commands here."', '"Burada popüler becerileri, MCP\'leri, alt ajanları ve komutları görmek için Cursor\'a bir çalışma alanı ekleyin."'),
    ('"No server-level description was provided for this MCP server."', '"Bu MCP sunucusu için sunucu düzeyinde bir açıklama sağlanmadı."'),
    ('systemDefault:"System Default"', 'systemDefault:"Sistem Varsayılanı"'),
    ('="Agent Couldn\'t Start"', '="Ajan Başlatılamadı"'),

]

REGEX_REPS = [
    # Çalışan Modeli Özeti
    (re.compile(r'children:\["New workers use ",([^\]\[]+)\]'),
     r'children:["Yeni çalışanlar ",\1," kullanır"]'),
    (re.compile(r'`Disconnect \$\{([^}]+)\} from this computer\?`'),
     r'`${\1} cihazının bu bilgisayarla bağlantısı kesilsin mi?`'),
    (re.compile(r'`Disconnect \$\{([^}]+)\} from all computers\?`'),
     r'`${\1} cihazının tüm bilgisayarlarla bağlantısı kesilsin mi?`'),
    (re.compile(r'=\s*["\']Voice chat["\']'), r'="Sesli sohbet"'),
    # Jenerik "This PC" / "This Mac" -> "Bu Bilgisayar" / "Bu Mac"
    (re.compile(r'([a-zA-Z0-9_$]+)\?"This PC":([a-zA-Z0-9_$]+)\?"This Mac":"This Computer"'),
     r'\1?"Bu Bilgisayar":\2?"Bu Mac":"Bu Bilgisayar"'),
    # Ortam Seçici Başlığı: Select Environment -> Ortam Seç
    (re.compile(r'title:([a-zA-Z0-9_$]+)\?\.title\?\?"Select Environment"'),
     r'title:\1?.title??"Ortam Seç"'),
    (re.compile(r'\{"aria-label":`\$\{([a-zA-Z0-9_$]+)\},\s*select environment`'),
     r'{"aria-label":`${\1}, ortam seç`'),
    # Depo Seçici Alt Menü Arama Kutuları
    (re.compile(r'`Search \$\{([a-zA-Z0-9_$]+)\(\)\}\.\.\.`'),
     r'"Bu Bilgisayarda ara..."'),
    (re.compile(r'`Search \$\{([a-zA-Z0-9_$]+)\.name\}\.\.\.`'),
     r'`${\1.name} içinde ara...`'),
    # Sistem Tepsisi ve Proje Seçicide "No Repo" -> "Depo Yok"
    (re.compile(r'([a-zA-Z0-9_$]+)="No Repo"'),
     r'\1="Depo Yok"'),
    (re.compile(r'([a-zA-Z0-9_$]+)="No-repo Automations"'),
     r'\1="Deposuz Otomasyonlar"'),
    # Gönderme Anahtar Kelimeleri (Submit Keywords / Voice Submit Keywords)
    (re.compile(r'([a-zA-Z0-9_$]+)\("voice","submit-keywords",\{label:"Submit Keywords"'),
     r'\1("voice","submit-keywords",{label:"Gönderme Anahtar Kelimeleri"'),
    (re.compile(r'([a-zA-Z0-9_$]+)\("chat","voice-submit-keywords",\{label:"Voice Submit Keywords"'),
     r'\1("chat","voice-submit-keywords",{label:"Sesli Gönderme Anahtar Kelimeleri"'),
    # Bağlam Ekleme (Attach) searchAliases
    (re.compile(r'searchAliases:([a-zA-Z0-9_$]+)==="Attach"\?\["File","Files"\]:void 0'),
     r'searchAliases:\1==="Ekle"?["Dosya","Dosyalar","File","Files"]:void 0'),
    # Yeni Ajan Şablonları: "New Agent in ${...}"
    (re.compile(r':`New Agent in \$\{([a-zA-Z0-9_$]+)\.displayName\}`'),
     r':`${\1.displayName} içinde Yeni Ajan`'),
    (re.compile(r':`New Agent in \$\{([a-zA-Z0-9_$]+)\.name\}`'),
     r':`${\1.name} içinde Yeni Ajan`'),
    (re.compile(r':`New Agent in \$\{([a-zA-Z0-9_$]+)\}`'),
     r':`${\1} içinde Yeni Ajan`'),
    (re.compile(r'children:"New Agent in"'),
     r'children:"Şurada Yeni Ajan: "'),
    # Tam Ekran Buton Tooltip'i
    (re.compile(r'([a-zA-Z0-9_$]+)\?"Exit Full Screen":"Enter Full Screen"'),
     r'\1?"Tam Ekrandan Çık":"Tam Ekrana Geç"'),
    # İletiyi Kopyala (copy / Copy Message)
    (re.compile(r'\{id:"copy",label:([a-zA-Z0-9_$]+)\?"Copy Message":"Copy"'),
     r'{id:"copy",label:\1?"İletiyi Kopyala":"Kopyala"'),
    # 3.34.8 Değişken-bağımsızlaştırılmış kurallar (eski gRy, Eln, oHb, SPm, V0m, XNs, X0 vb. yerine)
    (re.compile(r'function ([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+)\)\{return \2\?"Mark as Read":"Mark as Unread"\}'),
     r'function \1(\2){return \2?"Okundu Olarak İşaretle":"Okunmadı Olarak İşaretle"}'),
    (re.compile(r'\b([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),"Open"\):\1\(([a-zA-Z0-9_$]+),"Done"\)'),
     r'\1(\2,"Açık"):\1(\3,"Tamamlandı")'),
    (re.compile(r'return ([a-zA-Z0-9_$]+)>=([a-zA-Z0-9_$]+)\?`in \$\{([a-zA-Z0-9_$]+)\(\1-\2\)\}`:`\$\{\3\(\2-\1\)\} ago`'),
     r'return \1>=\2?`${\3(\1-\2)} içinde`:`${\3(\2-\1)} önce`'),
    (re.compile(r'return ([a-zA-Z0-9_$]+)<([a-zA-Z0-9_$]+)\?"just now":\1<([a-zA-Z0-9_$]+)\?`\$\{Math\.floor\(\1/\2\)\}m ago`:\1<([a-zA-Z0-9_$]+)\?`\$\{Math\.floor\(\1/\3\)\}h ago`:\1<([a-zA-Z0-9_$]+)\?`\$\{Math\.floor\(\1/\4\)\}d ago`:\1<([a-zA-Z0-9_$]+)\?`\$\{Math\.floor\(\1/\5\)\}w ago`:\1<([a-zA-Z0-9_$]+)\?`\$\{Math\.floor\(\1/\6\)\}mo ago`:`\$\{Math\.floor\(\1/\7\)\}y ago`'),
     r'return \1<\2?"az önce":\1<\3?`${Math.floor(\1/\2)} dk önce`:\1<\4?`${Math.floor(\1/\3)} sa önce`:\1<\5?`${Math.floor(\1/\4)} gün önce`:\1<\6?`${Math.floor(\1/\5)} hf önce`:\1<\7?`${Math.floor(\1/\6)} ay önce`:`${Math.floor(\1/\7)} yıl önce`'),
    (re.compile(r'([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)\?`\$\{\2\} ago`:"never marked closed"'),
     r'\1=\2?`${\2} önce`:"hiç kapatılmadı"'),
    (re.compile(r'\{(\[[a-zA-Z0-9_$]+\]):"Project Rules",(\[[a-zA-Z0-9_$]+\]):"Team Rules",(\[[a-zA-Z0-9_$]+\]):"Cursor Skills",(\[[a-zA-Z0-9_$]+\]):"User Skills",(\[[a-zA-Z0-9_$]+\]):"Workspace Skills",(\[[a-zA-Z0-9_$]+\]):"Plugin Skills",(\[[a-zA-Z0-9_$]+\]):"Other",(\[[a-zA-Z0-9_$]+\]):"Cursor MCPs",(\[[a-zA-Z0-9_$]+\]):"User MCPs",(\[[a-zA-Z0-9_$]+\]):"Team MCPs",(\[[a-zA-Z0-9_$]+\]):"Plugin MCPs",(\[[a-zA-Z0-9_$]+\]):"Other MCPs"\}'),
     r'{\1:"Proje Kuralları",\2:"Ekip Kuralları",\3:"Cursor Becerileri",\4:"Kullanıcı Becerileri",\5:"Çalışma Alanı Becerileri",\6:"Eklenti Becerileri",\7:"Diğer",\8:"Cursor MCP\'leri",\9:"Kullanıcı MCP\'leri",\g<10>:"Ekip MCP\'leri",\g<11>:"Eklenti MCP\'leri",\g<12>:"Diğer MCP\'ler"}'),
    (re.compile(r'([a-zA-Z0-9_$]+)\.inlineLabel\?\?\(([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+)\)\?"Cloud":\1\.icon===void 0'),
     r'\1.inlineLabel??(\2(\3)?"Bulut":\1.icon===void 0'),
    (re.compile(r'([a-zA-Z0-9_$]+)="New subagent"'), r'\1="Yeni alt ajan"'),
    (re.compile(r'([a-zA-Z0-9_$]+)="Resuming subagent"'), r'\1="Alt ajan sürdürülüyor"'),
    (re.compile(r',title:([a-zA-Z0-9_$]+)\(3838,"Clear All Notifications"\)'), r',title:\1(3838,"Tüm Bildirimleri Temizle")'),
    (re.compile(r',title:([a-zA-Z0-9_$]+)\(3840,"Hide Notifications"\)'), r',title:\1(3840,"Bildirimleri Gizle")'),
    (re.compile(r'([a-zA-Z0-9_$]+)\.action==="create_command"\?"Create Command":"Manage Commands"'),
     r'\1.action==="create_command"?"Komut Oluştur":"Komutları Yönet"'),
    (re.compile(r'([a-zA-Z0-9_$]+)=([a-zA-Z0-9_$]+)===void 0\?"Summarize your changes\.\.\.":\2'),
     r'\1=\2===void 0?"Değişikliklerinizi özetleyin...":\2'),
    (re.compile(r'([a-zA-Z0-9_$]+)\.canSteer\?"Sends now, interrupting the agent":"Şimdi gönder"'),
     r'\1.canSteer?"Ajanı keserek hemen gönderir":"Şimdi gönder"'),
    (re.compile(r'([a-zA-Z0-9_$]+)\?"Name or email":"Invite teammates"'),
     r'\1?"Ad veya e-posta":"Takım arkadaşlarını davet et"'),
    (re.compile(r'children:([a-zA-Z0-9_$]+)\(([a-zA-Z0-9_$]+),\{children:"Owner"\}\)'),
     r'children:\1(\2,{children:"Sahip"})'),
    (re.compile(r'([a-zA-Z0-9_$]+)="Side Chat"'), r'\1="Yan Sohbet"'),
    (re.compile(r'([a-zA-Z0-9_$]+)="New Side Chat"'), r'\1="Yeni Yan Sohbet"'),
    (re.compile(r'case ([a-zA-Z0-9_$.]+)\.SideChat:return"Side Chat"'),
     r'case \1.SideChat:return"Yan Sohbet"'),
    (re.compile(r'([a-zA-Z0-9_$]+)\(11631,"Side Chat"\)'), r'\1(11631,"Yan Sohbet")'),
    (re.compile(r'([a-zA-Z0-9_$]+)\(11632,"Side Chat"\)'), r'\1(11632,"Yan Sohbet")'),
    (re.compile(r'children:\["Browse",([a-zA-Z0-9_$]+)\(" Marketplace"\)\]'),
     r'children:[\1("Pazar Yerine "),"Göz At"]'),
    (re.compile(r'unlabeled:([a-zA-Z0-9_$]+)=>`Microphone \$\{\1\}`'),
     r'unlabeled:\1=>`Mikrofon ${\1}`'),
    (re.compile(r'([a-zA-Z0-9_$]+)="Coordinator effort"'), r'\1="Composer Düşünme Düzeyi"'),
    (re.compile(r'([a-zA-Z0-9_$]+)\("Chat is being migrated","This chat is currently being migrated into the local agent service\. Wait a moment and try sending your message again\."\)'),
     r'\1("Sohbet taşınıyor","Bu sohbet şu anda yerel ajan hizmetine taşınıyor. Kısa bir süre bekleyip mesajınızı tekrar göndermeyi deneyin.")'),
]


_GENERIC_IDENTIFIERS = {'children', 'displayName', 'function', 'return', 'searchAliases', 'className', 'aria-label', 'unlabeled', 'action'}


def _extract_anchor(pattern):
    # Önce tırnak/ters tırnak içindeki nadir değişmezleri ara
    clean = pattern.replace(r'\.', '.').replace(r'\?', '?').replace(r'\(', '(').replace(r'\)', ')').replace(r'\"', '"')
    quoted = re.findall(r'["`]([A-Za-z][^"`\\${}\[\]()]{3,})["`]', clean)
    quoted = [q for q in quoted if 'a-zA-Z' not in q and q not in _GENERIC_IDENTIFIERS]
    if quoted:
        return max(quoted, key=len)
    lits = re.findall(r'[A-Za-z][A-Za-z0-9_ .-]{4,}', clean)
    lits = [l for l in lits if 'a-zA-Z' not in l and l not in _GENERIC_IDENTIFIERS]
    return max(lits, key=len) if lits else None


def _fast_subn(pat, rep, text):
    anc = _extract_anchor(pat.pattern)
    if anc:
        if anc not in text:
            return text, 0
        intervals = []
        pos = 0
        alen = len(anc)
        slen = len(text)
        while True:
            idx = text.find(anc, pos)
            if idx == -1:
                break
            ws = max(0, idx - 180)
            we = min(slen, idx + alen + 320)
            if intervals and ws <= intervals[-1][1]:
                intervals[-1] = (intervals[-1][0], max(intervals[-1][1], we))
            else:
                intervals.append((ws, we))
            pos = idx + alen
        if not intervals:
            return text, 0
        out = []
        last = 0
        cnt = 0
        for ws, we in intervals:
            out.append(text[last:ws])
            seg, c = pat.subn(rep, text[ws:we])
            out.append(seg)
            cnt += c
            last = we
        out.append(text[last:])
        return ''.join(out), cnt
    return pat.subn(rep, text)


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


_REPS_BUCKETS = None


def _get_reps_matcher():
    global _REPS_BUCKETS
    if _REPS_BUCKETS is not None:
        return _REPS_BUCKETS
    buckets = {'"': {}, '`': {}, '{': {}, 'case': {}, 'prop': {}, 'other': {}}
    for a, b in REPS:
        if a[0] == '"':
            key = '"'
        elif a[0] == '`':
            key = '`'
        elif a[0] == '{':
            key = '{'
        elif a.startswith('case"'):
            key = 'case'
        elif re.match(r'^(?:label|title|children|description|placeholder|action|ariaLabel|tooltip|value|variant|role|doneAction):', a):
            key = 'prop'
        else:
            key = 'other'
        buckets[key].setdefault(a, b)
    compiled = []
    for key in ('"', '`', '{', 'case', 'prop', 'other'):
        mp = buckets[key]
        if mp:
            compiled.append((mp, _build_trie_regex(mp.keys())))
    _REPS_BUCKETS = compiled
    return _REPS_BUCKETS


def patch_text(s):
    n = 0
    for pat, rep in REGEX_REPS:
        s, c = _fast_subn(pat, rep, s)
        n += c
    for mp, rx in _get_reps_matcher():
        hits = [0]

        def _repl(m, _mp=mp, _h=hits):
            _h[0] += 1
            return _mp[m.group(0)]

        s = rx.sub(_repl, s)
        n += hits[0]
    return s, n


if __name__ == '__main__':
    for fname in ['workbench.desktop.main.js', 'workbench.glass.main.js']:
        s = io.open(fname, encoding='utf-8').read()
        s, n = patch_text(s)
        io.open(fname, 'w', encoding='utf-8', newline='').write(s)
        print(fname, 'degisim:', n)
