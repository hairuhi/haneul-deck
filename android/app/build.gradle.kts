plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.hairuhi.haneuldeck"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.hairuhi.haneuldeck"
        minSdk = 26
        targetSdk = 34
        versionCode = 6
        versionName = "1.2.9"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
        }
        debug {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    // Zero external dependencies for instant, reliable builds and tiny APK size on SCR01
}
