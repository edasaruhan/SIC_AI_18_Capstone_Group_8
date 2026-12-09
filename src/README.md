# Python kaynak kodu

| Klasör | Kapsam |
| --- | --- |
| [`data/`](data/) | Özgün V1 ve nihai MPU olay işleme, oturum, pencere, özellik ve vekil hedef üreticileri. |
| [`models/`](models/) | Model sarmalayıcıları, eğitim ve değerlendirme girişleri, kişiselleştirme, bootstrap, teslim ve mobil dışa aktarım. |
| `evaluation/`, `integration/` | Başlangıç yer tutucuları. Çalışan değerlendirme ve dışa aktarım kodu `models/`, cihaz tarafı entegrasyon `android/` altında bulunur. |

`mpu_pipeline.py` özgün V1 üreticisidir. `build_mpu_causal_v1.py` nihai çevrimdışı veri paketini üretir. `refinement_exploration.py` tarihsel V1 model karşılaştırmasının giriş noktasıdır. Nihai deney girişleri ve yerel kaynakları [yeniden üretim kaydında](../documents/mpu_final_reproduction.md) listelenir. Model ağırlıkları ve ham arşiv yerelde tutulur.
