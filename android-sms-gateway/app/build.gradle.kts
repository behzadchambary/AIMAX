plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.aimax.smsgateway"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.aimax.smsgateway"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
    }
}
