package com.group8.wellbeing.domain

import com.group8.wellbeing.inference.PersonalThresholdExample
import com.group8.wellbeing.inference.PersonalThresholdPolicy
import org.junit.Assert.assertEquals
import org.junit.Test

class PersonalThresholdPolicyTest {
    private val no = PersonalThresholdExample(0.4, "NO")
    private val yes = PersonalThresholdExample(0.9, "YES")

    @Test
    fun sparseOrSingleClassFeedbackUsesGeneralThreshold() {
        assertEquals(0.25, PersonalThresholdPolicy.fit(List(20) { no }, 0.25, 0.25).threshold, 1e-9)
        assertEquals(0.25, PersonalThresholdPolicy.fit(List(9) { no } + List(2) { yes }, 0.25, 0.25).threshold, 1e-9)
    }

    @Test
    fun moreBalancedFeedbackIncreasesInfluenceUnderDailyStepLimit() {
        val small = List(9) { no } + List(3) { yes }
        val bigger = List(12) { no } + List(12) { yes }
        assertEquals(0.30, PersonalThresholdPolicy.fit(small, 0.25, 0.25).threshold, 1e-9)
        // Six effective examples give 20% personal weight, so the target threshold is 0.38.
        assertEquals(0.38, PersonalThresholdPolicy.fit(small, 0.25, 0.35).threshold, 1e-9)
        assertEquals(0.40, PersonalThresholdPolicy.fit(bigger, 0.25, 0.35).threshold, 1e-9)
    }
}
