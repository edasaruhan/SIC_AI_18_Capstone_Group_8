package com.group8.wellbeing.data

import com.group8.wellbeing.data.local.WellbeingDao
import com.group8.wellbeing.domain.FeedbackRecord
import com.group8.wellbeing.inference.ModelMetadata
import com.group8.wellbeing.inference.PersonalThresholdFit
import com.group8.wellbeing.inference.PersonalThresholdPolicy
import java.security.MessageDigest
import java.time.Instant
import java.time.ZoneId

internal data class DailyThreshold(
    val scope: String,
    val day: Long,
    val cutoffMs: Long,
    val fingerprint: String,
    val fit: PersonalThresholdFit
)

class DailyPersonalization(
    private val dao: WellbeingDao,
    private val controls: SharedPrefsControlStore
) {
    // Call inside the database transaction so foreground and background refreshes serialize.
    internal suspend fun refresh(
        participantId: String,
        model: ModelMetadata,
        nowMs: Long,
        zoneId: ZoneId
    ): DailyThreshold? {
        val control = controls.read()
        val consentMs = control.consentAcceptedAtMs ?: return null
        val enabledAt = control.personalizationEnabledAtMs ?: return null
        if (control.participantId != participantId || !control.isConsentAccepted || control.pausedByUser) {
            return null
        }
        val scope = "$participantId:$consentMs:$enabledAt:${model.modelVersion}"
        val today = Instant.ofEpochMilli(nowMs).atZone(zoneId).toLocalDate()
        val day = today.toEpochDay()
        val cutoffMs = today.atStartOfDay(zoneId).toInstant().toEpochMilli()
        val prior = controls.readDailyThreshold()?.takeIf { it.scope == scope }
        if (prior != null && (prior.day > day || prior.cutoffMs > cutoffMs)) return null
        if (prior?.day == day) return prior

        val earliest = today.minusDays(AppConfig.DERIVED_RETENTION_DAYS.toLong())
            .atStartOfDay(zoneId).toInstant().toEpochMilli()
        val examples = dao.getPersonalThresholdExamples(
            participantId, model.modelVersion, model.expectedFeatureSchemaVersion,
            FeedbackRecord.QUESTION_VERSION, maxOf(earliest, consentMs), cutoffMs
        )
        // The ordered score/answer list is sufficient to identify a change to the fit input.
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(examples.joinToString(";") { "${it.score}:${it.answer}" }.toByteArray())
            .joinToString("") { "%02x".format(it) }
        val fit = if (prior?.fingerprint == digest) {
            prior.fit
        } else {
            val baseline = model.decisionThreshold
            PersonalThresholdPolicy.fit(examples, baseline, prior?.fit?.threshold ?: baseline)
        }
        val snapshot = DailyThreshold(scope, day, cutoffMs, digest, fit)
        return snapshot.takeIf { controls.saveDailyThreshold(it, control) }
    }

    internal fun thresholdFor(
        snapshot: DailyThreshold,
        targetStartMs: Long,
        producedAtMs: Long,
        zoneId: ZoneId
    ): Double? {
        if (targetStartMs < snapshot.cutoffMs) return null
        val day = Instant.ofEpochMilli(producedAtMs).atZone(zoneId).toLocalDate().toEpochDay()
        if (day != snapshot.day || controls.readDailyThreshold() != snapshot) return null
        val control = controls.read()
        return snapshot.fit.threshold.takeIf {
            control.isConsentAccepted && !control.pausedByUser && control.personalizationEnabledAtMs != null
        }
    }
}
