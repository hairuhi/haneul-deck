package com.hairuhi.haneuldeck

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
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
import android.widget.Button
import android.widget.EditText
import android.widget.GridLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject
import java.io.OutputStreamWriter
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread
import kotlin.math.abs

class MainActivity : Activity() {

    private var webView: WebView? = null
    private val mainHandler = Handler(Looper.getMainLooper())
    private var currentTargetUrl = "http://127.0.0.1:8765/"
    private var udpRunning = true
    private var isShowingDeck = false
    private var nativeMode = false
    private var nativePageIndex = 0
    private var nativeDeckJson: JSONObject? = null
    private var currentBrightness = 0.85f
    private var floatingPill: TextView? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        } catch (_: Throwable) {
        }

        val prefs = getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
        intent.getStringExtra("pc_urls")?.takeIf { it.isNotBlank() }?.let { urls ->
            prefs.edit().putString("pc_urls", urls).apply()
        }
        currentTargetUrl = prefs.getString("last_url", "http://127.0.0.1:8765/") ?: "http://127.0.0.1:8765/"
        currentBrightness = prefs.getFloat("brightness", 0.85f).coerceIn(0.08f, 1.0f)
        applyWindowBrightness(currentBrightness)

        try {
            val wv = WebView(this).apply {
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
                            val wasShowing = isShowingDeck
                            isShowingDeck = false
                            showWaitingScreen()
                            if (wasShowing) {
                                mainHandler.postDelayed({ probeAndConnect() }, 400)
                            }
                        }
                    }
                }
            }
            webView = wv
            setContentView(wv)
            applyFullscreen()
            probeAndConnect()
            startUdpDiscovery()
        } catch (t: Throwable) {
            // Fallback for stripped Android ROMs (e.g., if System WebView is missing/disabled)
            nativeMode = true
            showNativeDeckScreen("초기화 중... (${t.javaClass.simpleName})")
            applyFullscreen()
            probeAndConnectNative()
            startUdpDiscovery()
        }
    }

    override fun onResume() {
        super.onResume()
        removeFloatingReturnPill()
        applyFullscreen()
        applyWindowBrightness(currentBrightness)
    }

    override fun onPause() {
        super.onPause()
        if (!isFinishing) {
            showFloatingReturnPill()
        }
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) applyFullscreen()
    }

    override fun onDestroy() {
        udpRunning = false
        removeFloatingReturnPill()
        super.onDestroy()
    }

    private fun applyWindowBrightness(level: Float) {
        try {
            val clamped = level.coerceIn(0.08f, 1.0f)
            currentBrightness = clamped
            val lp = window.attributes
            lp.screenBrightness = clamped
            window.attributes = lp
            getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
                .edit().putFloat("brightness", clamped).apply()
        } catch (_: Throwable) {
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun showFloatingReturnPill() {
        if (floatingPill != null) return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(this)) {
            return
        }
        try {
            val wm = getSystemService(Context.WINDOW_SERVICE) as WindowManager
            val overlayType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            } else {
                @Suppress("DEPRECATION")
                WindowManager.LayoutParams.TYPE_PHONE
            }
            val params = WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                overlayType,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT
            ).apply {
                gravity = Gravity.TOP or Gravity.END
                x = 24
                y = 24
            }

            val pill = TextView(this).apply {
                text = "☁ 하늘덱"
                textSize = 13f
                setTypeface(null, Typeface.BOLD)
                setTextColor(Color.WHITE)
                setPadding(28, 14, 28, 14)
                background = GradientDrawable().apply {
                    setColor(Color.argb(225, 47, 120, 196))
                    setStroke(3, Color.argb(210, 255, 255, 255))
                    cornerRadius = 999f
                }
                elevation = 12f
            }

            var startX = 0
            var startY = 0
            var touchX = 0f
            var touchY = 0f
            var moved = false

            pill.setOnTouchListener { _, event ->
                when (event.action) {
                    MotionEvent.ACTION_DOWN -> {
                        startX = params.x
                        startY = params.y
                        touchX = event.rawX
                        touchY = event.rawY
                        moved = false
                        true
                    }
                    MotionEvent.ACTION_MOVE -> {
                        val dx = (touchX - event.rawX).toInt()
                        val dy = (event.rawY - touchY).toInt()
                        if (abs(dx) > 10 || abs(dy) > 10) moved = true
                        params.x = startX + dx
                        params.y = startY + dy
                        try {
                            wm.updateViewLayout(pill, params)
                        } catch (_: Throwable) {
                        }
                        true
                    }
                    MotionEvent.ACTION_UP -> {
                        if (!moved) {
                            val intent = Intent(this@MainActivity, MainActivity::class.java).apply {
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT)
                            }
                            startActivity(intent)
                        }
                        true
                    }
                    else -> false
                }
            }

            wm.addView(pill, params)
            floatingPill = pill
        } catch (_: Throwable) {
            floatingPill = null
        }
    }

    private fun removeFloatingReturnPill() {
        val pill = floatingPill ?: return
        floatingPill = null
        try {
            val wm = getSystemService(Context.WINDOW_SERVICE) as WindowManager
            wm.removeViewImmediate(pill)
        } catch (_: Throwable) {
        }
    }

    private fun applyFullscreen() {
        try {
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
        } catch (_: Throwable) {
        }
    }

    private fun candidateUrls(): List<String> {
        val prefs = getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
        val saved = (prefs.getString("pc_urls", "") ?: "")
            .split(",")
            .map { it.trim() }
            .filter { it.startsWith("http") }
        return (listOf("http://127.0.0.1:8765/", currentTargetUrl) + saved).distinct()
    }

    override fun onNewIntent(intent: Intent?) {
        super.onNewIntent(intent)
        intent?.getStringExtra("pc_urls")?.takeIf { it.isNotBlank() }?.let { urls ->
            getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
                .edit().putString("pc_urls", urls).apply()
        }
    }

    private fun probeAndConnect() {
        if (nativeMode) {
            probeAndConnectNative()
            return
        }
        thread {
            val candidates = candidateUrls()
            for (url in candidates) {
                if (isReachable(url)) {
                    mainHandler.post {
                        currentTargetUrl = url
                        getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
                            .edit().putString("last_url", url).apply()
                        webView?.loadUrl(url)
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

    private fun probeAndConnectNative() {
        thread {
            val candidates = candidateUrls()
            for (url in candidates) {
                val deck = fetchDeckJson(url)
                if (deck != null) {
                    mainHandler.post {
                        currentTargetUrl = url
                        isShowingDeck = true
                        nativeDeckJson = deck
                        getSharedPreferences("haneul_deck", Context.MODE_PRIVATE)
                            .edit().putString("last_url", url).apply()
                        renderNativeDeck()
                    }
                    return@thread
                }
            }
            mainHandler.post {
                showNativeDeckScreen("PC의 HaneulDeck.exe를 켜고 [📲 SCR01 연결]을 눌러 주세요.")
                mainHandler.postDelayed({
                    if (!isFinishing && !isShowingDeck) probeAndConnectNative()
                }, 2500)
            }
        }
    }

    private fun fetchDeckJson(baseUrl: String): JSONObject? {
        return try {
            val clean = baseUrl.trimEnd('/')
            val conn = URL("$clean/api/deck").openConnection() as HttpURLConnection
            conn.connectTimeout = 1000
            conn.readTimeout = 1500
            conn.requestMethod = "GET"
            val code = conn.responseCode
            if (code == 200) {
                val body = conn.inputStream.bufferedReader().use { it.readText() }
                conn.disconnect()
                JSONObject(body)
            } else {
                conn.disconnect()
                null
            }
        } catch (_: Throwable) {
            null
        }
    }

    private fun executeNativeButton(buttonId: String) {
        triggerVibrate(14L)
        thread {
            try {
                val clean = currentTargetUrl.trimEnd('/')
                val conn = URL("$clean/api/execute").openConnection() as HttpURLConnection
                conn.connectTimeout = 1500
                conn.readTimeout = 2000
                conn.requestMethod = "POST"
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                conn.doOutput = true
                OutputStreamWriter(conn.outputStream, Charsets.UTF_8).use {
                    it.write(JSONObject().put("buttonId", buttonId).toString())
                }
                conn.responseCode
                conn.disconnect()
            } catch (_: Throwable) {
            }
        }
    }

    private fun showNativeDeckScreen(statusMsg: String) {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(40, 28, 40, 28)
            background = GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                intArrayOf(Color.parseColor("#2F78C4"), Color.parseColor("#5FA0DC"), Color.parseColor("#D8E8F5"))
            )
        }
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(40, 32, 40, 32)
            background = GradientDrawable().apply {
                setColor(Color.argb(215, 255, 255, 255))
                cornerRadius = 36f
            }
        }
        val title = TextView(this).apply {
            text = "하늘덱 (Haneul Deck)"
            textSize = 20f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#111A33"))
            gravity = Gravity.CENTER
        }
        val desc = TextView(this).apply {
            text = statusMsg
            textSize = 13f
            setTextColor(Color.parseColor("#334155"))
            gravity = Gravity.CENTER
            setPadding(0, 12, 0, 20)
        }
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
        }
        val retryBtn = Button(this).apply {
            text = "다시 연결"
            setOnClickListener { probeAndConnectNative() }
        }
        val ipBtn = Button(this).apply {
            text = "IP 입력"
            setOnClickListener { openIpDialog() }
        }
        val wifiBtn = Button(this).apply {
            text = "Wi-Fi 설정"
            setOnClickListener {
                try {
                    startActivity(Intent(Settings.ACTION_WIFI_SETTINGS))
                } catch (_: Throwable) {
                }
            }
        }
        row.addView(retryBtn)
        row.addView(ipBtn)
        row.addView(wifiBtn)
        card.addView(title)
        card.addView(desc)
        card.addView(row)
        root.addView(card)
        setContentView(root)
    }

    private fun renderNativeDeck() {
        val deck = nativeDeckJson ?: return
        val cols = deck.optInt("gridCols", 5).coerceIn(2, 8)
        val rows = deck.optInt("gridRows", 3).coerceIn(2, 6)
        val pages = deck.optJSONArray("pages") ?: JSONArray()
        if (pages.length() == 0) {
            showNativeDeckScreen("페이지가 없습니다.")
            return
        }
        if (nativePageIndex >= pages.length()) nativePageIndex = 0
        val page = pages.getJSONObject(nativePageIndex)
        val buttons = page.optJSONArray("buttons") ?: JSONArray()
        val bySlot = HashMap<Int, JSONObject>()
        for (i in 0 until buttons.length()) {
            val b = buttons.getJSONObject(i)
            bySlot[b.optInt("slot", -1)] = b
        }

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 18, 24, 18)
            background = GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                intArrayOf(Color.parseColor("#2F78C4"), Color.parseColor("#65A3DE"), Color.parseColor("#DCEBF6"))
            )
        }

        val topBar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(4, 0, 4, 14)
        }
        val titleView = TextView(this).apply {
            text = "☁ 하늘덱 · ${page.optString("name", "홈")}"
            textSize = 16f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.WHITE)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        topBar.addView(titleView)

        val brightBtn = Button(this).apply {
            text = "☀️"
            textSize = 12f
            setOnClickListener {
                val levels = floatArrayOf(1.0f, 0.7f, 0.4f, 0.15f)
                val next = levels.firstOrNull { it < currentBrightness - 0.05f } ?: levels[0]
                applyWindowBrightness(next)
            }
        }
        topBar.addView(brightBtn)

        val homeBtn = Button(this).apply {
            text = "📶"
            textSize = 12f
            setOnClickListener { goToWifiHome() }
        }
        topBar.addView(homeBtn)

        for (i in 0 until pages.length()) {
            val p = pages.getJSONObject(i)
            val pBtn = Button(this).apply {
                text = p.optString("name", "${i + 1}")
                textSize = 11f
                setAllCaps(false)
                setTextColor(if (i == nativePageIndex) Color.WHITE else Color.parseColor("#111A33"))
                background = GradientDrawable().apply {
                    setColor(if (i == nativePageIndex) Color.parseColor("#111A33") else Color.argb(200, 255, 255, 255))
                    cornerRadius = 24f
                }
                val lp = LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT
                )
                lp.marginStart = 8
                layoutParams = lp
                setOnClickListener {
                    nativePageIndex = i
                    renderNativeDeck()
                }
            }
            topBar.addView(pBtn)
        }
        root.addView(topBar)

        val grid = GridLayout(this).apply {
            columnCount = cols
            rowCount = rows
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                0,
                1f
            )
        }

        for (slot in 0 until (cols * rows)) {
            val b = bySlot[slot]
            val cell = Button(this).apply {
                setAllCaps(false)
                if (b != null) {
                    text = b.optString("label", "버튼")
                    textSize = 13f
                    setTypeface(null, Typeface.BOLD)
                    setTextColor(Color.parseColor("#111A33"))
                    background = GradientDrawable().apply {
                        setColor(Color.argb(215, 255, 255, 255))
                        cornerRadius = 28f
                    }
                    val bid = b.optString("id")
                    setOnClickListener { executeNativeButton(bid) }
                } else {
                    text = ""
                    isEnabled = false
                    background = GradientDrawable().apply {
                        setColor(Color.argb(65, 255, 255, 255))
                        cornerRadius = 28f
                    }
                }
                val lp = GridLayout.LayoutParams().apply {
                    width = 0
                    height = 0
                    columnSpec = GridLayout.spec(slot % cols, 1f)
                    rowSpec = GridLayout.spec(slot / cols, 1f)
                    setMargins(8, 8, 8, 8)
                }
                layoutParams = lp
            }
            grid.addView(cell)
        }

        val scroll = ScrollView(this).apply {
            isFillViewport = true
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                0,
                1f
            )
            addView(grid)
        }
        root.addView(scroll)
        setContentView(root)
    }

    private fun goToWifiHome() {
        try {
            val homeIntent = Intent(Intent.ACTION_MAIN).apply {
                addCategory(Intent.CATEGORY_HOME)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK
            }
            startActivity(homeIntent)
        } catch (_: Throwable) {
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
        } catch (_: Throwable) {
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
                                        if (nativeMode) {
                                            probeAndConnectNative()
                                        } else {
                                            webView?.loadUrl(url)
                                        }
                                    }
                                }
                            }
                        }
                    } catch (_: Throwable) {
                    }
                }
            } catch (_: Throwable) {
            } finally {
                try {
                    socket?.close()
                } catch (_: Throwable) {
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
        webView?.loadDataWithBaseURL(null, html, "text/html", "utf-8", null)
    }

    private fun triggerVibrate(ms: Long) {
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
        } catch (_: Throwable) {
        }
    }

    private fun openIpDialog() {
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
                    isShowingDeck = false
                    probeAndConnect()
                }
            }
            .setNegativeButton("취소", null)
            .show()
    }

    inner class AndroidBridge {
        @JavascriptInterface
        fun vibrate(ms: Long) {
            triggerVibrate(ms)
        }

        @JavascriptInterface
        fun setBrightness(level: Float) {
            mainHandler.post { applyWindowBrightness(level) }
        }

        @JavascriptInterface
        fun getBrightness(): Float {
            return currentBrightness
        }

        @JavascriptInterface
        fun goHome() {
            mainHandler.post { goToWifiHome() }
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
                } catch (_: Throwable) {
                }
            }
        }

        @JavascriptInterface
        fun openIpPrompt() {
            mainHandler.post { openIpDialog() }
        }
    }
}
