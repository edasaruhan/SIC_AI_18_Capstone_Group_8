# Raporlar ve sonuçlar

[Nihai araştırma raporu](../documents/mpu_final_results.md), deney kapsamını, metrikleri, eşlenik güven aralıklarını ve yorum sınırlarını bir araya getirir. Bu dizinde toplulaştırılmış tablolar ve görseller bulunur. Ham veriler, kişi düzeyi tahminler, kimlik eşlemeleri ve hassas manifestler yerelde saklanır.

| Rapor grubu | Kapsam |
| --- | --- |
| [Nihai ana deney](paper_experiments/mpu_causal_v1_main_v1/results.json) | Temel ve Category_v2 hedefleri için kural ve XGBoost, tarihsel fiziksel pencere kıyasları. |
| [Operasyonel duyarlılık](paper_experiments/mpu_causal_v1_operational_v1/results.json) | Belirsiz hedeflerin dahil edildiği analiz ve sabit ana modellerle genişletilmiş değerlendirme. |
| [Nihai kişiselleştirme](paper_experiments/mpu_causal_v1_personalization_v1/results.json) | General, Personal-only ve Weighted karşılaştırmaları. |
| [Toplu teslim sonuçları](paper_experiments/prediction_delivery_final_v1/) | Doğal kapsam metrikleri ve katılımcı bootstrap aralıkları. |
| [Tarihsel V1](model_refinement_dataset_v1/results.json) | Dört modelin aynı 330 kişilik kapsamda karşılaştırılması. |
| [Tarihsel keşif](model_exploration/) · [342 kişi](model_exploration_all_342/) · [eşik deneyi](model_exploration_thresholds/) | Veri hazırlama ve değerlendirme tasarımının ilk sürümleri. |

Veri, oturum, hedef ve bölme tanımlarının farklı olduğu deneyleri kendi kapsamlarında okuyun. [Yeniden üretim kaydı](../documents/mpu_final_reproduction.md)
