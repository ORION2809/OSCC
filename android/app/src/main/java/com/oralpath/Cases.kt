package com.oralpath

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.roundToInt

data class CaseInfo(
    val patientId: String = "",
    val specimenId: String = "",
    val site: String = "",
    val stain: String = "H&E",
    val magnification: String = "",
    val operator: String = "",
    val notes: String = "",
)

data class Case(
    val id: String,
    val createdAt: Long,
    val info: CaseInfo,
    val probs: FloatArray,
    val inferenceMs: Long,
    val modelVersion: String,
    val modelVariant: String,
    val warnings: List<String>,
    val imageFile: File,
) {
    val top: Grade get() = Grade.entries[probs.indices.maxBy { probs[it] }]
    val confidence: Float get() = probs.max()
    val dateText: String get() = SimpleDateFormat("d MMM yyyy, HH:mm", Locale.getDefault()).format(Date(createdAt))
}

private fun pct(p: Float) = (p * 100).roundToInt()

private val Grade.phrase: String
    get() = when (this) {
        Grade.NORMAL -> "normal oral mucosa"
        Grade.OSMF -> "oral submucous fibrosis, a premalignant condition"
        Grade.WD -> "well-differentiated OSCC"
        Grade.MD -> "moderately differentiated OSCC"
        Grade.PD -> "poorly differentiated OSCC"
    }

private val Grade.isCancer: Boolean get() = this == Grade.WD || this == Grade.MD || this == Grade.PD

/** A second class at or above this share is always named in the summary. */
private const val RUNNER_UP_MIN = 0.20f

/**
 * Plain-language reading of a result. Never a diagnosis.
 * Names the runner-up whenever it is a real possibility, and gives the share of all cancer grades
 * together, because the model separates cancer from non-cancer much better than it grades it.
 */
fun summaryFor(probs: FloatArray): String {
    val order = probs.indices.sortedByDescending { probs[it] }
    val top = Grade.entries[order[0]]
    val second = Grade.entries[order[1]]
    val secondLikely = probs[order[1]] >= RUNNER_UP_MIN
    val cancer = probs[Grade.WD.ordinal] + probs[Grade.MD.ordinal] + probs[Grade.PD.ordinal]
    val text = StringBuilder("Most likely ${top.phrase} (${pct(probs[order[0]])}%).")
    if (secondLikely) text.append(" ${if (second == Grade.NORMAL) "Normal tissue" else second.short} not excluded (${pct(probs[order[1]])}%).")
    if (top.isCancer || cancer >= RUNNER_UP_MIN) text.append(" All cancer grades together: ${pct(cancer)}%.")
    text.append(
        when {
            top.isCancer || top == Grade.OSMF || cancer >= RUNNER_UP_MIN -> " Refer for pathologist review."
            secondLikely -> " Pathologist review advised."
            else -> ""
        },
    )
    return text.toString()
}

/** Top-class share at or above which results were reliable in the phone check. */
const val HIGHER_CERTAINTY_MIN = 0.60f

/**
 * How far to trust the result, in words, tied to what was measured rather than to the raw percentage.
 * Measured on the phone on 17 Dec 2026 with the small model on 79 clean ORCHID test images: when the
 * top class was 60% or more the exact class was right in 10 of 11; below 60% it was right in 27 of 68.
 * Photos with quality problems are outside that measurement (the model also gave 60-92% to pictures
 * that were not tissue), so they are reported as not reliable. Update the numbers when re-measured.
 */
fun certaintySentence(probs: FloatArray, warnings: List<String>): String {
    val top = probs.max()
    return when {
        warnings.isNotEmpty() ->
            "Model certainty: not reliable for this photo, because of the photo quality problems listed (top class ${pct(top)}%)."
        top >= HIGHER_CERTAINTY_MIN ->
            "Model certainty: higher (top class ${pct(top)}%). On clean slide images, 10 of 11 results at this level had the exact class right in our 79-image phone check."
        else ->
            "Model certainty: low (top class ${pct(top)}%). On clean slide images, about 4 in 10 results at this level had the exact class right in our 79-image phone check."
    }
}

/** What the result rests on, so one field of view is not read as a result for the patient. */
fun basisFor(info: CaseInfo): String =
    "Based on 1 photo" + (if (info.magnification.isNotBlank()) " at ${info.magnification}" else "") +
        ". One field of view does not represent the whole slide."

/** Cases live in filesDir/cases/<id>/ as image.jpg + case.json. Nothing leaves the phone. */
class CaseStore(root: File) {
    private val dir = File(root, "cases").apply { mkdirs() }

    fun save(image: Bitmap, info: CaseInfo, pred: Prediction, modelVersion: String, variant: String, warnings: List<String>): Case {
        val created = System.currentTimeMillis()
        val id = SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date(created))
        val caseDir = File(dir, id).apply { mkdirs() }
        val img = File(caseDir, "image.jpg")
        img.outputStream().use { image.compress(Bitmap.CompressFormat.JPEG, 92, it) }
        val case = Case(id, created, info, pred.probs, pred.inferenceMs, modelVersion, variant, warnings, img)
        File(caseDir, "case.json").writeText(toJson(case).toString(2))
        return case
    }

    fun list(): List<Case> = dir.listFiles().orEmpty()
        .mapNotNull { d -> runCatching { fromJson(JSONObject(File(d, "case.json").readText()), File(d, "image.jpg")) }.getOrNull() }
        .sortedByDescending { it.createdAt }

    fun delete(case: Case) {
        case.imageFile.parentFile?.deleteRecursively()
    }

    fun thumbnail(case: Case, maxSide: Int = 240): Bitmap? {
        val opts = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeFile(case.imageFile.path, opts)
        var sample = 1
        while (maxOf(opts.outWidth, opts.outHeight) / (sample * 2) >= maxSide) sample *= 2
        return BitmapFactory.decodeFile(case.imageFile.path, BitmapFactory.Options().apply { inSampleSize = sample })
    }

    private fun toJson(c: Case) = JSONObject().apply {
        put("id", c.id)
        put("created_at", c.createdAt)
        put("patient_id", c.info.patientId)
        put("specimen_id", c.info.specimenId)
        put("site", c.info.site)
        put("stain", c.info.stain)
        put("magnification", c.info.magnification)
        put("operator", c.info.operator)
        put("notes", c.info.notes)
        put("label", c.top.key)
        put("confidence", c.confidence.toDouble())
        put("class_probabilities", JSONObject().apply { Grade.entries.forEachIndexed { i, g -> put(g.key, c.probs[i].toDouble()) } })
        put("inference_ms", c.inferenceMs)
        put("model_version", c.modelVersion)
        put("model_variant", c.modelVariant)
        put("quality_warnings", JSONArray(c.warnings))
        put("disclaimer", "research_use_only")
    }

    private fun fromJson(o: JSONObject, img: File): Case {
        val p = o.getJSONObject("class_probabilities")
        val warn = o.optJSONArray("quality_warnings") ?: JSONArray()
        return Case(
            id = o.getString("id"),
            createdAt = o.getLong("created_at"),
            info = CaseInfo(
                patientId = o.optString("patient_id"),
                specimenId = o.optString("specimen_id"),
                site = o.optString("site"),
                stain = o.optString("stain", "H&E"),
                magnification = o.optString("magnification"),
                operator = o.optString("operator"),
                notes = o.optString("notes"),
            ),
            probs = FloatArray(Grade.entries.size) { p.getDouble(Grade.entries[it].key).toFloat() },
            inferenceMs = o.optLong("inference_ms"),
            modelVersion = o.optString("model_version"),
            modelVariant = o.optString("model_variant"),
            warnings = List(warn.length()) { warn.getString(it) },
            imageFile = img,
        )
    }
}
