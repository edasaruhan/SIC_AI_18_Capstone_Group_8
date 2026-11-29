package com.group8.wellbeing.inference

import kotlin.math.min

data class PersonalThresholdExample(val score: Double, val answer: String)

data class PersonalThresholdFit(val threshold: Double, val yes: Int, val no: Int)

/** Fits a decision threshold for the feedback target while the ONNX scorer remains fixed. */
object PersonalThresholdPolicy {
    const val MIN_ANSWERS = 12
    const val MIN_PER_CLASS = 3
    const val MAX_DAILY_STEP = 0.05
    private const val PRIOR_STRENGTH = 24.0
    private const val MAX_PERSONAL_WEIGHT = 0.75

    fun fit(examples: List<PersonalThresholdExample>, baseline: Double, previous: Double): PersonalThresholdFit {
        val observed = examples.filter { it.score in 0.0..1.0 && it.answer in setOf("YES", "NO") }
        val yes = observed.count { it.answer == "YES" }
        val no = observed.size - yes
        val general = PersonalThresholdFit(baseline, yes, no)
        if (observed.size < MIN_ANSWERS || min(yes, no) < MIN_PER_CLASS) return general

        val best = (1..19).map { it / 20.0 }
            .maxWith(compareBy<Double> { f1(observed, yes, it) }.thenBy { it })
        if (f1(observed, yes, best) <= f1(observed, yes, baseline)) return general

        val effectiveCount = 2.0 * min(yes, no)
        val weight = min(MAX_PERSONAL_WEIGHT, effectiveCount / (effectiveCount + PRIOR_STRENGTH))
        val blended = baseline + weight * (best - baseline)
        val step = (blended - previous).coerceIn(-MAX_DAILY_STEP, MAX_DAILY_STEP)
        return PersonalThresholdFit(previous + step, yes, no)
    }

    private fun f1(examples: List<PersonalThresholdExample>, yes: Int, threshold: Double): Double {
        val positives = examples.filter { it.score >= threshold }
        val tp = positives.count { it.answer == "YES" }
        return 2.0 * tp / (positives.size + yes)
    }
}
