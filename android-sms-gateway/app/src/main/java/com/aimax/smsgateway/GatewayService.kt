package com.aimax.smsgateway

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.os.Build
import android.os.IBinder
import android.telephony.SmsManager
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID
import kotlin.concurrent.thread

class GatewayService : Service() {
    @Volatile private var running = false
    private val prefs by lazy { getSharedPreferences("gateway", MODE_PRIVATE) }

    override fun onCreate() {
        super.onCreate()
        val manager = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) manager.createNotificationChannel(NotificationChannel("aimax_sms", "AIMAX SMS Gateway", NotificationManager.IMPORTANCE_LOW))
        val notification: Notification = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, "aimax_sms")
            .setContentTitle("AIMAX SMS Gateway").setContentText("در انتظار درخواست پیامک").setSmallIcon(android.R.drawable.stat_notify_sync).build()
        else Notification.Builder(this).setContentTitle("AIMAX SMS Gateway").setContentText("در انتظار درخواست پیامک").setSmallIcon(android.R.drawable.stat_notify_sync).build()
        startForeground(7102, notification)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (!running) { running = true; thread(name = "aimax-sms-poll") { pollLoop() } }
        return START_STICKY
    }

    private fun request(path: String, payload: JSONObject? = null): JSONObject {
        val base = prefs.getString("server", "") ?: ""
        val token = prefs.getString("token", "") ?: ""
        val connection = (URL(base + path).openConnection() as HttpURLConnection).apply {
            requestMethod = if (payload == null) "GET" else "POST"
            connectTimeout = 8000; readTimeout = 10000
            setRequestProperty("Authorization", "Bearer " + token)
            setRequestProperty("Content-Type", "application/json")
            if (payload != null) { doOutput = true; outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) } }
        }
        return try { JSONObject(connection.inputStream.bufferedReader().use { it.readText() }) } finally { connection.disconnect() }
    }

    private fun pollLoop() {
        while (running) {
            try {
                val response = request("/api/sms-gateway/claim", JSONObject().put("device_type", "phone"))
                val job = response.optJSONObject("job")
                if (job != null) send(job) else Thread.sleep(4000)
            } catch (_: Exception) { Thread.sleep(8000) }
        }
    }

    private fun send(job: JSONObject) {
        val id = job.getString("id")
        try {
            val sentIntent = Intent(this, SmsSentReceiver::class.java).apply {
                action = "com.aimax.smsgateway.SMS_SENT"
                putExtra("job_id", id)
                putExtra("server", prefs.getString("server", ""))
                putExtra("token", prefs.getString("token", ""))
            }
            val pending = PendingIntent.getBroadcast(this, id.hashCode(), sentIntent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            val manager = if (Build.VERSION.SDK_INT >= 31) getSystemService(SmsManager::class.java) else SmsManager.getDefault()
            manager.sendTextMessage(job.getString("to"), null, job.getString("text"), pending, null)
        } catch (e: Exception) {
            try { request("/api/sms-gateway/result", JSONObject().put("job_id", id).put("status", "failed").put("error", e.javaClass.simpleName)) } catch (_: Exception) {}
        }
    }

    override fun onDestroy() { running = false; super.onDestroy() }
    override fun onBind(intent: Intent?): IBinder? = null
}
