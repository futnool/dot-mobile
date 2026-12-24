package com.dot.mobile

import android.app.Activity
import android.app.Dialog
import android.app.DownloadManager
import android.webkit.CookieManager
import android.webkit.URLUtil
import android.webkit.WebChromeClient
import android.webkit.DownloadListener
import android.widget.LinearLayout
import android.widget.Button
import android.widget.TextView
import android.graphics.Color
import android.net.Uri
import android.content.Intent
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.ContentValues
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.webkit.WebViewClient
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject
import java.io.File
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class MainActivity : Activity() {
    private lateinit var web: WebView
    private val worker = Executors.newSingleThreadExecutor()
    private val ticker = Executors.newSingleThreadScheduledExecutor()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        web = WebView(this)
        web.settings.javaScriptEnabled = true
        web.settings.domStorageEnabled = true
        web.webViewClient = WebViewClient()
        web.addJavascriptInterface(Bridge(), "DOT")
        setContentView(web)
        web.loadUrl("file:///android_asset/index.html")
        ticker.scheduleAtFixedRate({
            try {
                if (Python.isStarted()) {
                    val status = Python.getInstance().getModule("downloader").callAttr("progress").toString()
                    notifyJs("progress", status)
                }
            } catch (_: Exception) { }
        }, 1, 1, TimeUnit.SECONDS)
        handleSharedText(intent)
    }

    private fun handleSharedText(incoming: Intent?) {
        if (incoming?.action == Intent.ACTION_SEND && incoming.type == "text/plain") {
            val shared = incoming.getStringExtra(Intent.EXTRA_TEXT) ?: return
            web.postDelayed({ notifyJs("shared", shared) }, 600)
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleSharedText(intent)
    }

    private fun notifyJs(event: String, payload: String) {
        runOnUiThread {
            web.evaluateJavascript("window.onNative(${JSONObject.quote(event)},${JSONObject.quote(payload)})", null)
        }
    }

    private fun copyToDownloads(file: File): String {
        val name = file.name.replace(Regex("[^a-zA-Z0-9._() -]"), "_")
        val values = ContentValues().apply {
            put(MediaStore.Downloads.DISPLAY_NAME, name)
            put(MediaStore.Downloads.MIME_TYPE, when(file.extension.lowercase()) {
                "mp4" -> "video/mp4"; "mp3" -> "audio/mpeg"; "m4a" -> "audio/mp4"
                "webm" -> "video/webm"; "jpg", "jpeg" -> "image/jpeg"
                "png" -> "image/png"; else -> "application/octet-stream"
            })
            put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/DOT")
            put(MediaStore.Downloads.IS_PENDING, 1)
        }
        val uri = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
            ?: error("Android indirme kaydı oluşturulamadı")
        try {
            contentResolver.openOutputStream(uri)?.use { output -> file.inputStream().use { it.copyTo(output) } }
                ?: error("Dosya yazılamadı")
            values.clear()
            values.put(MediaStore.Downloads.IS_PENDING, 0)
            contentResolver.update(uri, values, null, null)
            return name
        } catch (e: Exception) {
            contentResolver.delete(uri, null, null)
            throw e
        }
    }

    private fun showStoryBrowser(site: String, platform: String) {
        val dialog = Dialog(this, android.R.style.Theme_Material_NoActionBar_Fullscreen)
        val layout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(17, 12, 28)) }
        val close = Button(this).apply {
            text = "← DOT / BÜNO'ya dön"
            setOnClickListener { dialog.dismiss() }
        }
        val notice = TextView(this).apply {
            text = "Kullanıcı adı panoya kopyalandı. Siteye yapıştırıp ara. CAPTCHA çıkarsa dokunarak tamamla. Bu sayfa üçüncü taraf hizmettir."
            setTextColor(Color.WHITE)
            setPadding(18, 10, 18, 10)
        }
        val browser = WebView(this)
        browser.settings.javaScriptEnabled = true
        browser.settings.domStorageEnabled = true
        browser.settings.javaScriptCanOpenWindowsAutomatically = false
        browser.settings.setSupportMultipleWindows(false)
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(browser, true)
        browser.webChromeClient = WebChromeClient()
        browser.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: android.webkit.WebResourceRequest?): Boolean {
                val url = request?.url ?: return true
                return url.scheme !in listOf("https", "http")
            }
        }
        browser.setDownloadListener { url, userAgent, contentDisposition, mimeType, _ ->
            try {
                val uri = Uri.parse(url)
                if (uri.scheme != "https" && uri.scheme != "http") throw IllegalArgumentException("Desteklenmeyen bağlantı")
                val name = URLUtil.guessFileName(url, contentDisposition, mimeType)
                val req = DownloadManager.Request(uri)
                    .setTitle(name)
                    .setMimeType(mimeType ?: "application/octet-stream")
                    .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                    .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "DOT/" + name)
                req.addRequestHeader("User-Agent", userAgent ?: "Mozilla/5.0")
                val cookies = CookieManager.getInstance().getCookie(url)
                if (!cookies.isNullOrBlank()) req.addRequestHeader("Cookie", cookies)
                val manager = getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
                manager.enqueue(req)
                notifyJs("ig", "⬇️ İndirme başlatıldı: " + name)
            } catch (e: Exception) {
                notifyJs("igError", "İndirme başlatılamadı: " + (e.message ?: "Bilinmeyen hata"))
            }
        }
        layout.addView(close)
        layout.addView(notice)
        layout.addView(browser, LinearLayout.LayoutParams(-1, 0, 1f))
        dialog.setContentView(layout)
        dialog.setOnDismissListener { browser.stopLoading(); browser.destroy() }
        dialog.show()
        browser.loadUrl(site)
    }

    inner class Bridge {
        @JavascriptInterface fun pasteRednoteClipboard() {
            runOnUiThread {
                val clip = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                val value = clip.primaryClip?.getItemAt(0)?.coerceToText(this@MainActivity)?.toString() ?: ""
                notifyJs("rednotePaste", value)
            }
        }
        @JavascriptInterface fun openRednoteHelper(link: String) {
            runOnUiThread {
                try {
                    val parsed = Uri.parse(link.trim())
                    val host = (parsed.host ?: "").lowercase()
                    val valid = listOf("rednote.com", "xiaohongshu.com", "xhslink.com")
                        .any { host == it || host.endsWith(".$it") }
                    if (parsed.scheme !in listOf("https", "http") || !valid) {
                        notifyJs("error", "Geçersiz RedNote bağlantısı")
                        return@runOnUiThread
                    }
                    val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                    clipboard.setPrimaryClip(ClipData.newPlainText("RedNote", link.trim()))
                    startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://dy.kukutool.com/rednote-downloader")))
                } catch (e: Exception) {
                    notifyJs("error", "Web çözümleyici açılamadı: " + (e.message ?: "Bilinmeyen hata"))
                }
            }
        }
        @JavascriptInterface fun openStoryHelper(platform: String, username: String) {
            runOnUiThread {
                try {
                    if (platform !in listOf("instagram", "tiktok") || !username.matches(Regex("[a-zA-Z0-9._]{2,32}"))) {
                        notifyJs("igError", "Geçersiz kullanıcı adı veya platform")
                        return@runOnUiThread
                    }
                    val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                    clipboard.setPrimaryClip(ClipData.newPlainText("DOT kullanıcı adı", username))
                    val site = if (platform == "instagram") "https://www.storysaver.net/tr" else "https://ssstik.io/tr/download-tiktok-stories"
                    showStoryBrowser(site, platform)
                } catch (e: Exception) {
                    notifyJs("igError", "Uygulama içi çözümleyici açılamadı: " + (e.message ?: "Bilinmeyen hata"))
                }
            }
        }
        @JavascriptInterface fun pasteClipboard() {
            runOnUiThread {
                val clip = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                val text = clip.primaryClip?.getItemAt(0)?.coerceToText(this@MainActivity)?.toString() ?: ""
                notifyJs("shared", text)
            }
        }
        @JavascriptInterface fun openDownloads() {
            runOnUiThread {
                try {
                    startActivity(Intent("android.intent.action.VIEW_DOWNLOADS"))
                } catch (_: Exception) {
                    notifyJs("error", "İndirilenler uygulaması açılamadı. Dosyalar > İndirilenler > DOT klasörüne bak.")
                }
            }
        }
        @JavascriptInterface fun tiktokStories(username: String) {
            worker.execute {
                try {
                    if (!Python.isStarted()) Python.start(AndroidPlatform(this@MainActivity))
                    val py = Python.getInstance().getModule("downloader")
                    notifyJs("tiktokStories", py.callAttr("tiktok_stories", username).toString())
                } catch (e: Exception) {
                    notifyJs("tiktokStoryError", (e.message ?: e.toString()).take(500))
                }
            }
        }
        @JavascriptInterface fun tiktokStoryDownload(id: String) {
            worker.execute {
                try {
                    if (!Python.isStarted()) Python.start(AndroidPlatform(this@MainActivity))
                    val py = Python.getInstance().getModule("downloader")
                    val folder = File(cacheDir, "dot_downloads").apply { mkdirs() }
                    val paths = py.callAttr("download_tiktok_story", id, folder.absolutePath).asList()
                    val names = paths.map { path ->
                        val file = File(path.toString())
                        val name = copyToDownloads(file)
                        file.delete()
                        name
                    }
                    notifyJs("tiktokStoryDone", names.joinToString("\n"))
                } catch (e: Exception) {
                    notifyJs("tiktokStoryError", (e.message ?: e.toString()).take(500))
                }
            }
        }
        @JavascriptInterface fun instagramStories(username: String) {
            worker.execute {
                try {
                    if (!Python.isStarted()) Python.start(AndroidPlatform(this@MainActivity))
                    val py = Python.getInstance().getModule("downloader")
                    notifyJs("stories", py.callAttr("stories", username).toString())
                } catch (e: Exception) { notifyJs("igError", (e.message ?: e.toString()).take(500)) }
            }
        }
        @JavascriptInterface fun instagramStoryDownload(id: String) {
            worker.execute {
                try {
                    val py = Python.getInstance().getModule("downloader")
                    val folder = File(cacheDir, "dot_downloads").apply { mkdirs() }
                    val paths = py.callAttr("download_story", id, folder.absolutePath).asList()
                    val names = paths.map { path ->
                        val file = File(path.toString())
                        val name = copyToDownloads(file)
                        file.delete()
                        name
                    }
                    notifyJs("storyDone", names.joinToString("\n"))
                } catch (e: Exception) { notifyJs("igError", (e.message ?: e.toString()).take(500)) }
            }
        }
        @JavascriptInterface fun start(url: String, mode: String, gallery: String) {
            worker.execute {
                try {
                    val parsed = android.net.Uri.parse(url.trim())
                    if (parsed.scheme !in listOf("https", "http") || parsed.host.isNullOrBlank()) {
                        error("Geçerli bir internet bağlantısı gir")
                    }
                    notifyJs("status", "Bağlantı analiz ediliyor ve indiriliyor…")
                    if (!Python.isStarted()) Python.start(AndroidPlatform(this@MainActivity))
                    val py = Python.getInstance().getModule("downloader")
                    val folder = File(cacheDir, "dot_downloads").apply { mkdirs() }
                    val output = py.callAttr("download", url.trim(), mode, gallery, folder.absolutePath)
                    val paths = output.asList().map { it.toString() }
                    if (paths.isEmpty()) error("İndirilebilir dosya bulunamadı")
                    val names = paths.map { path ->
                        val file = File(path)
                        val saved = copyToDownloads(file)
                        file.delete()
                        saved
                    }
                    notifyJs("done", names.joinToString("\n"))
                } catch (e: Exception) {
                    notifyJs("error", (e.message ?: e.toString()).take(500))
                }
            }
        }
    }

    override fun onDestroy() {
        ticker.shutdownNow()
        worker.shutdown()
        super.onDestroy()
    }
}
