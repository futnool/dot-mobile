# DOT Mobile — GitHub ile APK oluşturma

Bu ZIP **kaynak projedir, hazır APK değildir**. Android SDK/Gradle derlemesi burada test edilmedi. GitHub Actions otomatik APK derlemesi deneyecek; bağımlılık veya Android uyumluluk hatası çıkabilir.

## GitHub web arayüzüyle (Android Studio gerekmez)
1. GitHub > New repository > `dot-mobile` > Public/Private > Create.
2. Repo > Add file > Upload files. ZIP'i bilgisayarda çıkart; **DOT_Mobile_GitHub_APK klasörünün içindeki dosyaları** repo köküne yükle (gizli `.github` klasörü dahil). `app`, `build.gradle.kts`, `settings.gradle.kts` kökte görünmeli.
3. `.github/workflows/android-apk.yml` gizli klasörünü de yüklediğinden emin ol. GitHub web arayüzünde gizli klasör yüklemek zor gelirse proje klasöründe `git init`, `git add .`, `git commit -m "DOT Mobile"` ve GitHub Desktop ile Publish repository kullan.
4. GitHub repo > Actions > DOT Mobile APK > Run workflow.
5. Yeşil tik oluşursa build sayfasının altındaki Artifacts > DOT-Mobile-APK dosyasını indir.
6. ZIP içindeki `app-debug.apk` dosyasını telefonuna gönderip yükle.

**Not:** GitHub Actions loglarında derleme hatası varsa APK üretilmez; hatayı paylaş. Instagram, TikTok, YouTube, X ve hikaye/galeri özellikleri kaynak kodda bulunur fakat gerçek cihazda doğrulanmadı. Bazı servisler oturum veya erişim kısıtlaması uygular. Yalnızca indirmeye yetkili olduğun içerikleri indir.
