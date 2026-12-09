# MPU nihai araştırma sürümü ve yeniden üretim kaydı

**9 Aralık 2026 · Yerel araştırma sürümü.** Bağımsız denetimin hükmü **Küçük düzeltmelerle teslime hazır**. Araştırma ve eğitim aşaması kapandı. Mevcut sonuçlar için zorunlu yeniden eğitim bulunmuyor. Denetlenen kaynaklar, `research/paper-experiments` dalında `89237a27ffba3a432776ea69ccc449d1907d9332` tabanı ve aşağıda listelenen yerel dosyalardır. [Bağımsız nihai denetim](paper_experiments_final_audit.md) · [Merkezi sonuçlar](mpu_final_results.md)

**Kategori sayımı düzeltmesi.** Tarihsel nihai denetim metninin 5. bölümünde 102 toplam ve 87 doğrulanmış paket yazıyor. Sözlükte yeniden sayılan gerçek değerler **103 veri satırı, 88 doğrulanmış paket** (76 resmî, 12 tarihsel) ve **15 inceleme kaydı**. 44 dışlama adayı ve kategori dağılımı doğru. Tarihsel metnin içeriği ve sözlük korunmuştur. [Sözlük](../reports/paper_experiments/target_definition/app_categories_v2.csv)

## Ortam ve kaynak eşliği

Çalışan ortam Python **3.11.15**, **Darwin arm64**. Kurulu 29 Python dağıtımının eksiksiz sürüm listesi `pip freeze --all` ile kaydedildi. Bu liste platforma özgü sistem kütüphanelerini ve kurulum dosyası karmalarını kapsamaz. XGBoost için uyumlu OpenMP çalışma zamanı, bootstrap için C++17 derleyicisi gerekir. ONNX ek bağımlılıkları çevrimdışı araştırma için gerekli değildir. [Tam sürüm listesi](mpu_final_environment.txt) · [Ortam kurulumu](../README.md#setup-and-reproduction)

| Yerel kayıt | Doğruladığı kapsam |
| --- | --- |
| `data/processed/mpu_causal_v1_final/manifest.json` | Ham ve tarihsel girdiler, fiziksel pencere ve oturum çıktıları, bant anahtarları, hedefler ve bölmeler |
| `reports/paper_experiments/mpu_causal_v1_main_v1/manifest.json`, `reports/paper_experiments/mpu_causal_v1_operational_v1/manifest.json` | Ana ve operasyonel model, rapor ve yerel dosya karmaları |
| `data/processed/paper_experiments/mpu_causal_v1_personalization_v1/{manifest,output_manifest}.json` | Dondurulmuş üretici, model ve kişiselleştirme çıktı karmaları |
| `data/processed/paper_experiments/prediction_delivery_final_v1/{verification,documentation_integrity}.json`, `SHA256SUMS` | Özgün teslim makbuzu, dokümantasyon güncellemesinin ayrı makbuzu ve güncel paket karmaları |
| `data/research_release_evidence/` | Güncelleme öncesi belge kopyaları, özgün paket README ve SHA-256 listesi, korunan dosyaların başlangıç karmaları |

Üretim anındaki yöntem belgelerinin karma doğrulamasında kapsamlı kopyalara bakın. Kişiselleştirme protokolü için `data/research_release_evidence/documents/mpu_causal_v1_personalization.md` altındaki özgün kopyayı kullanın. Güncel belge, deney kesimini değiştirmeden açıklar. Teslimin özgün `verification.json` kaydı paket içinde korunur. [Kişiselleştirme protokolü](mpu_causal_v1_personalization.md)

## Dokümantasyon revizyonunda kaynak karmaları

İki Python dosyasında yalnız modül açıklaması tarafsız teknik anlatıma dönüştürüldü. Modül açıklamaları çıkarıldığında Python AST'leri aynıydı ve açıklamalardan sonraki kaynak baytları birebir eşleşti. Aşağıdaki kayıt, dondurulmuş deney manifestlerinden ayrıdır.

| Dosya | Denetlenen SHA-256 | Dokümantasyon revizyonu SHA-256 |
| --- | --- | --- |
| `src/models/dataset_v1.py` | `4d11438d7ea2f306dc7e7c519257cdb9834e232c66600778efb20f9b2f355a21` | `99c3a53b832597f8e0934226e6d1b3a51cef94f816c7af89e763350e7566c9d7` |
| `src/models/refinement_exploration.py` | `e5ed5d5cd5f22dc623374c06c254711b6d5bce3f825c38fac0a73571f955843e` | `cf928ca407298b1cc7009a47c5883f632b68babfd37ea497fccb7875ac43b40d` |

Özgün deney manifestleri ve makbuzlar denetlenen sürüme aittir. Tarihsel kaynak karmalarını veya kayıtlı çalışmanın üretici imzasını doğrulamak için ayrı bir yerel çalışma kopyasında `cbc3c35a1c93ffdf999cdd9e984854243e3cf415` commit’indeki kaynakları kullanın. Güncel dosyalardaki teknik açıklamalar yeni bir araştırma koşusu anlamına gelmez.

## Komutlar ve girdiler

Mevcut yerel arşivi incelemek için repo kökünde:

```bash
.venv/bin/python -B -m src.models.causal_main_experiment preflight
.venv/bin/python -B -m src.models.causal_operational_experiment preflight
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider -rs
(cd data/processed/paper_experiments/prediction_delivery_final_v1 && shasum -a 256 -c SHA256SUMS)
```

Baştan üretim referansı aşağıdadır. Komutları yalnız ayrı bir yerel çalışma kopyasında ve yetkili kaynaklarla kullanın. Sabit çıktı yollarındaki mevcut nihai modelleri, raporları ve paketleri o kopyadan önceden ayırın. İlk MPU, dataset V1, tarihsel Category_v2, tarihsel kişiselleştirme ve ilgili model/rapor girdileri korunmalıdır. Özgün imzaları karşılaştırmak için üretim anındaki protokol kopyalarını kullanın. Özgün özel anahtar varsa önceki teslimle kimlik eşliği yalnız yerelde korunur. Veri hazırlığı ve deneyler için ayrı başlangıç anlık görüntüleri alın. Her deneyin anlık görüntüsünü gerekli girdiler hazır olduktan sonra ve o deneyin çıktılarını oluşturmadan önce kaydedin.

| Sıra | Komut |
| --- | --- |
| Veri hazırlığı için anlık görüntü | `.venv/bin/python -B -m src.data.build_mpu_causal_v1 --snapshot /mutlak/yol/asama-oncesi.json` |
| Nihai veri | `.venv/bin/python -B -m src.data.build_mpu_causal_v1 --integrity-before /mutlak/yol/veri-oncesi.json` |
| Deneyler için anlık görüntü | `.venv/bin/python -B -c 'import json; from src.models.final_prediction_delivery import snapshot; print(json.dumps(snapshot()))' > /mutlak/yol/deney-oncesi.json`. Bu komutu her deney öncesinde ilgili `--protected` yoluna yönlendirin. |
| Ana fit ve değerlendirme | `.venv/bin/python -B -m src.models.causal_main_experiment fit`, ardından `.venv/bin/python -B -m src.models.causal_main_experiment evaluate --protected /mutlak/yol/ana-oncesi.json` |
| Operasyonel fit ve değerlendirme | `.venv/bin/python -B -m src.models.causal_operational_experiment fit`, ardından `.venv/bin/python -B -m src.models.causal_operational_experiment evaluate --protected /mutlak/yol/operasyonel-oncesi.json` |
| Kişiselleştirme | `.venv/bin/python -B -m src.models.causal_personalization full --protected /mutlak/yol/kisisel-oncesi.json`; aşama sırası `validate`, `outer`, `report` olarak da yürütülebilir |
| Yerel teslim | `.venv/bin/python -B -m src.models.final_prediction_delivery` |

Bu sürüm hazırlığında fit ve üretim komutları çalıştırılmadı. [Veri ve üretim sözleşmesi](mpu_causal_v1.md) · [Ana deney](mpu_causal_v1_main_experiment.md) · [Operasyonel protokol](mpu_causal_v1_operational_sensitivity.md) · [Bootstrap protokolü](mpu_final_bootstrap_protocol.md)

## Git kapsamı

**Git’e eklenmesi önerilen yerel değişiklikler**

- `src/data/{build_mpu_causal_v1,mpu_causal_v1}.py`.
- `src/models/` altında `causal_dataset_v1.py`, `causal_main_experiment.py`, `causal_main_reporting.py`, `causal_operational_experiment.py`, `causal_operational_reporting.py`, `causal_personalization.py`, `causal_personalization_report.py`, `prediction_delivery.py`, `final_prediction_delivery.py`, `participant_bootstrap.py`, `participant_bootstrap_ap.cpp` ve mevcut değişiklikleriyle `personalization_experiment.py`, `personalization_full.py`, `personalization_metrics.py`, `personalization_report.py`.
- `tests/` altında `test_mpu_causal_v1.py`, `test_causal_personalization.py`, `test_final_prediction_delivery.py`.
- `documents/` altında `model_development_plan.md`, `paper_experiments_audit.md`, `paper_experiments_final_audit.md`, `mpu_causal_v1.md`, `mpu_causal_v1_main_experiment.md`, `mpu_causal_v1_operational_sensitivity.md`, `mpu_causal_v1_personalization.md`, `mpu_final_bootstrap_protocol.md`, `mpu_final_delivery_readme.md`, `mpu_final_results.md`, `mpu_final_reproduction.md` ve `mpu_final_environment.txt`.
- `reports/paper_experiments/` altında `mpu_causal_v1_main_v1/`, `mpu_causal_v1_operational_v1/`, `mpu_causal_v1_personalization_v1/` ve `prediction_delivery_final_v1/` dizinlerindeki toplu CSV, JSON, grafik ve PDF raporlar. Kişiselleştirme raporunun `output_manifest.json` dosyası toplu çıktı karmalarını ve yerel manifestin karmasını içerir.

**Yerelde kalacak dosyalar**

- Ana ve operasyonel raporlardaki `manifest.json` dosyaları, yerel mutlak yolları ve özel çıktı karmalarını içerir. Kişiselleştirmenin `participant_differences.png` grafiği bireysel aykırı değerleri gösterir. Üç dosya özgün yerlerinde saklanır.

- `src/data/mobile_phone_use/`, `data/raw/` ve `data/processed/` altındaki ham kayıtlar, türetilmiş kişi-pencere tabloları, kat üyelikleri, tüm satır tahminleri, eşleme ve anahtar dosyaları, zaman ve bant kayıtları, kişi metrikleri ve bunları tanımlayan hassas manifestler.
- `models/` altındaki eğitilmiş araştırma ve prototip modelleri, yerel `.venv/`, geçici çalışma dosyaları ve `data/research_release_evidence/` altındaki özel bütünlük kanıtları.

## Bekleyen veri paylaşımı konusu

Yerel teknik hazırlık ile satır düzeyi dış aktarım yetkisi ayrı durumlardır. Alıcıya ve türev veriye ilişkin izin mevcut belgelerle doğrulanamadı. Git’te izlenen tarihsel veri hazırlama PDF’sinde kaynak katılımcı kodları bulundu. Bu PDF’nin görünürlüğü, geçmiş kopyaları ve alıcı yetkisi dış paylaşım öncesinde değerlendirme bekliyor. [Tarihsel denetim](paper_experiments_audit.md#5-gizlilik-lisans-ve-git-geçmişi)
