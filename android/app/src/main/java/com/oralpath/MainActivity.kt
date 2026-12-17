package com.oralpath

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.ui.graphics.Color

val Teal = Color(0xFF0E5E6F)

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        // Keep the screen on: aligning a phone on an eyepiece takes longer than the screen timeout.
        window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        if (savedInstanceState == null) handleTestIntent(intent)
        setContent {
            MaterialTheme(
                colorScheme = lightColorScheme(
                    primary = Teal,
                    secondary = Color(0xFF3F7F8C),
                    primaryContainer = Color(0xFFD3ECF1),
                    secondaryContainer = Color(0xFFE6F2F4),
                    surfaceVariant = Color(0xFFEDF3F4),
                ),
            ) { OralPathApp(vm) }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleTestIntent(intent)
    }

    /**
     * Test hooks for driving the app over adb:
     *   --es variant INT8|FP32  --es threads 4   (reload the model)
     *   --es analyze x.png  (a file in the app's files folder; logs a prediction, does not save a case)
     *   --es export_report latest  (writes the newest case's PDF to the app's files/reports folder)
     *   --es review x.png  (opens a file from the app's files folder on the Check-the-image screen)
     */
    private fun handleTestIntent(intent: Intent?) {
        val extras = intent?.extras ?: return
        val cur = vm.state.value.settings
        val variant = extras.getString("variant")?.let { v -> Variant.entries.firstOrNull { it.name.equals(v, true) } }
        val threads = extras.getString("threads")?.toIntOrNull()
        if (variant != null || threads != null) vm.applySettings(cur.copy(variant = variant ?: cur.variant, threads = threads ?: cur.threads))
        extras.getString("analyze")?.let(vm::analyzeFromAdb)
        if (extras.containsKey("export_report")) vm.exportLatestReportForTest()
        extras.getString("review")?.let(vm::reviewFromAdb)
    }
}
