package com.oralpath

import android.graphics.Bitmap
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

private const val DISCLAIMER = "Research use only. Not a diagnosis. All results must be reviewed by a qualified pathologist."

@Composable
fun OralPathApp(vm: AppViewModel) {
    val s by vm.state.collectAsStateWithLifecycle()
    val pick = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri -> uri?.let(vm::openUri) }
    val openGallery = { pick.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }

    if (s.screen != Screen.Home) BackHandler { vm.back() }
    when (val screen = s.screen) {
        Screen.Home -> HomeScreen(s, vm, onCamera = { vm.go(Screen.Camera) }, onGallery = openGallery)
        Screen.Camera -> CameraScreen(onCaptured = { vm.openFile(it) }, onBack = vm::back)
        is Screen.Review -> ReviewScreen(s, screen, onAnalyze = { vm.analyze(screen, it) }, onRetake = { vm.go(Screen.Camera) }, onBack = vm::back)
        is Screen.Result -> ResultScreen(screen, onNew = { vm.go(Screen.Home) }, onDelete = { vm.deleteCase(screen.case) }, onBack = vm::back)
        Screen.History -> HistoryScreen(s, vm, onBack = vm::back)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Page(title: String, subtitle: String? = null, onBack: (() -> Unit)? = null, actions: @Composable () -> Unit = {}, content: @Composable () -> Unit) {
    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(title, fontWeight = FontWeight.SemiBold)
                        subtitle?.let { Text(it, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                    }
                },
                navigationIcon = { onBack?.let { TextButton(onClick = it) { Text("‹ Back") } } },
                actions = { actions() },
            )
        },
    ) { pad -> Box(Modifier.padding(pad).fillMaxSize()) { content() } }
}

@Composable
private fun HomeScreen(s: UiState, vm: AppViewModel, onCamera: () -> Unit, onGallery: () -> Unit) {
    var showSettings by remember { mutableStateOf(false) }
    val ready = s.model is ModelState.Ready
    val context = LocalContext.current
    val version = remember { runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }.getOrNull() ?: "" }
    Page("OralPath", "Version $version · research use only", actions = { TextButton(onClick = { showSettings = true }) { Text("Settings") } }) {
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            ModelCard(s.model)
            Text("New analysis", fontWeight = FontWeight.SemiBold, fontSize = 16.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(onClick = onCamera, enabled = ready, modifier = Modifier.weight(1f).height(56.dp)) { Text("Take photo") }
                OutlinedButton(onClick = onGallery, enabled = ready, modifier = Modifier.weight(1f).height(56.dp)) { Text("Choose image") }
            }
            Text(
                "Photograph an H&E slide through the microscope eyepiece, or pick an image. The analysis runs on this phone; nothing is uploaded.",
                fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            if (s.busy) LinearProgressIndicator(Modifier.fillMaxWidth())
            s.message?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            HorizontalDivider()
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Case history", fontWeight = FontWeight.SemiBold, fontSize = 16.sp, modifier = Modifier.weight(1f))
                if (s.cases.isNotEmpty()) TextButton(onClick = { vm.go(Screen.History) }) { Text("All ${s.cases.size}") }
            }
            if (s.cases.isEmpty()) Text("No cases yet.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            s.cases.take(5).forEach { CaseRow(it, vm) }
            Text(DISCLAIMER, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
    if (showSettings) SettingsDialog(s, onDismiss = { showSettings = false }, onApply = { showSettings = false; vm.applySettings(it) })
}

@Composable
private fun ModelCard(m: ModelState) {
    val (title, body) = when (m) {
        is ModelState.Ready -> "Model ready" to "Run B (UNI + fine-tuned head) · ${m.settings.variant.label} · ${m.settings.threads} threads · ${m.sizeMb} MB\nLoaded in ${"%.1f".format(m.loadMs / 1000.0)} s, first run ${"%.1f".format(m.warmupMs / 1000.0)} s"
        is ModelState.Loading -> if (m.unpacking) {
            "Preparing the model…" to "First launch only: unpacking the model from the app. This can take up to a minute."
        } else {
            "Loading model…" to "${m.settings.variant.label}, ${m.settings.threads} threads. This takes a few seconds."
        }
        is ModelState.Failed -> "Model failed to load" to m.message
        is ModelState.NotFound -> "Model file missing" to "Reinstall the app. (Developers: copy oralpath_run_b_int8.onnx to ${m.folder})"
    }
    Card(colors = CardDefaults.cardColors(containerColor = if (m is ModelState.Ready) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant)) {
        Column(Modifier.fillMaxWidth().padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                if (m is ModelState.Loading) { CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp); Spacer(Modifier.width(8.dp)) }
                Text(title, fontWeight = FontWeight.SemiBold)
            }
            Text(body, fontSize = 12.sp)
        }
    }
}

@Composable
private fun CaseRow(case: Case, vm: AppViewModel) {
    val thumb by produceState<Bitmap?>(null, case.id) { value = withContext(Dispatchers.IO) { vm.thumbnail(case) } }
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).clickable { vm.openCase(case) }.padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(56.dp).clip(RoundedCornerShape(8.dp))) {
            thumb?.let { Image(it.asImageBitmap(), null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize()) }
        }
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text("${case.top.short} · ${(case.confidence * 100).toInt()}%", fontWeight = FontWeight.SemiBold)
            // A result from a photo that failed the quality check must not look like a normal result in the list.
            if (case.warnings.isNotEmpty()) Text("Photo not reliable", fontSize = 12.sp, color = MaterialTheme.colorScheme.error)
            Text(listOf(case.info.patientId.ifBlank { "No patient ID" }, case.dateText).joinToString(" · "), fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ReviewScreen(s: UiState, review: Screen.Review, onAnalyze: (CaseInfo) -> Unit, onRetake: () -> Unit, onBack: () -> Unit) {
    var patient by rememberSaveable { mutableStateOf("") }
    var specimen by rememberSaveable { mutableStateOf("") }
    var site by rememberSaveable { mutableStateOf("") }
    var stain by rememberSaveable { mutableStateOf("H&E") }
    var mag by rememberSaveable { mutableStateOf("") }
    var operator by rememberSaveable { mutableStateOf(s.lastOperator) }
    var notes by rememberSaveable { mutableStateOf("") }
    val warnings = review.quality.warnings
    Page("Check the image", "Then analyse", onBack = onBack) {
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Image(review.image.asImageBitmap(), null, Modifier.fillMaxWidth().heightIn(max = 320.dp).clip(RoundedCornerShape(12.dp)), contentScale = ContentScale.Fit)
            Card(colors = CardDefaults.cardColors(containerColor = if (warnings.isEmpty()) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.errorContainer)) {
                Column(Modifier.fillMaxWidth().padding(12.dp)) {
                    Text(if (warnings.isEmpty()) "Photo quality looks OK" else "Photo quality problems", fontWeight = FontWeight.SemiBold)
                    warnings.forEach { Text("• $it", fontSize = 13.sp) }
                    Text(
                        "sharpness %.0f · brightness %.0f · stain colours %.0f%% · dark edge %.0f%% · blank %.0f%%".format(
                            review.quality.sharpness, review.quality.brightness, review.quality.stainFraction * 100,
                            review.quality.darkFraction * 100, review.quality.brightFraction * 100,
                        ),
                        fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
            OutlinedTextField(patient, { patient = it }, label = { Text("Patient ID (optional)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(specimen, { specimen = it }, label = { Text("Specimen / slide no. (optional)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(site, { site = it }, label = { Text("Biopsy site (optional)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            Text("Stain", fontSize = 13.sp)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("H&E", "Other").forEach { st -> FilterChip(selected = stain == st, onClick = { stain = st }, label = { Text(st) }) }
            }
            if (stain != "H&E") Text("The model was trained on H&E slides only.", fontSize = 12.sp, color = MaterialTheme.colorScheme.error)
            Text("Magnification", fontSize = 13.sp)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("100×", "200×", "400×").forEach { m -> FilterChip(selected = mag == m, onClick = { mag = if (mag == m) "" else m }, label = { Text(m) }) }
            }
            OutlinedTextField(operator, { operator = it }, label = { Text("Photographed by (optional)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(notes, { notes = it }, label = { Text("Notes (optional)") }, modifier = Modifier.fillMaxWidth())
            if (s.busy) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp)
                    Spacer(Modifier.width(10.dp))
                    Text("Analysing on the phone…")
                }
            }
            s.message?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                if (review.source == "camera") OutlinedButton(onClick = onRetake, modifier = Modifier.weight(1f)) { Text("Retake") }
                Button(
                    onClick = {
                        onAnalyze(
                            CaseInfo(
                                patientId = patient.trim(), specimenId = specimen.trim(), site = site.trim(), stain = stain,
                                magnification = mag, operator = operator.trim(), notes = notes.trim(),
                            ),
                        )
                    },
                    enabled = !s.busy && s.model is ModelState.Ready,
                    modifier = Modifier.weight(1f).height(52.dp),
                ) { Text("Analyse") }
            }
        }
    }
}

@Composable
private fun ResultScreen(r: Screen.Result, onNew: () -> Unit, onDelete: () -> Unit, onBack: () -> Unit) {
    val case = r.case
    val context = LocalContext.current
    var confirmDelete by remember { mutableStateOf(false) }
    Page("Result", "Case ${case.id}", onBack = onBack) {
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Image(r.image.asImageBitmap(), null, Modifier.fillMaxWidth().heightIn(max = 260.dp).clip(RoundedCornerShape(12.dp)), contentScale = ContentScale.Fit)
            // Red card when the photo failed the quality check: the result should not be relied on.
            Card(colors = CardDefaults.cardColors(containerColor = if (case.warnings.isEmpty()) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.errorContainer)) {
                Column(Modifier.fillMaxWidth().padding(16.dp)) {
                    Text(case.top.title, fontWeight = FontWeight.Bold, fontSize = 20.sp)
                    Text(certaintySentence(case.probs, case.warnings), fontSize = 13.sp)
                    Spacer(Modifier.height(8.dp))
                    Text(summaryFor(case.probs), fontSize = 14.sp)
                    Spacer(Modifier.height(6.dp))
                    Text(basisFor(case.info), fontSize = 12.sp)
                }
            }
            Text("All classes", fontWeight = FontWeight.SemiBold)
            Grade.entries.forEachIndexed { i, g ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(g.short, Modifier.width(76.dp), fontSize = 13.sp, fontWeight = if (g == case.top) FontWeight.Bold else FontWeight.Normal)
                    LinearProgressIndicator(progress = { case.probs[i] }, modifier = Modifier.weight(1f).height(10.dp).clip(RoundedCornerShape(5.dp)))
                    Text("%5.1f%%".format(case.probs[i] * 100), Modifier.width(60.dp), fontSize = 13.sp, fontFamily = FontFamily.Monospace)
                }
            }
            if (case.warnings.isNotEmpty()) {
                Text("Photo quality notes", fontWeight = FontWeight.SemiBold)
                case.warnings.forEach { Text("• $it", fontSize = 13.sp) }
            }
            val details = listOfNotNull(
                case.info.patientId.takeIf { it.isNotBlank() }?.let { "Patient $it" },
                case.info.specimenId.takeIf { it.isNotBlank() }?.let { "Specimen $it" },
                case.info.site.takeIf { it.isNotBlank() },
                case.info.stain.takeIf { it.isNotBlank() },
                case.info.magnification.takeIf { it.isNotBlank() },
                case.info.operator.takeIf { it.isNotBlank() }?.let { "photo by $it" },
            )
            if (details.isNotEmpty()) Text(details.joinToString(" · "), fontSize = 13.sp)
            Text(
                "Analysed on this phone in ${case.inferenceMs} ms · ${case.modelVariant}\n${case.modelVersion} · ${case.dateText}",
                fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text(DISCLAIMER, fontSize = 12.sp, color = MaterialTheme.colorScheme.error)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(onClick = { shareReport(context, writeReport(context, case)) }, modifier = Modifier.weight(1f)) { Text("Share PDF") }
                OutlinedButton(onClick = onNew, modifier = Modifier.weight(1f)) { Text("New analysis") }
            }
            TextButton(onClick = { confirmDelete = true }) { Text("Delete case", color = MaterialTheme.colorScheme.error) }
        }
    }
    if (confirmDelete) {
        AlertDialog(
            onDismissRequest = { confirmDelete = false },
            title = { Text("Delete this case?") },
            text = { Text("The image and result are removed from this phone.") },
            confirmButton = { TextButton(onClick = { confirmDelete = false; onDelete() }) { Text("Delete") } },
            dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("Cancel") } },
        )
    }
}

@Composable
private fun HistoryScreen(s: UiState, vm: AppViewModel, onBack: () -> Unit) {
    Page("Case history", "${s.cases.size} cases on this phone", onBack = onBack) {
        LazyColumn(Modifier.fillMaxSize().padding(horizontal = 16.dp)) {
            items(s.cases, key = { it.id }) { CaseRow(it, vm) }
        }
    }
}

@Composable
private fun SettingsDialog(s: UiState, onDismiss: () -> Unit, onApply: (Settings) -> Unit) {
    var settings by remember { mutableStateOf(s.settings) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Model settings") },
        text = {
            Column {
                Text("Model file", fontWeight = FontWeight.SemiBold)
                Variant.entries.forEach { v ->
                    val have = v in s.available
                    Row(Modifier.fillMaxWidth().clickable(enabled = have) { settings = settings.copy(variant = v) }, verticalAlignment = Alignment.CenterVertically) {
                        RadioButton(selected = settings.variant == v, onClick = { settings = settings.copy(variant = v) }, enabled = have)
                        Text(v.label + if (have) "" else " (not on phone)")
                    }
                }
                Spacer(Modifier.height(8.dp))
                Text("CPU threads", fontWeight = FontWeight.SemiBold)
                Row {
                    listOf(2, 4, 6, 8).forEach { n ->
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            RadioButton(selected = settings.threads == n, onClick = { settings = settings.copy(threads = n) })
                            Text("$n")
                        }
                    }
                }
                Text("Applying reloads the model.", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        },
        confirmButton = { TextButton(onClick = { onApply(settings) }) { Text("Apply") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
