# DOT / BÜNO v4.9.3 — TikTok HTTP 403 düzeltme denemesi

v4.9.2 üzerine hazırlanmıştır.

- TikTok hikâye indirmesi artık ayrı, çıplak `requests.get` yerine gallery-dl çıkarıcısının kendi HTTP oturumunu kullanır.
- 401/403 alınırsa hikâye bağlantısı yeniden çözülür ve yalnızca bir kez tekrar denenir.
- Uzun, geçici TikTok CDN URL'leri kullanıcıya hata metni olarak gösterilmez.
- Önceki özellikler ve kullanıcı arayüzü korunur.

**Sınırlar:** Gerçek Android APK derlemesi veya canlı TikTok indirme testi bu ortamda yapılmadı. TikTok'un erişim politikaları 403 döndürmeye devam edebilir. Ayrıca gallery-dl sürümüne göre oturum davranışı değişebilir.

## Kurulum
ZIP içindeki dosyaları mevcut `dot-mobile` GitHub deposunun köküne yükleyin. GitHub Actions üzerinden APK oluşturun.
