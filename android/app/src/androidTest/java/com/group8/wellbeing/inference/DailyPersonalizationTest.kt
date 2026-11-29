package com.group8.wellbeing.inference

import androidx.room.Room
import androidx.room.withTransaction
import androidx.test.platform.app.InstrumentationRegistry
import com.group8.wellbeing.data.AppConfig
import com.group8.wellbeing.data.DailyPersonalization
import com.group8.wellbeing.data.RoomWellbeingRepository
import com.group8.wellbeing.data.SharedPrefsControlStore
import com.group8.wellbeing.data.local.FeatureWindowEntity
import com.group8.wellbeing.data.local.FeedbackEntity
import com.group8.wellbeing.data.local.PredictionEntity
import com.group8.wellbeing.data.local.WellbeingDao
import com.group8.wellbeing.data.local.WellbeingDatabase
import com.group8.wellbeing.usage.UsagePermissionState
import com.group8.wellbeing.usage.UsageQueryBatchResult
import com.group8.wellbeing.usage.UsageQueryErrorCode
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test
import java.time.Instant
import java.time.ZoneOffset
import java.util.UUID

class DailyPersonalizationTest {
    @Test
    fun learnsForTheNextDayOnceAndTheRepositoryUsesTheStoredThreshold() = runBlocking {
        val app = InstrumentationRegistry.getInstrumentation().targetContext
        val prefs = "test-daily-threshold-${UUID.randomUUID()}"
        val controls = SharedPrefsControlStore(app, prefs)
        val database = Room.inMemoryDatabaseBuilder(app, WellbeingDatabase::class.java).build()
        val dao = database.wellbeingDao()
        val zone = ZoneOffset.UTC
        val midnight = Instant.parse("2026-11-28T00:00:00Z").toEpochMilli()
        val width = AppConfig.WINDOW_DURATION_MS
        val consent = midnight - 24 * width
        val participant = controls.acceptConsent(AppConfig.CONSENT_VERSION, consent).participantId
        val predictor = object : Predictor {
            override val metadata = ModelMetadata("test", "v1", "test", 0.25, true)
            override val isReady = true
            override fun predictRawScore(vector: FeatureVector) = 0.27
        }
        val learner = DailyPersonalization(dao, controls)
        suspend fun refresh(at: Long, source: DailyPersonalization = learner) =
            database.withTransaction { source.refresh(participant, predictor.metadata, at, zone) }
        try {
            assertNull(refresh(midnight))
            controls.setPersonalizationEnabled(true, consent)
            repeat(12) { index ->
                insertExample(dao, participant, midnight - (20 - index) * width, index < 3)
            }
            // A previously recorded prediction whose feedback arrived after the cutoff.
            insertExample(dao, participant, midnight - 3 * width, true, answeredAt = midnight + 5_000)
            // A replay is never a learning example, even if its question was answered.
            insertExample(dao, participant, midnight - 4 * width, true, mode = "REPLAY")
            val today = requireNotNull(refresh(midnight + 1_000))
            assertEquals(3, today.fit.yes)
            assertEquals(9, today.fit.no)
            assertEquals(0.30, today.fit.threshold, 1e-9)
            assertNull(learner.thresholdFor(today, midnight - width, midnight + 1_000, zone))
            assertNull(learner.thresholdFor(today, midnight + 48 * width, midnight + 48 * width, zone))

            val repository = RoomWellbeingRepository(
                database, { predictor }, { midnight + 2_000 }, personalization = learner
            )
            repository.persistCollectionBatch(
                participant, AppConfig.CONSENT_VERSION, consent, true,
                UsageQueryBatchResult(midnight - width, midnight, midnight + 2_000,
                    UsagePermissionState.GRANTED, emptyList(), 0, UsageQueryErrorCode.NONE),
                zone
            )
            val storedPrediction = requireNotNull(dao.getLatestPrediction(participant, "test"))
            assertEquals(0.27, storedPrediction.score, 1e-9)
            assertEquals(0.30, storedPrediction.threshold, 1e-9)
            assertFalse(storedPrediction.decision)

            val restarted = DailyPersonalization(dao, SharedPrefsControlStore(app, prefs))
            assertEquals(today, refresh(midnight + 10_000, restarted))
            val tomorrow = requireNotNull(refresh(midnight + 48 * width, restarted))
            assertEquals(4, tomorrow.fit.yes)
            assertEquals(0.35, tomorrow.fit.threshold, 1e-9)
            val noNewAnswers = requireNotNull(refresh(midnight + 96 * width, restarted))
            assertEquals(tomorrow.fit, noNewAnswers.fit)
            controls.setPersonalizationEnabled(false, midnight + 96 * width)
            assertNull(restarted.thresholdFor(noNewAnswers, midnight + 96 * width, midnight + 96 * width, zone))
            assertNull(refresh(midnight + 96 * width, restarted))
            assertNull(controls.readDailyThreshold())
        } finally {
            database.close()
            app.deleteSharedPreferences(prefs)
        }
    }

    private suspend fun insertExample(
        dao: WellbeingDao,
        participant: String,
        start: Long,
        yes: Boolean,
        answeredAt: Long = start + 2 * AppConfig.WINDOW_DURATION_MS + 1_000,
        mode: String = "LIVE"
    ) {
        val width = AppConfig.WINDOW_DURATION_MS
        val end = start + width
        val window = dao.upsertFeatureWindow(
            FeatureWindowEntity(participantId = participant, startMs = start, endMs = end,
                timezoneId = "UTC", offsetSeconds = 0, screenSeconds = 0.0, sessionsStarted = 0,
                longestRunSeconds = 0.0, appSwitches = 0, previousSessionSeconds = 0.0,
                hour = 0, dayOfWeek = 0, schemaVersion = "v1", revision = 1,
                qualityStatus = "OBSERVATION_SUFFICIENT", qualityReasons = "", computedAtMs = end)
        )
        dao.insertPrediction(PredictionEntity(windowId = window, targetStartMs = end,
            targetEndMs = end + width, producedAtMs = end + 1_000, modelVersion = "test",
            score = if (yes) 0.9 else 0.4, threshold = 0.25, decision = true,
            qualityStatus = "OBSERVATION_SUFFICIENT", mode = mode))
        dao.upsertFeedback(FeedbackEntity(participantId = participant, windowId = null,
            predictionId = null, windowStartMs = end, windowEndMs = end + width,
            answer = if (yes) "YES" else "NO", responseStatus = "ANSWERED",
            askedAtMs = answeredAt, answeredAtMs = answeredAt, updatedAtMs = null, questionVersion = "q-v1"))
    }
}
