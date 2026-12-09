# Adaptive Digital Wellbeing Coach

An academic capstone project from the Samsung and Yeşilay Innovation Campus AI program. The project combined offline research on smartphone use with an Android prototype for usage awareness, self-assessment, and optional break reminders.

## Research question

Can usage signals from a completed 30-minute window predict an elevated-use proxy in the next 30 minutes? The study also evaluated whether adding 1, 3, 7, or 14 days of a participant’s own history improved predictions.

## Application preview

| Light theme | Dark theme feedback | Break reminder |
| :---: | :---: | :---: |
| <img src="assets/screenshots/app-light-theme.png" alt="Light theme of the Android app showing completed usage periods with private details redacted" width="210" /> | <img src="assets/screenshots/app-dark-theme-feedback.png" alt="Dark theme of the Android app showing Yes, No, and Skip self-assessment controls" width="210" /> | <img src="assets/screenshots/app-break-notification.png" alt="Collapsed Android notification panel showing the app’s optional break reminder" width="210" /> |
| Completed usage periods | Period-level self-assessment | Optional Android notification |

The screenshots show the existing prototype with private details masked. Android `0.8.2` uses the historical Dataset V1 fold 1 XGBoost model through ONNX Runtime. Its optional daily threshold adjustment uses local feedback while the model weights stay fixed. The final paper experiments were evaluated offline. [Android setup](android/README.md) · [Historical mobile model package](documents/mobile_model_export.md)

## System and findings

The offline pipeline reconstructed sessions from sensor events and built physical half-hour windows. Seven features from one completed window predicted a proxy defined by long sessions, late-night activity, or frequent session starts in the next window. Evaluation kept participants separate across training, validation, and test roles.

| Final main experiment | Fixed-rule F1 / AP | XGBoost F1 / AP |
| --- | ---: | ---: |
| Base proxy | 0.4505 / 0.2786 | 0.5304 / 0.5503 |
| Category_v2 proxy | 0.4253 / 0.2360 | 0.5125 / 0.4940 |

The main experiment covered 330 participants and 356,918 window pairs. The operational sensitivity analysis preserved the F1 and AP ordering. Category_v2 yielded fewer XGBoost false-positive windows per participant-day under its own label and threshold. In the primary personalization comparison, the 14-day Weighted model’s mean AP difference over General was +0.00260 (95% CI −0.00107 to +0.00710, 122 participants). This interval leaves the benefit uncertain. [Final results](documents/mpu_final_results.md) · [Independent final audit](documents/paper_experiments_final_audit.md)

**Interpretation limits.** The proxy and user feedback are distinct measures. Clinical diagnosis, notification burden in deployment, and intervention effectiveness were outside the offline evaluation. The study reused participant splits, and true local clock time and event arrival time could not be independently verified. [Scientific limitations](documents/mpu_final_results.md#yorum-sınırları)

## Repository guide

| Location | Contents |
| --- | --- |
| [`src/`](src/) | Python preprocessing, XGBoost and scikit-learn models, evaluation, bootstrap, and export. |
| [`android/`](android/) | Kotlin and Jetpack Compose prototype using UsageStatsManager, Room, WorkManager, and ONNX Runtime. |
| [`documents/`](documents/task_distribution.md) | Methods, protocols, independent audits, and historical planning records. |
| [`reports/`](reports/) · [`tests/`](tests/) | Aggregate results and figures, plus automated Python checks. |
| [`data/`](data/) | Local data layout. Raw data, participant-level outputs, and trained model files stay outside Git. |

### Methods and protocols

[Final data preparation](documents/mpu_causal_v1.md) · [Main experiment](documents/mpu_causal_v1_main_experiment.md) · [Operational sensitivity](documents/mpu_causal_v1_operational_sensitivity.md) · [Personalization](documents/mpu_causal_v1_personalization.md) · [Bootstrap](documents/mpu_final_bootstrap_protocol.md)

### Historical records

[Model development and experiments](documents/model_development_plan.md) · [Original V1 comparison](reports/model_refinement_dataset_v1/results.json) · [Initial independent audit](documents/paper_experiments_audit.md) · [Historical project schedule](documents/schedule.md)

## Setup and reproduction

The Android build and device test instructions are in the [Android guide](android/README.md#kurulum-ve-derleme-adımları). For the Python tests, create a virtual environment from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q --tb=short
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. The recorded research environment pins the installed package versions. The [reproduction guide](documents/mpu_final_reproduction.md) lists the required authorized local artefacts, checksums, and experiment commands. Use a separate workspace for commands that create research outputs. [Environment record](documents/mpu_final_environment.txt) · [Optional ONNX export dependencies](requirements-mobile-export.txt)
