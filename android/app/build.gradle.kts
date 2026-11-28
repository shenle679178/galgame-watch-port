plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// 每部作品在手表启动器里显示自己的名字（默认全部显示 "Galgame Wear"，完全分不清）
val appLabel: String = providers.gradleProperty("appLabel").orNull?.trim()?.takeIf { it.isNotEmpty() }
    ?: "Galgame Wear"

android {
    namespace = "com.dsh.galgame"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.dsh.galgame" + (providers.gradleProperty("appSuffix").orNull ?: "")
        minSdk = 30
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0"
        resValue("string", "app_name", appLabel)
    }

    buildFeatures {
        compose = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.core:core-ktx:1.13.1")
}
