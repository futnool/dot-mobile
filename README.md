# DOT Mobile v4.0 (Android)

Bağımsız Android indirme uygulaması. Instagram gönderi/galeri/hikâye, TikTok, YouTube ve X için yt-dlp / Instaloader kullanır. Erişim ve platform değişiklikleri nedeniyle her bağlantı garanti değildir.

## GitHub ile APK

Bu klasörün **içindekileri** GitHub deponun köküne yükle (app/, .github/, build.gradle.kts vb.). `.github/workflows/build-apk.yml` otomatik olarak debug APK oluşturmayı dener. Actions > son başarılı çalışma > Artifacts > DOT-Mobile-APK. ZIP içindeki app-debug.apk telefonuna kurulur.

Önemli: GitHub üzerindeki önceki .github/workflows dosyalarını sil veya devre dışı bırak; aynı projede iki iş akışı olmasın. Android APK gerçek cihazda henüz doğrulanmadı.

Yeni: Java/Kotlin 17 hedefi, paylaş menüsü, pano yapıştırma, indirme geçmişi, tema seçenekleri, indirme ilerleme bilgisi, Android İndirilenler açma, Instagram oturum/hikâye. MP3 dönüştürme ve fotoğraf önizleme henüz yok.


## Karakter simgesi
Gonderilen anime gorselinden Android launcher ikonlari mipmap klasorlerine eklendi. AndroidManifest.xml ikon referanslari guncellendi. Orijinal karakter gorseli app/src/main/assets/dot_character.jpg icinde bulunur. Acilis ekrani henuz degistirilmedi.


## v4.1
- Bağlantı alanının yanında tek dokunuşla Yapıştır butonu.
- Instagram/TikTok/YouTube Shorts/X bağlantı türünü otomatik gösterir.
- YouTube Shorts indirmeleri mevcut yt-dlp motoru ile işlenir.
- Instagram hikâye URL desteği denemesi ve oturumla erişilebilen aktif hikâyeleri listeleme.
- Hikâye indirmesi tamamlanınca ayrı başarı bildirimi.
- Platformlar oturum, erişim ve hız kısıtlaması uygulayabilir. Gerçek cihazda henüz test edilmedi.

## v4.2 RedNote (Xiaohongshu)
- RedNote ve xhslink.com URL'leri otomatik algılanır.
- Herkese açık fotoğraf/video gönderileri mevcut yt-dlp üzerinden denenir; platformun extractor desteği ve erişim izinleri belirleyicidir.
- RedNote çoklu fotoğraf gönderilerinin tamamını indirme henüz doğrulanmadı; bu bir garanti değildir.
- GitHub Actions ve Android telefonda gerçek RedNote bağlantılarıyla test gereklidir.
- Önceki v4.1 paketindeki yanlış chaquopy compileOptions/kotlinOptions blokları kaldırıldı.
