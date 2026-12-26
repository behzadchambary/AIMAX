package com.aimax.smsgateway

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.telephony.SmsManager
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

class SmsSentReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val id = intent.getStringExtra("job_id") ?: return
        val base = intent.getStringExtra("server") ?: return
        val token = intent.getStringExtra("token") ?: return
        val result = if (resultCode == android.app.Activity.RESULT_OK) "sent" else "failed"
        thread(name = "aimax-sms-result") {
            try {
                val body = JSONObject().put("job_id", id).put("status", result).put("error", if (result == "sent") "" else "android_result_$resultCode")
                val connection = (URL(base.trimEnd('/') + "/api/sms-gateway/result").openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"; connectTimeout = 8000; readTimeout = 10000
                    setRequestProperty("Authorization", "Bearer " + token); setRequestProperty("Content-Type", "application/json"); doOutput = true
                    outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
                }
                connection.inputStream.close(); connection.disconnect()
            } catch (_: Exception) { }
        }
    }
}
