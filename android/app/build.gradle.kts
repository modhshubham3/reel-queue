plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "app.studio.hq"
    compileSdk = 36

    defaultConfig {
        applicationId = "app.studio.hq"
        minSdk = 26
        targetSdk = 36
        versionCode = (findProperty("vCode") as String?)?.toInt() ?: 1
        versionName = (findProperty("vName") as String?) ?: "dev"
    }

    // Fixed key committed on purpose (same idea as Friday): every CI build has the same signature,
    // so a new APK installs over the old one and keeps the phone's saved data (pairing, hub token).
    // Not for the Play Store.
    signingConfigs {
        create("studio") {
            storeFile = file("studio.keystore")
            storePassword = "studiohq"
            keyAlias = "studio"
            keyPassword = "studiohq"
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("studio")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("androidx.swiperefreshlayout:swiperefreshlayout:1.1.0")
    implementation("androidx.webkit:webkit:1.12.1")
}
