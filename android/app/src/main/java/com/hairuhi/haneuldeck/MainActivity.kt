package com.hairuhi.haneuldeck

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.provider.Settings
import android.view.View
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

class MainActivity : Activity() {

    private lateinit var webView: WebView
    private val mainHandler = Handler(Looper.getMainLooper())
    private var currentTargetUrl = "http://127.0.0.1:8765/"
    private var udpRunning = true
    private var isShowingDeck = false

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        applyFullscreen()

        val prefs = getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
        currentTargetUrl = prefs.getString("last_url", "http://127.0.0.1:8765/") ?: "http://127.0.0.1:8765/"

        webView = WebView(this).apply {
            setBackgroundColor(Color.parseColor("#2F78C4"))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.databaseEnabled = true
            settings.cacheMode = WebSettings.LOAD_NO_CACHE
            settings.useWideViewPort = true
            settings.loadWithOverviewMode = true
            settings.mediaPlaybackRequiresUserGesture = false

            addJavascriptInterface(AndroidBridge(), "AndroidHaneulBridge")
            webChromeClient = WebChromeClient()
            webViewClient = object : WebViewClient() {
                override fun onPageFinished(view: WebView?, url: String?) {
                    super.onPageFinished(view, url)
                    if (url != null && url.startsWith("http")) {
                        isShowingDeck = true
                    }
                }

                override fun onReceivedError(
                    view: WebView?,
                    request: WebResourceRequest?,
                    error: WebResourceError?
                ) {
                    if (request?.isForMainFrame == true) {
                        isShowingDeck = false
                        showWaitingScreen()
                    }
                }
            }
        }

        setContentView(webView)
        probeAndConnect()
        startUdpDiscovery()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) applyFullscreen()
    }

    override fun onDestroy() {
        udpRunning = false
        super.onDestroy()
    }

    private fun applyFullscreen() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            window.setDecorFitsSystemWindows(false)
            window.insetsController?.let { ctrl ->
                ctrl.hide(WindowInsets.Type.statusBars() or WindowInsets.Type.navigationBars())
                ctrl.systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            }
        } else {
            @Suppress("DEPRECATION")
            window.decorView.systemUiVisibility = (
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    or View.SYSTEM_UI_FLAG_FULLSCREEN
                    or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                    or View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                )
        }
    }

    private fun probeAndConnect() {
        thread {
            val candidates = listOf(currentTargetUrl, "http://127.0.0.1:8765/").distinct()
            for (url in candidates) {
                if (isReachable(url)) {
                    mainHandler.post {
                        currentTargetUrl = url
                        getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
                            .edit().putString("last_url", url).apply()
                        webView.loadUrl(url)
                    }
                    return@thread
                }
            }
            mainHandler.post {
                showWaitingScreen()
                mainHandler.postDelayed({
                    if (!isFinishing && !isShowingDeck) probeAndConnect()
                }, 2500)
            }
        }
    }

    private fun isReachable(baseUrl: String): Boolean {
        return try {
            val clean = baseUrl.trimEnd('/')
            val conn = URL("$clean/api/info").openConnection() as HttpURLConnection
            conn.connectTimeout = 900
            conn.readTimeout = 900
            conn.requestMethod = "GET"
            val code = conn.responseCode
            conn.disconnect()
            code == 200
        } catch (_: Exception) {
            false
        }
    }

    private fun startUdpDiscovery() {
        thread {
            var socket: DatagramSocket? = null
            try {
                socket = DatagramSocket(8766).apply {
                    broadcast = true
                    soTimeout = 2000
                }
                val buf = ByteArray(1024)
                while (udpRunning) {
                    try {
                        val packet = DatagramPacket(buf, buf.size)
                        socket.receive(packet)
                        val msg = String(packet.data, 0, packet.length, Charsets.UTF_8)
                        val json = JSONObject(msg)
                        if (json.optString("app") == "HaneulDeck" && !isShowingDeck) {
                            val ip = json.optString("ip")
                            val port = json.optInt("port", 8765)
                            if (ip.isNotEmpty()) {
                                val url = "http://$ip:$port/"
                                mainHandler.post {
                                    if (!isShowingDeck) {
                                        currentTargetUrl = url
                                        getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
                                            .edit().putString("last_url", url).apply()
                                        webView.loadUrl(url)
                                    }
                                }
                            }
                        }
                    } catch (_: Exception) {
                    }
                }
            } catch (_: Exception) {
            } finally {
                try {
                    socket?.close()
                } catch (_: Exception) {
                }
            }
        }
    }

    private fun showWaitingScreen() {
        val html = """
            <!DOCTYPE html>
            <html lang="ko">
            <head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
            <style>
              body { margin:0; height:100vh; display:flex; align-items:center; justify-content:center;
                     background:linear-gradient(180deg,#2F78C4,#5FA0DC,#A3CBEA,#E3EDF0);
                     font-family:sans-serif; color:#111A33; }
              .card { background:rgba(255,255,255,0.72); border:1px solid rgba(255,255,255,0.85);
                      border-radius:26px; padding:24px 30px; text-align:center; max-width:440px;
                      box-shadow:0 12px 32px rgba(17,26,51,0.14); }
              h1 { margin:0 0 8px; font-size:22px; }
              p { margin:0 0 18px; font-size:13.5px; line-height:1.5; opacity:0.84; }
              .row { display:flex; gap:10px; justify-content:center; flex-wrap:wrap; }
              button { border:none; border-radius:999px; padding:10px 18px; font-size:13px; font-weight:700; cursor:pointer; }
              .primary { background:#111A33; color:#FFFFFF; }
              .soft { background:rgba(255,255,255,0.9); color:#111A33; }
            </style></head>
            <body>
              <div class="card">
                <h1>하늘덱 (Haneul Deck)</h1>
                <p>Windows 11 PC의 <b>HaneulDeck.exe</b>를 켜고<br><b>[📲 SCR01 연결]</b> 버튼을 누르면 자동으로 화면이 열립니다.</p>
                <div class="row">
                  <button class="primary" onclick="AndroidHaneulBridge.retryConnect()">다시 연결</button>
                  <button class="soft" onclick="AndroidHaneulBridge.openIpPrompt()">IP 직접 입력</button>
                  <button class="soft" onclick="AndroidHaneulBridge.openWifiSettings()">Wi-Fi 설정</button>
                </div>
              </div>
            </body></html>
        """.trimIndent()
        webView.loadDataWithBaseURL(null, html, "text/html", "utf-8", null)
    }

    inner class AndroidBridge {
        @JavascriptInterface
        fun vibrate(ms: Long) {
            try {
                val duration = ms.coerceIn(5L, 60L)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                    val vm = getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
                    vm.defaultVibrator.vibrate(
                        VibrationEffect.createOneShot(duration, VibrationEffect.DEFAULT_AMPLITUDE)
                    )
                } else {
                    @Suppress("DEPRECATION")
                    val v = getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        v.vibrate(VibrationEffect.createOneShot(duration, VibrationEffect.DEFAULT_AMPLITUDE))
                    } else {
                        @Suppress("DEPRECATION")
                        v.vibrate(duration)
                    }
                }
            } catch (_: Exception) {
            }
        }

        @JavascriptInterface
        fun retryConnect() {
            mainHandler.post { probeAndConnect() }
        }

        @JavascriptInterface
        fun openWifiSettings() {
            mainHandler.post {
                try {
                    startActivity(Intent(Settings.ACTION_WIFI_SETTINGS))
                } catch (_: Exception) {
                }
            }
        }

        @JavascriptInterface
        fun openIpPrompt() {
            mainHandler.post {
                val input = EditText(this@MainActivity).apply {
                    hint = "예: 192.168.0.10:8765"
                    setText(currentTargetUrl.removePrefix("http://").trimEnd('/'))
                }
                val box = LinearLayout(this@MainActivity).apply {
                    setPadding(48, 24, 48, 8)
                    addView(input)
                }
                AlertDialog.Builder(this@MainActivity)
                    .setTitle("PC 주소 입력")
                    .setView(box)
                    .setPositiveButton("연결") { _, _ ->
                        val raw = input.text.toString().trim()
                        if (raw.isNotEmpty()) {
                            val clean = if (raw.startsWith("http")) raw else "http://$raw"
                            currentTargetUrl = if (clean.endsWith("/")) clean else "$clean/"
                            probeAndConnect()
                        }
                    }
                    .setNegativeButton("취소", null)
                    .show()
            }
        }
    }
}
