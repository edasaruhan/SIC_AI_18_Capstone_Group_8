# Veri çalışma alanı

- `raw/`: İndirilen özgün veri dosyaları. Kaynak dosyalar burada değiştirilmeden tutulur.
- `processed/`: Yeniden oluşturulan oturumlar, pencere/özellik/etiket tabloları ve deney bölmeleri.

Bu klasörlerdeki veriler `.gitignore` kapsamındadır; yalnızca README ve klasör yer tutucuları izlenir. Sentetik ve küçük ortak test girdileri `tests/fixtures/` altında tutulur. Gerçek pilot kayıtları veya kişisel veri test örneği olarak kullanılmaz.

## Veri kaynağı

Başlangıç kaynağı **Mobile Phone Use Dataset**'tir. Kaynak bilgisi ve DOI [uygulama planının](../documents/concept_note_implementation_plan.pdf) kaynakçasında bulunur. Yerel veri konumları aşağıdadır; veri indirme bu reponun model kodunun görevi değildir.

Yeniden kullanım koşulları, veri temizleme kararları ve kayıt kapsamı yöntem belgelerinde ele alındı. Satır düzeyi dış aktarım yetkisi doğrulama bekliyor. [Nihai veri yöntemi](../documents/mpu_causal_v1.md) · [Paylaşım kaydı](../documents/mpu_final_reproduction.md#bekleyen-veri-paylaşımı-konusu)

## Mevcut yerel veriler

- Ham dataset kullanıcının yerel kopyasında `src/data/mobile_phone_use/` altında; ayrı bir Git dışlama kuralıyla korunuyor.
- Özgün hazırlanmış V1 paketi `data/processed/dataset_v1/` altında: `windows.csv.gz`, `participant_inventory.csv`, `summary.json`, `daily.csv.gz`, sütun açıklamaları ve kalite raporları. Özgün üretici betik `src/data/mpu_pipeline.py` altında korunur. Örnek üretim komutu: `python src/data/mpu_pipeline.py --root src/data/mobile_phone_use --out data/processed/dataset_v1 --jobs 4`. Bu komut çıktı dosyalarını yeniden yazar; mevcut deney paketini korumak için farklı bir `--out` klasörü seçin.
- Tarihsel V1 model deneyi, paketteki `usable_for_modeling` işareti ve `target_ok` koşuluyla yürütüldü. Zaman alanı üretici betiğin yerel saate kaydırılmış epoch saniyesidir; UTC zaman damgası olarak yeniden adlandırılmaz.
- Araştırma satır tahminleri/bölmeleri `data/processed/model_refinement_dataset_v1/` altında kalır. Paylaşılabilir toplu kanıtlar `reports/model_refinement_dataset_v1/` altındadır.

- Nihai `data/processed/mpu_causal_v1_final/` paketi fiziksel zaman anahtarları, dondurulmuş kat üyelikleri, ayrı hedef kapsamları ve kişiselleştirme bantlarını içerir. [Yerel kaynaklar ve üretim komutları](../documents/mpu_final_reproduction.md)
