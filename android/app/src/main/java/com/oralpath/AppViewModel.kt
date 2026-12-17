package com.oralpath

import android.app.Application
import android.graphics.Bitmap
import android.graphics.ImageDecoder
import android.net.Uri
import android.os.SystemClock
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import java.io.File
import java.util.concurrent.Executors
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private const val TAG = "OralPath"
const val MODEL_VERSION = "stage2_grading_v1_lightning_run_b"

/** Model files are pushed to the app's external files folder (see README). */
enum class Variant(val file: String, val label: String) {
    INT8("oralpath_run_b_int8.onnx", "int8 (fast)"),
    FP32("oralpath_run_b_fp32.onnx", "fp32 (exact)"),
}

data class Settings(val variant: Variant = Variant.INT8, val threads: Int = 4)

sealed interface ModelState {
    data class NotFound(val folder: String) : ModelState
    /** [unpacking] is true on first launch, while the model is copied out of the APK. */
    data class Loading(val settings: Settings, val unpacking: Boolean = false) : ModelState
    data class Ready(val settings: Settings, val loadMs: Long, val warmupMs: Long, val sizeMb: Long) : ModelState
    data class Failed(val message: String) : ModelState
}

sealed interface Screen {
    data object Home : Screen
    data object Camera : Screen
    data class Review(val image: Bitmap, val quality: Quality, val source: String) : Screen
    data class Result(val case: Case, val image: Bitmap, val fromHistory: Boolean = false) : Screen
    data object History : Screen
}

data class UiState(
    val screen: Screen = Screen.Home,
    val model: ModelState = ModelState.NotFound(""),
    val settings: Settings = Settings(),
    val available: List<Variant> = emptyList(),
    val cases: List<Case> = emptyList(),
    val busy: Boolean = false,
    val message: String? = null,
    /** Name typed in "Photographed by" last time, offered again on the next case. */
    val lastOperator: String = "",
)

class AppViewModel(private val app: Application) : AndroidViewModel(app) {
    // All model work runs on one thread so loads and analyses never overlap.
    private val modelThread = Executors.newSingleThreadExecutor { Thread(it, "oralpath-model") }.asCoroutineDispatcher()
    private var classifier: Classifier? = null
    private val store = CaseStore(app.filesDir)
    private val prefs = app.getSharedPreferences("oralpath", 0)
    private val _state = MutableStateFlow(UiState(lastOperator = prefs.getString("operator", "") ?: ""))
    val state: StateFlow<UiState> = _state.asStateFlow()

    val modelFolder: File get() = app.getExternalFilesDir(null)!!

    init {
        refreshCases()
        loadModel()
    }

    /** Folder inside the app's private storage where the model shipped in the APK is unpacked. */
    private val unpackedModels: File get() = File(app.filesDir, "models")

    /** A model file pushed over adb (developer override) wins over the one unpacked from the APK. */
    private fun modelFile(v: Variant): File? =
        listOf(File(modelFolder, v.file), File(unpackedModels, v.file)).firstOrNull { it.canRead() && it.length() > 0 }

    private fun shippedInApk(v: Variant): Boolean = runCatching { app.assets.list("")?.contains(v.file) == true }.getOrDefault(false)

    private fun availableVariants() = Variant.entries.filter { modelFile(it) != null || shippedInApk(it) }

    private fun unpackFromApk(v: Variant): File {
        val out = File(unpackedModels.apply { mkdirs() }, v.file)
        val part = File(unpackedModels, v.file + ".part")
        app.assets.open(v.file).use { input -> part.outputStream().use { input.copyTo(it, 1 shl 20) } }
        if (!part.renameTo(out)) throw java.io.IOException("Could not store the model file")
        return out
    }

    fun loadModel(settings: Settings = _state.value.settings) {
        val available = availableVariants()
        _state.update { it.copy(available = available) }
        if (available.isEmpty()) {
            _state.update { it.copy(model = ModelState.NotFound(modelFolder.absolutePath)) }
            return
        }
        val chosen = if (settings.variant in available) settings else settings.copy(variant = available.first())
        _state.update { it.copy(settings = chosen, model = ModelState.Loading(chosen)) }
        viewModelScope.launch(modelThread) {
            try {
                classifier?.close()
                classifier = null
                val file = modelFile(chosen.variant) ?: run {
                    _state.update { it.copy(model = ModelState.Loading(chosen, unpacking = true)) }
                    unpackFromApk(chosen.variant)
                }
                val c = Classifier(file, chosen.threads)
                c.warmUp()
                classifier = c
                Log.i(TAG, "BENCH load variant=${chosen.variant} threads=${chosen.threads} load_ms=${c.loadMs} warmup_ms=${c.warmupMs}")
                _state.update { it.copy(model = ModelState.Ready(chosen, c.loadMs, c.warmupMs, file.length() / 1_000_000)) }
            } catch (ce: CancellationException) {
                throw ce
            } catch (t: Throwable) {
                Log.e(TAG, "Model load failed", t)
                _state.update { it.copy(model = ModelState.Failed(t.message ?: t.javaClass.simpleName)) }
            }
        }
    }

    fun applySettings(s: Settings) = loadModel(s)

    fun go(screen: Screen) = _state.update { it.copy(screen = screen, message = null) }

    fun back() = _state.update {
        val s = it.screen
        it.copy(screen = if (s is Screen.Result && s.fromHistory) Screen.History else Screen.Home)
    }

    fun openUri(uri: Uri) = open("gallery") { ImageDecoder.createSource(app.contentResolver, uri) }

    fun openFile(file: File, source: String = "camera") = open(source) { ImageDecoder.createSource(file) }

    private fun open(source: String, makeSource: () -> ImageDecoder.Source) {
        _state.update { it.copy(busy = true) }
        viewModelScope.launch {
            try {
                val bmp = withContext(Dispatchers.IO) { decode(makeSource()) }
                val q = withContext(Dispatchers.Default) { assessQuality(bmp) }
                _state.update { it.copy(busy = false, screen = Screen.Review(bmp, q, source)) }
            } catch (t: Throwable) {
                Log.e(TAG, "Could not open image", t)
                _state.update { it.copy(busy = false, message = "Could not open that image: ${t.message}") }
            }
        }
    }

    fun analyze(review: Screen.Review, info: CaseInfo) {
        val c = classifier ?: return
        _state.update { it.copy(busy = true) }
        viewModelScope.launch {
            try {
                val pred = withContext(modelThread) { c.classify(review.image) }
                val settings = _state.value.settings
                logPrediction("review", pred, settings, review.quality)
                val case = withContext(Dispatchers.IO) {
                    store.save(review.image, info, pred, MODEL_VERSION, "${settings.variant.label}, ${settings.threads} threads", review.quality.warnings)
                }
                if (info.operator.isNotBlank()) prefs.edit().putString("operator", info.operator).apply()
                refreshCases()
                _state.update { it.copy(busy = false, screen = Screen.Result(case, review.image), lastOperator = info.operator.ifBlank { it.lastOperator }) }
            } catch (t: Throwable) {
                Log.e(TAG, "Analysis failed", t)
                _state.update { it.copy(busy = false, message = "Analysis failed: ${t.message}") }
            }
        }
    }

    fun openCase(case: Case) {
        viewModelScope.launch {
            val bmp = withContext(Dispatchers.IO) { decode(ImageDecoder.createSource(case.imageFile)) }
            _state.update { it.copy(screen = Screen.Result(case, bmp, fromHistory = true)) }
        }
    }

    fun deleteCase(case: Case) {
        store.delete(case)
        refreshCases()
        _state.update { it.copy(screen = Screen.History) }
    }

    fun thumbnail(case: Case): Bitmap? = store.thumbnail(case)

    private fun refreshCases() {
        viewModelScope.launch(Dispatchers.IO) {
            val list = store.list()
            _state.update { it.copy(cases = list) }
        }
    }

    /** For testing from a computer: adb shell am start -n com.oralpath/.MainActivity --es analyze /path/to/image.png */
    fun analyzeFromAdb(path: String) {
        viewModelScope.launch {
            val deadline = SystemClock.elapsedRealtime() + 120_000
            while (classifier == null && SystemClock.elapsedRealtime() < deadline) kotlinx.coroutines.delay(500)
            val c = classifier ?: run { Log.e(TAG, "BENCH analyze skipped: model not loaded"); return@launch }
            // Android only lets the app open its own files through the path it reports itself, not the
            // /sdcard alias, so anything under .../files/ (or a relative path) is resolved against that folder.
            val file = File(modelFolder, path.substringAfter("/files/").removePrefix("/"))
            try {
                val bmp = withContext(Dispatchers.IO) { decode(ImageDecoder.createSource(file)) }
                val quality = withContext(Dispatchers.Default) { assessQuality(bmp) }
                val pred = withContext(modelThread) { c.classify(bmp) }
                logPrediction(file.name, pred, _state.value.settings, quality)
            } catch (t: Throwable) {
                Log.e(TAG, "BENCH analyze failed image=${file.name}: ${t.message}")
            }
        }
    }

    private fun logPrediction(name: String, pred: Prediction, s: Settings, q: Quality) {
        val probs = Grade.entries.indices.joinToString(" ") { "${Grade.entries[it].key}=%.4f".format(pred.probs[it]) }
        val quality = "warnings=${q.warnings.size} sharp=%.0f bright=%.0f dark=%.2f blank=%.2f stain=%.2f cast=%s".format(
            q.sharpness, q.brightness, q.darkFraction, q.brightFraction, q.stainFraction, q.colourCast?.let { "%.0f".format(it) } ?: "none",
        )
        Log.i(TAG, "BENCH analyze image=$name variant=${s.variant} threads=${s.threads} inference_ms=${pred.inferenceMs} label=${pred.top.key} $probs $quality")
    }

    /** Test hook: opens a file from the app's files folder on the Check-the-image screen. */
    fun reviewFromAdb(name: String) = openFile(File(modelFolder, name), "gallery")

    /** Test hook: writes the newest case's PDF report into the app's files folder, where adb can pull it. */
    fun exportLatestReportForTest() {
        viewModelScope.launch(Dispatchers.IO) {
            val case = store.list().firstOrNull() ?: run { Log.e(TAG, "BENCH report skipped: no cases"); return@launch }
            val out = writeReport(app, case, File(modelFolder, "reports"))
            Log.i(TAG, "BENCH report case=${case.id} file=${out.name} bytes=${out.length()}")
        }
    }

    override fun onCleared() {
        modelThread.executor.execute { classifier?.close() }
    }
}

/** Decodes with EXIF rotation applied, capped at 1600 px on the long side to save memory. */
fun decode(source: ImageDecoder.Source): Bitmap = ImageDecoder.decodeBitmap(source) { dec, info, _ ->
    dec.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
    val longSide = maxOf(info.size.width, info.size.height)
    if (longSide > 1600) {
        val f = 1600.0 / longSide
        dec.setTargetSize((info.size.width * f).toInt(), (info.size.height * f).toInt())
    }
}
