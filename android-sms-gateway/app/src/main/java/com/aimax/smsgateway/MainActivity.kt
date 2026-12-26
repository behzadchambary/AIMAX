package com.aimax.smsgateway

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast

class MainActivity : Activity() {
    private lateinit var server: EditText
    private lateinit var token: EditText
    private val prefs by lazy { getSharedPreferences("gateway", MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(32, 48, 32, 32) }
        root.addView(TextView(this).apply { text = "AIMAX SMS Gateway"; textSize = 24f })
        root.addView(TextView(this).apply { text = "این گوشی مسیر اصلی ارسال OTP است. هزینه پیامک از اعتبار سیم‌کارت کم می‌شود." })
        server = EditText(this).apply { hint = "https://your-aimax-service.onrender.com"; setText(prefs.getString("server", "")) }
        token = EditText(this).apply { hint = "Gateway device token"; setText(prefs.getString("token", "")); inputType =  textInputTypePassword() }
        root.addView(server); root.addView(token)
        root.addView(Button(this).apply { text = "ذخیره تنظیمات"; setOnClickListener {
            val base = server.text.toString().trim().trimEnd('/')
            val secret = token.text.toString().trim()
            if (!base.startsWith("https://") || secret.length < 32) { Toast.makeText(this@MainActivity, "آدرس HTTPS و کلید معتبر وارد کن.", Toast.LENGTH_LONG).show(); return@setOnClickListener }
            prefs.edit().putString("server", base).putString("token", secret).apply()
            Toast.makeText(this@MainActivity, "تنظیمات ذخیره شد.", Toast.LENGTH_SHORT).show()
        } })
        root.addView(Button(this).apply { text = "فعال‌کردن ارسال پیامک"; setOnClickListener { startGateway() } })
        root.addView(Button(this).apply { text = "توقف ارسال پیامک"; setOnClickListener { stopService(Intent(this@MainActivity, GatewayService::class.java)) } })
        root.addView(TextView(this).apply { text = "برای کارکرد پیوسته، سرویس را روشن نگه دار و مجوز SMS و اعلان را بده. محدودیت‌های باتری اندروید ممکن است اجرای پس‌زمینه را متوقف کنند." })
        setContentView(root)
        requestNeededPermissions()
    }

    private fun textInputTypePassword(): Int = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD

    private fun requestNeededPermissions() {
        val needed = mutableListOf(Manifest.permission.SEND_SMS)
        if (Build.VERSION.SDK_INT >= 33) needed.add(Manifest.permission.POST_NOTIFICATIONS)
        val missing = needed.filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
        if (missing.isNotEmpty()) requestPermissions(missing.toTypedArray(), 77)
    }

    private fun startGateway() {
        val base = server.text.toString().trim().trimEnd('/')
        val secret = token.text.toString().trim()
        if (!base.startsWith("https://") || secret.length < 32) {
            Toast.makeText(this, "ابتدا آدرس HTTPS و کلید درگاه را ذخیره کن.", Toast.LENGTH_LONG).show(); return
        }
        if (checkSelfPermission(Manifest.permission.SEND_SMS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.SEND_SMS), 77); return
        }
        val intent = Intent(this, GatewayService::class.java)
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent) else startService(intent)
    }
}
