# MPU v1 operasyonel hedef duyarlılığı

## Dış test öncesinde belirlenen protokol

Bu deney, ana deneydeki belirsizlik kontrolü nedeniyle çıkarılan 5.032 fiziksel çifti geri ekler. Nihai nedensel veri üreticisi, yedi girdi, Category_v2 sözlüğü, sabit kural ve tarihsel katılımcı rolleri korunur. Özgün V1'de hedef penceresi arşiv sonunu aşan 305 çift kapsam dışıdır. Ana deneyin fiziksel alt kümesindeki iki hedef ve yedi girdi operasyonel karşılıklarıyla eşlenir. [Veri yöntemi](mpu_causal_v1.md) · [Ana deney protokolü](mpu_causal_v1_main_experiment.md)

Her katta ana deneyin kayıtlı temel XGBoost seçimi kullanılır. Hiperparametreleri sabitlemek, kapsam değişikliğinin etkisine yeni bir aday aramasının eklenmesini önler. Altı model kendi hedefiyle ve yalnız katın eğitim katılımcılarında fit edilir. Ana deneydeki medyan, eksiklik göstergesi ve diğer XGBoost ayarları aynıdır. Her hedefin eşiği yalnız kendi iç doğrulama F1'iyle, 0,05–0,95 aralığında 0,05 adımla seçilir. Eşitlik yüksek eşik lehine çözülür. Erken durdurma ve refit uygulanmaz. Altı eşik dış test öncesinde dondurulur.

- **A — Doğal kapsam.** Ana deneyin 356.918 çifti ile duyarlılık deneyinin 361.950 çifti karşılaştırılır. Eğitim, doğrulama, etiket niteliği ve dış test kapsamı birlikte değişebilir.
- **B — Ortak kapsam.** Duyarlılık tahminleri ana anahtarlara indirilir. Her iki model aynı hedefi ve fiziksel pencereyi kullanır. Eşikler kendi seçim kayıtlarından gelir. Eğitim ve doğrulama kapsamı ile eşik değişiminin ilişkisi incelenir.
- **C — Sabit ana modeller.** Ana modeller yeniden fit edilmeden kendi dış test katlarında operasyonel kapsamın tamamında çalıştırılır. Ana eşikler korunur. 5.032 ek çift ayrı raporlanır. Bu çiftlerde operasyonel hedefin belirsizliği vardır.

Rapor, F1, AP ve FP/gün için üç kat arasındaki aritmetik ortalamayı kullanır. Confusion matrix toplandığında bu ayrı etiketlenir. FP/gün, nihai yerel tahmin tarihi–katılımcı çiftlerine göre hesaplanır. Pencere yanlış pozitifleri cihaz bildirim sayısı değildir. AP sınıf yaygınlığından etkilenir. Bu aşamada güven aralığı ve anlamlılık değerlendirmesi yapılmaz.
