package com.oralpath

import android.graphics.Bitmap
import kotlin.math.abs

/**
 * Checks that a photo is something the model can be trusted on: an in-focus, evenly lit H&E slide.
 *
 * Thresholds come from the on-phone check of 17 Dec 2026 (79 clean ORCHID scans, 180 altered copies,
 * 12 non-tissue images): clean scans had 78-100% pink/purple pixels, brightness 154-160 and neutral
 * white glass, and none of them tripped a warning. The model's answer changed on more than half of the
 * copies that were darker, brighter, yellow-tinted or had a dark eyepiece ring, and it answered
 * confidently on photos that were not tissue at all, so each of those raises a warning here.
 */
data class Quality(
    val sharpness: Double,
    /** Mean brightness (0-255) of the lit part of the picture, ignoring a black eyepiece surround. */
    val brightness: Double,
    val darkFraction: Double,
    val brightFraction: Double,
    /** Share of the lit picture that is pink or purple, the colours of an H&E stain. */
    val stainFraction: Double,
    /** Red minus blue on empty glass, which should be white (about 0). Null when there is no empty glass. */
    val colourCast: Double?,
) {
    /** Plain-language problems to show before analysing. Empty means the photo looks usable. */
    val warnings: List<String>
        get() = buildList {
            if (brightFraction > BLANK_MAX) {
                add("Mostly blank or over-exposed. Move to an area with tissue or lower the light.")
            } else if (stainFraction < STAIN_MIN) {
                add("This does not look like an H&E-stained slide: only ${(stainFraction * 100).toInt()}% of it is pink or purple. The result is not meaningful.")
            }
            if (sharpness < BLUR_THRESHOLD) add("Looks blurry. Refocus the microscope and retake.")
            if (darkFraction > DARK_RING_MAX) add("Dark edges (eyepiece ring) cover ${(darkFraction * 100).toInt()}% of the photo. Zoom in until tissue fills the frame.")
            if (darkFraction < 0.9 && brightness < BRIGHTNESS_MIN) add("Darker than the slide images the model was trained on. Increase the microscope light or exposure.")
            if (brightFraction <= BLANK_MAX && brightness > BRIGHTNESS_MAX) add("Brighter and more washed out than the slide images the model was trained on. Lower the light or exposure.")
            colourCast?.let {
                if (abs(it) > CAST_MAX) add("Colour cast: empty glass looks ${if (it > 0) "yellow or red" else "blue"} instead of white. Adjust the lamp or the white balance.")
            }
        }

    companion object {
        const val BLUR_THRESHOLD = 60.0
        const val STAIN_MIN = 0.60
        const val BLANK_MAX = 0.40
        const val DARK_RING_MAX = 0.25
        const val BRIGHTNESS_MIN = 120.0
        const val BRIGHTNESS_MAX = 185.0
        const val CAST_MAX = 25.0
    }
}

/** Fast checks on a 256-px-wide copy. */
fun assessQuality(src: Bitmap): Quality {
    val w = 256
    val h = (src.height * w / src.width).coerceAtLeast(1)
    val small = Bitmap.createScaledBitmap(src, w, h, true)
    val px = IntArray(w * h)
    small.getPixels(px, 0, w, 0, 0, w, h)
    if (small !== src) small.recycle()

    val gray = DoubleArray(w * h)
    var dark = 0
    var bright = 0
    var lit = 0
    var litSum = 0.0
    var stained = 0
    val glassR = IntArray(256)
    val glassB = IntArray(256)
    var glass = 0
    for (i in px.indices) {
        val p = px[i]
        val r = (p shr 16) and 0xFF
        val g = (p shr 8) and 0xFF
        val b = p and 0xFF
        val lum = 0.299 * r + 0.587 * g + 0.114 * b
        gray[i] = lum
        if (lum > 235) bright++
        if (lum < 25) {
            dark++
        } else {
            lit++
            litSum += lum
            if (r - g > 15 && b - g > 10) stained++          // green clearly lowest: pink (eosin) or purple (haematoxylin)
            if (lum > 215) { glassR[r]++; glassB[b]++; glass++ }
        }
    }

    var lapSum = 0.0
    var lapSq = 0.0
    var n = 0
    for (y in 1 until h - 1) for (x in 1 until w - 1) {
        val i = y * w + x
        val lap = gray[i - 1] + gray[i + 1] + gray[i - w] + gray[i + w] - 4 * gray[i]
        lapSum += lap
        lapSq += lap * lap
        n++
    }
    val mean = lapSum / n
    return Quality(
        sharpness = lapSq / n - mean * mean,
        brightness = if (lit > 0) litSum / lit else 0.0,
        darkFraction = dark.toDouble() / px.size,
        brightFraction = bright.toDouble() / px.size,
        stainFraction = if (lit > 0) stained.toDouble() / lit else 0.0,
        colourCast = if (glass >= 50) (median(glassR, glass) - median(glassB, glass)).toDouble() else null,
    )
}

private fun median(histogram: IntArray, count: Int): Int {
    var seen = 0
    for (v in histogram.indices) {
        seen += histogram[v]
        if (seen * 2 >= count) return v
    }
    return 0
}
