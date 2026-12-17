import java.security.MessageDigest

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "com.oralpath"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.oralpath"
        minSdk = 29
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
        ndk { abiFilters += "arm64-v8a" }
    }

    buildTypes {
        // Release (not debuggable) so on-phone timings are representative; signed with the
        // debug key because this build is only installed on test phones.
        getByName("release") {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    buildFeatures { compose = true }

    // The model is shipped inside the APK. Stored uncompressed: it does not compress, and the app
    // copies it to its own storage on first launch.
    androidResources { noCompress += "onnx" }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

// The phone model is kept in git as parts in trained_models/phone_model, because GitHub refuses files
// over 100 MB. This joins them into the asset the app ships and checks the result, so a fresh clone
// builds with one command.
val modelName = "oralpath_run_b_int8.onnx"
val modelPartsDir = rootProject.projectDir.resolve("../trained_models/phone_model")
val modelAsset = projectDir.resolve("src/main/assets/$modelName")
val assembleModel = tasks.register("assembleModel") {
    group = "build setup"
    description = "Joins the phone model parts kept in git into src/main/assets."
    val parts = modelPartsDir
    val asset = modelAsset
    val name = modelName
    inputs.dir(parts)
    outputs.file(asset)
    doLast {
        val files = (parts.listFiles { f -> f.name.startsWith("$name.part-") } ?: emptyArray()).sortedBy { it.name }
        if (files.isEmpty()) throw GradleException("No phone model parts found in $parts")
        asset.parentFile.mkdirs()
        asset.outputStream().use { out -> files.forEach { part -> part.inputStream().use { it.copyTo(out, 1 shl 20) } } }
        val want = parts.resolve("$name.sha256").readText().trim().substringBefore(" ")
        val digest = MessageDigest.getInstance("SHA-256")
        asset.inputStream().use { input ->
            val buffer = ByteArray(1 shl 20)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        val got = digest.digest().joinToString("") { byte -> "%02x".format(byte) }
        if (got != want) {
            asset.delete()
            throw GradleException("The phone model parts are incomplete or damaged: checksum $got, expected $want")
        }
    }
}
tasks.named("preBuild") { dependsOn(assembleModel) }

dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.06.01"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.10.0")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.10.0")

    val camerax = "1.7.0"
    implementation("androidx.camera:camera-core:$camerax")
    implementation("androidx.camera:camera-camera2:$camerax")
    implementation("androidx.camera:camera-lifecycle:$camerax")
    implementation("androidx.camera:camera-view:$camerax")

    // Runs the OralPath Stage 2 Run B model (ONNX) on the phone's CPU.
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.32.0")
}
