// AGP 9 compiles Kotlin itself ("built-in Kotlin"). Pinning the Kotlin Gradle plugin here makes that
// built-in Kotlin 2.3.21, the same version as the Compose compiler plugin below.
buildscript {
    dependencies {
        classpath("org.jetbrains.kotlin:kotlin-gradle-plugin:2.3.21")
    }
}

plugins {
    id("com.android.application") version "9.4.0" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.3.21" apply false
}
