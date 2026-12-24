# DOT / BÜNO v4.9 — Hikâye Merkezi

- Hikâyeler sayfasındaki Instagram giriş, şifre ve iki aşamalı doğrulama alanları kaldırıldı.
- Instagram ve TikTok kullanıcı adıyla mevcut yerel arama korunur.
- Girişsiz web alternatifi: Instagram StorySaver.net/tr, TikTok ssstik.io/tr/download-tiktok-stories.
- Web alternatifi kullanıcı adını panoya kopyalar ve siteyi dış tarayıcıda açar. Üçüncü taraf sitelerin özel API'lerine entegrasyon **yoktur**; sonuçlar uygulamaya otomatik aktarılmaz.
- Instagram/TikTok girişsiz hikâye aramasının başarı oranı platform erişimine bağlıdır. Gerçek Android APK testi yapılmadı.
- Önceki v4.8 ikon, açılış görseli, Pinterest ve diğer bölümler korundu.

GitHub'a ZIP içeriğini mevcut depo köküne yükleyin, Actions iş akışından APK oluşturun.


## v4.9.1 — uygulama içi hikâye çözümleyici
StorySaver ve SSSTik artık harici tarayıcı yerine uygulama içi WebView ile açılır. Kullanıcı adı panoya kopyalanır, CAPTCHA kullanıcı tarafından tamamlanır. WebView indirme bağlantılarını Android DownloadManager'a yönlendirir. Bu sürüm **otomatik arka plan hikâye çıkarma / sonuçları yerel DOT kartlarına aktarma** özelliği sunmaz; üçüncü taraf sitelerin CAPTCHA, güvenlik ve erişim kuralları geçerlidir. Android derlemesi ve gerçek cihaz doğrulaması yapılmadı.


## v4.9.2 — Doğrudan TikTok Hikâyeleri (deneysel)
- TikTok hikâyelerinde SSSTik veya WebView açılmaz: `gallery-dl` Python çıkarıcısı `https://www.tiktok.com/@KULLANICI/stories` adresini doğrudan çözümler.
- Çıkarılan medya bağlantıları DOT içinde listelenir ve seçilen hikâye Android İndirilenler/DOT klasörüne kaydedilir.
- `gallery-dl>=1.31.0` Chaquopy bağımlılığı eklendi. Android Gradle build ve gerçek TikTok ağ testi **bu ortamda çalıştırılamadı**.
- TikTok'un 403/anti-bot engelleri, URL süre sonu, bölgesel kısıtlar ve bazı video biçimleri nedeniyle tüm hesaplarda çalışması garanti edilmez.
- Instagram hikâyeleri ve diğer uygulama özellikleri önceki sürümdeki durumundadır.
