package com.oralpath

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.graphics.Bitmap
import android.os.SystemClock
import java.io.Closeable
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer

/** The five Level 1 classes, in the model's output order. */
enum class Grade(val key: String, val title: String, val short: String) {
    NORMAL("normal", "Normal oral mucosa", "Normal"),
    OSMF("osmf", "Oral submucous fibrosis (premalignant)", "OSMF"),
    WD("wdoscc", "Well-differentiated OSCC", "WD-OSCC"),
    MD("mdoscc", "Moderately differentiated OSCC", "MD-OSCC"),
    PD("pdoscc", "Poorly differentiated OSCC", "PD-OSCC"),
}

const val INPUT_SIZE = 224
private val MEAN = floatArrayOf(0.485f, 0.456f, 0.406f)
private val STD = floatArrayOf(0.229f, 0.224f, 0.225f)

data class Prediction(val probs: FloatArray, val inferenceMs: Long) {
    val top: Grade get() = Grade.entries[probs.indices.maxBy { probs[it] }]
    val confidence: Float get() = probs.max()
}

/**
 * OralPath Stage 2 Run B on ONNX Runtime (CPU).
 * Input: pixel_values [1,3,224,224], ImageNet-normalised. Output: probs [1,5] (softmax applied).
 */
class Classifier(val modelFile: File, val threads: Int) : Closeable {
    private val env = OrtEnvironment.getEnvironment()
    private val session: OrtSession
    val loadMs: Long
    var warmupMs: Long = 0
        private set

    init {
        val t0 = SystemClock.elapsedRealtime()
        val opts = OrtSession.SessionOptions().apply {
            setIntraOpNumThreads(threads)
            setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT)
        }
        session = env.createSession(modelFile.absolutePath, opts)
        loadMs = SystemClock.elapsedRealtime() - t0
    }

    /** The first run is slower (kernel setup); do it once so user-facing timings are steady. */
    fun warmUp() {
        val t0 = SystemClock.elapsedRealtime()
        run(FloatBuffer.wrap(FloatArray(3 * INPUT_SIZE * INPUT_SIZE)))
        warmupMs = SystemClock.elapsedRealtime() - t0
    }

    fun classify(image: Bitmap): Prediction {
        val input = preprocess(image)
        val t0 = SystemClock.elapsedRealtime()
        val probs = run(input)
        return Prediction(probs, SystemClock.elapsedRealtime() - t0)
    }

    private fun run(input: FloatBuffer): FloatArray {
        OnnxTensor.createTensor(env, input, longArrayOf(1, 3, INPUT_SIZE.toLong(), INPUT_SIZE.toLong())).use { tensor ->
            session.run(mapOf("pixel_values" to tensor)).use { result ->
                @Suppress("UNCHECKED_CAST")
                return (result[0].value as Array<FloatArray>)[0].copyOf()
            }
        }
    }

    override fun close() = session.close()

    companion object {
        /**
         * Matches training: the whole image is resized (squashed, no crop) to 224x224, as
         * torchvision Resize((224, 224)) did to the 1280x960 ORCHID patches, then normalised.
         * Halving first approximates the antialiased resize PIL used.
         */
        fun preprocess(original: Bitmap): FloatBuffer {
            // Training images were landscape 4:3; a microscope field has no "up", so turn portrait photos sideways.
            val src = if (original.height > original.width) {
                Bitmap.createBitmap(original, 0, 0, original.width, original.height, android.graphics.Matrix().apply { postRotate(90f) }, true)
            } else original
            val scaled = resizeAntialiased(src, INPUT_SIZE, INPUT_SIZE)
            if (src !== original && src !== scaled) src.recycle()
            val pixels = IntArray(INPUT_SIZE * INPUT_SIZE)
            scaled.getPixels(pixels, 0, INPUT_SIZE, 0, 0, INPUT_SIZE, INPUT_SIZE)
            if (scaled !== src) scaled.recycle()
            val plane = INPUT_SIZE * INPUT_SIZE
            val buf = ByteBuffer.allocateDirect(3 * plane * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
            for (i in 0 until plane) {
                val p = pixels[i]
                buf.put(i, (((p shr 16) and 0xFF) / 255f - MEAN[0]) / STD[0])
                buf.put(plane + i, (((p shr 8) and 0xFF) / 255f - MEAN[1]) / STD[1])
                buf.put(2 * plane + i, ((p and 0xFF) / 255f - MEAN[2]) / STD[2])
            }
            return buf
        }

        fun resizeAntialiased(src: Bitmap, w: Int, h: Int): Bitmap {
            var cur = src
            while (cur.width / 2 >= w && cur.height / 2 >= h) {
                val next = Bitmap.createScaledBitmap(cur, cur.width / 2, cur.height / 2, true)
                if (cur !== src) cur.recycle()
                cur = next
            }
            val out = Bitmap.createScaledBitmap(cur, w, h, true)
            if (cur !== src && cur !== out) cur.recycle()
            return out
        }
    }
}
