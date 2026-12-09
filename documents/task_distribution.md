# Proje çalışma alanları

Bu belge tamamlanan araştırmayı ve Android prototipini çalışma alanları üzerinden özetler. Tarihsel planlama kayıtları [uygulama planı](concept_note_implementation_plan.pdf) ve [takvimde](schedule.md) korunur.

| Çalışma alanı | Doğrulanmış çıktı | Başlangıç noktası |
| --- | --- | --- |
| Veri hazırlama | Ham olaylardan oturum, yarım saatlik pencere, özellik ve vekil etiket üretildi. | [Nihai veri yöntemi](mpu_causal_v1.md) |
| Modelleme ve kişiselleştirme | Genel model karşılaştırmaları ve dört geçmiş süresindeki üç kişiselleştirme kolu değerlendirildi. | [Nihai sonuçlar](mpu_final_results.md) · [Kişiselleştirme protokolü](mpu_causal_v1_personalization.md) |
| Değerlendirme ve denetim | Katılımcı ayrımı, sızıntı kontrolleri, kayıtlı tahminlerden yeniden hesaplama ve güven aralıkları belgelendi. | [Bağımsız denetim](paper_experiments_final_audit.md) |
| Android prototipi | İzin, yerel saklama, kullanım dönemleri, geri bildirim ve isteğe bağlı hatırlatma akışları geliştirildi. | [Android uygulaması](../android/README.md) |
| Model entegrasyonu | Tarihsel V1 modelinin ONNX paketi oluşturuldu. Sentetik girdilerle Python ve Android skor eşliği sınandı. | [Mobil model paketi](mobile_model_export.md) |

Çok cihazlı pil ve zamanlama ölçümleri ile vekil hedefin kullanıcı geri bildirimiyle kapsamlı doğrulaması açık kaldı. Satır düzeyi dış paylaşım yetkisi ayrıca değerlendirme bekliyor. [Yeniden üretim ve paylaşım kaydı](mpu_final_reproduction.md)
