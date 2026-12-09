# Repo çalışma kuralları

- Çalışmaya [README](README.md), [nihai araştırma sonuçları](documents/mpu_final_results.md), [yeniden üretim kaydı](documents/mpu_final_reproduction.md) ve ilgili klasör belgeleriyle başlayın. Git durumunu, mevcut kodu ve testleri inceleyin. Araştırma ve Android prototipinin sürümlerini ayrı izleyin.
- Mevcut çalışmayı koruyun. Değişiklikleri küçük, gerekçeli ve doğrulanabilir tutun. Kapsamı genişletmeden önce bağımlılıkları açıklayın ve büyük mimari değişiklikler için onay alın.
- Dondurulmuş araştırma yöntemlerini, bölmeleri, hiperparametreleri, eşikleri, modelleri ve sonuçları koruyun. Yetkili bir yeniden üretimde veri ve ortam sürümlerini kaydedin, ayrı çıktı yolları kullanın ve manifest karmalarını doğrulayın.
- Kod değişiklikleri için uygun mevcut testleri çalıştırın. Belge değişikliklerinde içerik, sürüm ve göreli bağlantı tutarlılığını kontrol edin. Sentetik kontrolleri gerçek veri performansından, vekil etiketleri kullanıcı geri bildiriminden ayrı raporlayın.
- Ham veri, satır düzeyi tahminler, pilot kayıtları, kimlik eşlemeleri, özel anahtarlar ve hassas manifestler yerelde kalır. Dış aktarım kapsamını doğrulayın. Tarihsel belgelerdeki bilinen gizlilik konuları [yeniden üretim kaydında](documents/mpu_final_reproduction.md#bekleyen-veri-paylaşımı-konusu) izlenir.
- Tarihsel deney protokollerini ve bağımsız denetimleri özgün kayıt olarak koruyun. Güncel durumu ilgili belgede doğrulanmış kanıtla anlatın. Başlangıç planlarını ve doğrulaması eksik işleri tamamlanmış sonuçlar olarak sunmayın.
- Commit ve push için ayrı kullanıcı onayı alın. Önceki onayı sonraki işlemlere taşımayın.
