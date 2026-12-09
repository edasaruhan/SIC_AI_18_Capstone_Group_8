# Adaptive Digital Wellbeing Coach

Samsung ve Yeşilay Innovation Campus AI programı kapsamında geliştirilen Grup 8 bitirme projesi.

Android prototipi, tamamlanan 30 dakikalık dönemdeki telefon etkinliğini kullanarak sonraki yarım saatte yoğun kullanım olasılığını cihazda tahmin eder. Kullanıcı isteğe bağlı bir mola hatırlatması alabilir ve dönem bittikten sonra kullanımının istediğinden uzun sürüp sürmediğini bildirebilir. Yeterli Evet/Hayır yanıtı biriktiğinde uygulama kişisel karar eşiğini günlük olarak uyarlayabilir. Projenin amacı yetişkinlerde farkındalık ve öz düzenlemeyi desteklemektir. Klinik tanı ve tedavi kapsam dışındadır.

**Durum (30 Kasım 2026):** Final demosu için Android prototipi `0.8.2` hazır. **Final sunumu 1 Aralık 2026.**

- **Tarihsel V1 genel modeli.** Mobile Phone Use Dataset'teki 342 katılımcıdan uygun bulunan 330'u ile sabit kural, Logistic Regression, Random Forest ve XGBoost karşılaştırıldı. Üç test katında eğitim ve test kullanıcıları ayrı tutuldu. XGBoost'un ortalama test F1 değeri `0.527`, ortalama AP değeri `0.542`. Bu metrikler, olay kayıtlarından tanımlanan yoğun kullanım etiketi (proxy) içindir. [V1 deney sonuçları](reports/model_refinement_dataset_v1/results.json)
- **Android prototipi.** Tarihsel V1 fold 1 XGBoost, ONNX ile cihazda çalışır. Genel karar eşiği `0.25`. Kullanıcı isteğe bağlı hatırlatmaları ve günlük karar eşiği uyarlamasını açabilir. Eşik uyarlamasında XGBoost sabit kalır. Skor eşliği ve günlük arka plan işi Pixel 8 emülatöründe doğrulandı. [Model paketi](documents/mobile_model_export.md) · [Android](android/README.md)
- **Telefon pilotu.** Ayrı değerlendirme döneminde 12 uygun eşleşmenin tamamı Hayır yanıtıydı. Genel `0.25` ile çevrimdışı aday `0.85` aynı kararları verdi. Evet sınıfı F1 değeri hesaplanamadı. [Model geliştirme planı](documents/model_development_plan.md)

## Nihai çevrimdışı MPU araştırması

Araştırma ve model eğitimi tamamlandı. Nihai deneyler, sıradaki yarım saatin yoğun kullanım vekil hedefini değerlendiriyor. Android prototipi tarihsel V1 modeliyle çalışıyor.

- [Merkezi sonuçlar](documents/mpu_final_results.md) · [Nihai veri hazırlama](documents/mpu_causal_v1.md)
- [Ana deney](documents/mpu_causal_v1_main_experiment.md) · [Operasyonel duyarlılık](documents/mpu_causal_v1_operational_sensitivity.md) · [Kişiselleştirme](documents/mpu_causal_v1_personalization.md)
- [Bağımsız nihai denetim](documents/paper_experiments_final_audit.md) · [Yeniden üretim talimatları ve sürüm envanteri](documents/mpu_final_reproduction.md)

## Nereden başlamalı?

| Amaç | İlgili dosyalar |
| --- | --- |
| Android uygulamasını çalıştırmak | Android Studio’da `android/` klasörünü açın. Cihazda tahmin için derlemeden önce yerel ONNX paketi `models/mobile/dataset_v1-xgboost-fold-1-v1/` altında bulunmalıdır. Model ağırlıkları Git dışında tutulur. [Kurulum ve çalıştırma](android/README.md#kurulum-ve-derleme-adımları) · [Model paketini hazırlama](documents/mobile_model_export.md#üretim-ve-doğrulama) |
| Sonuçları kurulum yapmadan incelemek | [V1 karşılaştırma grafiği](reports/model_refinement_dataset_v1/refinement_metrics.png) · [Deney ayarları ve metrikler](reports/model_refinement_dataset_v1/results.json) · [Sonuç raporu (PDF)](documents/model_refinement_test_submission.pdf) |
| Makaledeki hedef tanımı deneyini incelemek | [Kategori dışlamalı hedefin yöntemi](documents/model_development_plan.md#makale--uygulama-kategorisine-göre-hedef-tanımı) · [V1 ve kategori v2 sonuçları](reports/paper_experiments/target_definition/category_v2_xgboost/results.json) |
| Veri ve modeli incelemek | [Oturum, pencere ve etiket üretimi](src/data/mpu_pipeline.py) · [Model karşılaştırma kodu](src/models/refinement_exploration.py) · [ONNX dışa aktarımı](src/models/mobile_export.py) |
| Testleri incelemek | [Python testleri](tests/) · [Android birim testleri](android/app/src/test/) · [Cihaz ve emülatör testleri](android/app/src/androidTest/) |

## Python ortamı ve testler

Python 3 ile repo kökünde sanal ortam oluşturun:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell'de etkinleştirme komutu: `.venv\Scripts\Activate.ps1`.

Bağımlılık listesi henüz kullanılmayan planlı araçları da içerir; tam bir ortam kilidi değildir. Kullanılan sürümler deneylerin `results.json` dosyalarında kayıtlıdır. macOS'te XGBoost için OpenMP çalışma zamanı da gerekir (`brew install libomp`). ONNX dışa aktarım testlerini de çalıştırmak için aynı ortama `python -m pip install -r requirements-mobile-export.txt` ile ek bağımlılıkları kurun.

Python testlerini ve sentetik örneği repo kökünde çalıştırabilirsiniz:

```bash
python -m pytest -q --tb=short
python -m src.models.synthetic_demo
```

V1 deneyini yeniden üretmek için `python -m src.models.refinement_exploration` komutu yerel `data/processed/dataset_v1/` paketini ve onunla eşleşen veri hazırlama betiğini kullanır. Varsayılan olarak deney raporlarını ve grafikleri yeniden yazar. [Veri yerleşimi](data/README.md)

## Belgeler

| Belge | İçerik |
| --- | --- |
| [Görev dağılımı](documents/task_distribution.md) | Beş kişinin ana işleri, destek ilişkileri ve ilk paralel çalışmalar |
| [Geliştirme notları](documents/development_notes.md) | Yöntem, değerlendirme ve netleştirilecek teknik kararlar |
| [Takvim](documents/schedule.md) | Kaynak plandaki tarihler ve teslim hedefi |
| [Literatür, veri ve teknoloji incelemesi](documents/literature_data_technology_review.pdf) | Araştırma dayanakları, veri sınırlılıkları ve teknoloji değerlendirmesi |
| [Kavram notu ve uygulama planı](documents/concept_note_implementation_plan.pdf) | Başlangıçta önerilen kapsam, mimari, deney protokolü ve görev matrisi |
| [Veri hazırlama ve model araştırması](documents/data_preparation_model_exploration.pdf) | Veri hazırlama ve mevcut çevrimdışı model araştırması raporu |
| [Model iyileştirme ve test](documents/model_refinement_test_submission.pdf) | V1 model karşılaştırması, doğrulamada ayar seçimi ve test sonuçları |
| [Mobil model paketi](documents/mobile_model_export.md) | ONNX dışa aktarımı, skor eşliği ve Android tahmin sözleşmesi |
| [İlk proje önerisi](documents/idea_proposal.pdf) | İlk fikir metni |
| [İlk öneri sunumu](documents/idea_proposal_presentation.pdf) | İlk fikir sunumu |

Başlangıç yapısı, iki ana inceleme/uygulama belgesindeki kapsamı izler. İlk öneri ve sunumdaki daha geniş fikirler güncel plana göre değerlendirilir.

## Birlikte çalışma

Her iş için kısa, açıklayıcı bir dal açın ve değişikliği pull request ile paylaşın. Açıklamaya yapılan işi ve nasıl kontrol edildiğini yazın. Ortak veri biçimi, özellik sırası veya etiket tanımı değişirse ilgili çalışma notunu da güncelleyin. Tekrar kullanılacak kodu `src/` altında, keşif çalışmalarını `notebooks/` altında tutun.
