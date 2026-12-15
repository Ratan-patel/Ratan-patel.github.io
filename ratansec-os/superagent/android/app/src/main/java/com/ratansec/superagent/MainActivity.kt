package com.ratansec.superagent

import android.annotation.SuppressLint
import android.app.AlertDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.drawable.ColorDrawable
import android.net.Uri
import android.os.Bundle
import android.text.InputType
import android.view.ViewGroup
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity

/**
 * RatanSec Super Agent — Android shell (v2.0).
 *
 * App ek secure WebView hai jo aapke self-hosted Super Agent server ko kholta hai.
 * Bundled offline web console (assets/web/mobile.html & connect.html) ko local asset
 * interceptor ke through serve kiya jata hai taaki offline setup/demo bhi seamlessly chale.
 */
class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private lateinit var loadingBar: ProgressBar
    private val prefs by lazy { getSharedPreferences("superagent", MODE_PRIVATE) }
    private val localHost = "appassets.androidplatform.net"
    private val localOrigin = "https://$localHost"
    private val localConsole = "$localOrigin/assets/web/mobile.html"

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#05070D"))
            layoutParams = ViewGroup.LayoutParams(MATCH, MATCH)
        }

        loadingBar = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            isIndeterminate = true
            visibility = android.view.View.GONE
        }

        webView = WebView(this).apply {
            layoutParams = LinearLayout.LayoutParams(MATCH, 0, 1f)
            setBackgroundColor(Color.parseColor("#05070D"))
            settings.apply {
                javaScriptEnabled = true
                domStorageEnabled = true
                databaseEnabled = true
                allowFileAccess = false
                allowContentAccess = false
                mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
                cacheMode = WebSettings.LOAD_DEFAULT
                userAgentString = "$userAgentString RatanSecSuperAgent/${BuildConfig.VERSION_NAME}"
                mediaPlaybackRequiresUserGesture = true
                setSupportZoom(false)
            }
            addJavascriptInterface(Bridge(), "AndroidAgent")
            webViewClient = object : WebViewClient() {
                override fun shouldInterceptRequest(
                    view: WebView,
                    request: WebResourceRequest
                ): WebResourceResponse? {
                    return serveLocalAsset(request.url) ?: super.shouldInterceptRequest(view, request)
                }

                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    val url = request.url.toString()
                    val host = request.url.host ?: ""
                    if (!host.equals(localHost, ignoreCase = true) && !isAgentHost(url)) {
                        startActivity(Intent(Intent.ACTION_VIEW, request.url))
                        return true
                    }
                    return false
                }

                override fun onPageFinished(view: WebView, url: String) {
                    super.onPageFinished(view, url)
                    loadingBar.visibility = android.view.View.GONE
                }

                override fun onReceivedError(
                    view: WebView,
                    request: WebResourceRequest,
                    error: WebResourceError
                ) {
                    super.onReceivedError(view, request, error)
                    if (request.isForMainFrame && !request.url.host.equals(localHost, ignoreCase = true)) {
                        showConnectError()
                    }
                }
            }
            webChromeClient = object : WebChromeClient() {
                override fun onProgressChanged(view: WebView, newProgress: Int) {
                    loadingBar.progress = newProgress
                    loadingBar.visibility = if (newProgress in 1..99) {
                        android.view.View.VISIBLE
                    } else {
                        android.view.View.GONE
                    }
                }
            }
        }

        root.addView(loadingBar)
        root.addView(webView)
        setContentView(root)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                } else {
                    isEnabled = false
                    onBackPressedDispatcher.onBackPressed()
                }
            }
        })

        handleDeepLink(intent)
        val saved = prefs.getString("server", null)
        if (!saved.isNullOrBlank()) {
            openServer(saved)
        } else {
            loadConsole()
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (handleDeepLink(intent)) {
            val saved = prefs.getString("server", null)
            if (!saved.isNullOrBlank()) openServer(saved)
        }
    }

    private fun handleDeepLink(intent: Intent?): Boolean {
        val data: Uri = intent?.data ?: return false
        val server = data.getQueryParameter("server") ?: return false
        val token = data.getQueryParameter("token")
        prefs.edit().putString("server", normalizeBase(server)).apply()
        if (!token.isNullOrBlank()) prefs.edit().putString("token", token).apply()
        return true
    }

    private fun serveLocalAsset(uri: Uri): WebResourceResponse? {
        if (!"https".equals(uri.scheme, ignoreCase = true) || !localHost.equals(uri.host, ignoreCase = true)) {
            return null
        }
        val rawPath = (uri.path ?: "").removePrefix("/")
        val relPath = when {
            rawPath.startsWith("assets/") -> rawPath.removePrefix("assets/")
            rawPath.isNotEmpty() -> rawPath
            else -> "web/mobile.html"
        }
        if (relPath.contains("..") || relPath.contains("\\") || relPath.isEmpty()) {
            return null
        }
        val mime = when {
            relPath.endsWith(".html", ignoreCase = true) -> "text/html"
            relPath.endsWith(".js", ignoreCase = true) -> "application/javascript"
            relPath.endsWith(".css", ignoreCase = true) -> "text/css"
            relPath.endsWith(".json", ignoreCase = true) || relPath.endsWith(".webmanifest", ignoreCase = true) -> "application/json"
            relPath.endsWith(".svg", ignoreCase = true) -> "image/svg+xml"
            relPath.endsWith(".png", ignoreCase = true) -> "image/png"
            else -> "application/octet-stream"
        }
        return try {
            WebResourceResponse(mime, "UTF-8", assets.open(relPath))
        } catch (_: Exception) {
            null
        }
    }

    private fun loadConsole(demo: Boolean = false) {
        val target = if (demo) "$localConsole?demo=1" else localConsole
        webView.loadUrl(target)
    }

    private fun normalizeBase(raw: String): String {
        var s = raw.trim()
        if (s.isEmpty()) return ""
        if (!s.startsWith("http://") && !s.startsWith("https://")) {
            s = if (s.startsWith("localhost") || s.startsWith("127.") || s.startsWith("10.") ||
                s.startsWith("192.168.") || s.contains(":8") || s.contains(":3")
            ) "http://$s" else "https://$s"
        }
        s = s.trimEnd('/')
        if (s.endsWith("/mobile.html")) s = s.removeSuffix("/mobile.html")
        if (s.endsWith("/mobile")) s = s.removeSuffix("/mobile")
        return s
    }

    private fun normalizeServer(raw: String): String {
        val base = normalizeBase(raw)
        return if (base.isEmpty()) "" else "$base/mobile"
    }

    private fun openServer(raw: String) {
        val url = normalizeServer(raw)
        if (url.isEmpty()) return
        val token = prefs.getString("token", "") ?: ""
        val full = if (token.isNotBlank()) "$url?token=${Uri.encode(token)}" else url
        webView.loadUrl(full)
    }

    private fun effectivePort(uri: Uri): Int {
        if (uri.port != -1) return uri.port
        return if ("https".equals(uri.scheme, ignoreCase = true)) 443 else 80
    }

    private fun isAgentHost(url: String): Boolean {
        val saved = prefs.getString("server", null) ?: return false
        val savedBase = normalizeBase(saved)
        if (savedBase.isEmpty()) return false
        val savedUri = Uri.parse(savedBase)
        val reqUri = Uri.parse(url)
        return savedUri.scheme.equals(reqUri.scheme, ignoreCase = true) &&
            savedUri.host.equals(reqUri.host, ignoreCase = true) &&
            effectivePort(savedUri) == effectivePort(reqUri)
    }

    private fun showConnectError() {
        AlertDialog.Builder(this)
            .setTitle("Connect nahi ho paya")
            .setMessage(
                "Server address check karo.\n\n" +
                    "· Laptop/VPS par: uvicorn superagent.webui:app --host 0.0.0.0 --port 8000\n" +
                    "· Phone aur server same Wi-Fi par hone chahiye\n" +
                    "· URL: http://192.168.x.x:8000"
            )
            .setPositiveButton("Demo Console") { _, _ -> loadConsole(demo = true) }
            .setNegativeButton("Settings") { _, _ -> showSetup() }
            .setNeutralButton("Close") { _, _ -> finish() }
            .show()
    }

    /** Server + token ka setup dialog (dark-themed for contrast). */
    private fun showSetup() {
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#0B1220"))
            setPadding(48, 32, 48, 16)
        }
        val serverInput = EditText(this).apply {
            hint = "http://192.168.1.5:8000"
            inputType = InputType.TYPE_TEXT_VARIATION_URI
            setText(prefs.getString("server", ""))
            setTextColor(Color.parseColor("#E6EDF7"))
            setHintTextColor(Color.parseColor("#6D7F99"))
        }
        val tokenInput = EditText(this).apply {
            hint = "SUPERAGENT_MOBILE_TOKEN"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            setText(prefs.getString("token", ""))
            setTextColor(Color.parseColor("#E6EDF7"))
            setHintTextColor(Color.parseColor("#6D7F99"))
        }
        layout.addView(TextView(this).apply {
            text = "Server URL"
            setTextColor(Color.parseColor("#8B9BB4"))
            textSize = 12f
        })
        layout.addView(serverInput)
        layout.addView(TextView(this).apply {
            text = "\nMobile token (SUPERAGENT_MOBILE_TOKEN)"
            setTextColor(Color.parseColor("#8B9BB4"))
            textSize = 12f
        })
        layout.addView(tokenInput)

        val dialog = AlertDialog.Builder(this)
            .setTitle("Super Agent connect karo")
            .setView(layout)
            .setPositiveButton("Connect") { _, _ ->
                val server = normalizeBase(serverInput.text.toString())
                val token = tokenInput.text.toString().trim()
                prefs.edit().putString("server", server).putString("token", token).apply()
                if (server.isBlank()) {
                    Toast.makeText(this, "Server URL daalo", Toast.LENGTH_SHORT).show()
                } else {
                    openServer(server)
                }
            }
            .setNeutralButton("Demo console") { _, _ ->
                prefs.edit().putString("server", "").apply()
                loadConsole(demo = true)
            }
            .setNegativeButton("Cancel", null)
            .create()
        dialog.window?.setBackgroundDrawable(ColorDrawable(Color.parseColor("#0B1220")))
        dialog.show()
    }

    /** JS bridge: console ke menu se native setup / config persistence. */
    inner class Bridge {
        @JavascriptInterface
        fun setup() = runOnUiThread { showSetup() }

        @JavascriptInterface
        fun serverUrl(): String = prefs.getString("server", "") ?: ""

        @JavascriptInterface
        fun saveConfig(server: String, token: String) {
            val cleanServer = normalizeBase(server)
            val edit = prefs.edit().putString("server", cleanServer)
            if (token.isNotBlank()) {
                edit.putString("token", token.trim())
            } else if (cleanServer.isEmpty()) {
                edit.remove("token")
            }
            edit.apply()
        }

        @JavascriptInterface
        fun versionName(): String = BuildConfig.VERSION_NAME

        @JavascriptInterface
        fun copyToClipboard(text: String) = runOnUiThread {
            val cb = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            cb.setPrimaryClip(ClipData.newPlainText("RatanSec SuperAgent", text))
            Toast.makeText(this@MainActivity, "Copied", Toast.LENGTH_SHORT).show()
        }

        @JavascriptInterface
        fun reload() = runOnUiThread { webView.reload() }

        @JavascriptInterface
        fun toast(message: String) = runOnUiThread {
            Toast.makeText(this@MainActivity, message, Toast.LENGTH_SHORT).show()
        }
    }

    companion object {
        private const val MATCH = ViewGroup.LayoutParams.MATCH_PARENT
    }
}
