plugins {
    id("com.android.application")
}

android {
    namespace = "com.dsh.mapcn"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.dsh.mapcn"
        minSdk = 33
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    tasks.withType<JavaCompile>().configureEach {
        options.encoding = "UTF-8"
    }
}

dependencies {
    implementation("org.osmdroid:osmdroid-android:6.1.18")
}
