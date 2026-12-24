plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}
android {
    namespace = "com.dot.mobile"
    compileSdk = 35
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    defaultConfig {
        applicationId = "com.dot.mobile"
        minSdk = 29
        targetSdk = 35
        versionCode = 4
        versionName = "4.0"
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
    }
}
chaquopy {
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    defaultConfig {
        version = "3.11"
        pip { install("yt-dlp>=2025.1.0"); install("certifi"); install("instaloader>=4.14"); install("requests") }
    }
}
