# Bağımsız bilimsel ve teknik denetim raporu

**Üç deneyin kayıtlı ana sayısal sonuçları yeniden üretildi.** V1 ve Category_v2 tahminleri doğru dış katlara ait. Kişiselleştirmenin birincil sonucu da doğrulandı. Ortak 124 kişide, 14 günlük geçmişle Weighted − General katılımcı ortalama AP farkı **+0,002981115583**. Kayıtlı %95 güven aralığı sıfırı içeriyor. Weighted modelin üstünlüğü gösterilememiş.

Makale ve paylaşım açısından üç bulgu özellikle önemli:

- **V1 ve Category_v2 için bütünüyle sızıntısız canlı tahmin iddiası desteklenmiyor.** Kayıt sonunda kapanmayan oturumların işlenişi, 12 kişinin 19 gerçek modelleme satırında tahmin anında elde edilecek girdiyi değiştiriyor. Kişiselleştirme deneyinde kullanılan satırlarda bu uyuşmazlığı bulmadım.
- **`app_switches` her zaman gerçek bir uygulama değişimi saymıyor.** 107 kişinin 9.123 modelleme penceresinde, sayılan geçişlerden en az birinin bir tarafında uygulama değeri eksik. Bu, üç deneyin ortak özellik tanımı açısından belgelenmesi gereken bir ölçüm kusuru.
- **Teslim paketi teknik olarak doğru. Satır düzeyi paylaşım yetkisi doğrulanamadı.** Ayrıca Git’teki eski veri hazırlama PDF’si, kaynak veri setindeki katılımcı kodlarıyla eşlenmiş pencere örnekleri içeriyor. Dolayısıyla gizlilik incelemesi teslim klasörüyle sınırlı tutulamaz.

Denetimi `research/paper-experiments` dalında, `89237a2` üzerinde yaptım. Hesapları bellekte yürüttüm. Dosya değiştirmedim, model eğitmedim, araştırma tahmini veya yeni bootstrap üretmedim, genel test paketini çalıştırmadım. Başlangıç ve bitişte çalışma ağacında aynı iki mevcut değişiklik vardı: model geliştirme planının çalışma kopyası ve Git’te henüz izlenmeyen teslim üreticisi.

## 1. Özgün V1 XGBoost deneyi

### DOĞRULANDI — Kohort, hedef ve dış test hesabı

342 ham katılımcı dosyasının birleşik SHA-256 değeri kayıtla eşleşti. Hazırlanmış tablodaki 443.781 pencerenin 372.349’u geçerliydi. Kişinin tam zaman ızgarasında iki bitişik pencerenin de geçerli olması koşulunu uygulayınca 366.362 hedefli satır kaldı. Katılımcı ve gün koşullarını yeniden hesaplayınca **330 kişi, 362.255 modelleme satırı ve 41.968 pozitif** elde ettim. Dışlanan 12 kişiye 4.107 hedefli satır aitti. [Uygunluk üretimi](../src/data/mpu_pipeline.py#L551) · [Veri doğrulama kodu](../src/models/dataset_v1.py#L55)

Uygunluk için ekran olayı, en az yedi geçerli pencere eşdeğer günü, en az yedi aktif ekran günü ve günlük ortalama en az bir oturum başlangıcı aranıyor. Aktif gün için başlangıçla birlikte en az 12 geçerli yarım saat gerekiyor. Günlük ortalama başlangıç sayısı ise en az 24 geçerli yarım saati bulunan günlerden hesaplanıyor. Bu ayrıntılar, “en az yedi gün telefon kullananlar” biçiminde özetlendiğinde kaybolur. [Günlük sayaçlar](../src/data/mpu_pipeline.py#L262)

Yedi girdi, tamamlanan yarım saatteki üç saatle sınırlanmış ekran süresi, oturum başlangıç sayısı, en uzun tek oturum örtüşmesi, uygulama değişim sayacı, pencere **başlangıcına** kadar son kapanmış oturumun sınırlanmış süresi, pencere başlangıç saati ve haftanın günüdür. Katılımcı kimliği, uygulama kategorisi, temiz ekran süresi ve hedef bileşenleri modele girmiyor. Girdi `[s, s+30 dk)`, tahmin anı `s+30 dk`, hedef penceresi `[s+30 dk, s+60 dk)`. Kaydırma, geçersiz satırlar elenmeden önce kişi içinde yapılıyor. [Özellik şeması](../src/models/dataset_v1.py#L13) · [Pencere üretimi](../src/data/mpu_pipeline.py#L158) · [Hedef kaydırması](../src/data/mpu_pipeline.py#L206)

330 kişinin ham olaylarından oturumları kurarak üç bileşeni ve birleşik etiketi kontrol ettim:

| Bileşen | Gerçekte uygulanan kural |
|---|---|
| Uzun oturum | Hedef yarım saate pozitif süreyle değen, kapanmış, **tam süresi** en az 20 dakika ve en fazla 3 saat olan oturum |
| Gece kullanımı | Kaynak yerel saatinde 00.00–05.00 içindeki yarım saatte geçerli kapanmış oturum örtüşmelerinin toplamı en az 300 saniye |
| Sık başlangıç | Pencerede başlayan ve kayıtta sonradan kapanan en az 6 oturum. Açık oturumdaki tekrarlı `Unlocked` yeni başlangıç sayılmıyor. Üç saati aşarak kapanan oturumun başlangıcı sayılıyor. |
| Birleşik hedef | Üç bileşenin mantıksal VEYA’sının sonraki bitişik, geçerli penceredeki değeri |

Dolayısıyla “önümüzdeki yarım saatte 20 dakika telefon kullanacak” ifadesi hedefi yanlış tarif eder. Örneğin daha önce başlamış uzun bir oturumun son kısa parçası hedef penceresine değebilir. [Oturum geçerliliği](../src/data/mpu_pipeline.py#L84) · [Uzun oturumun pencereye atfı](../src/data/mpu_pipeline.py#L165)

Dış `GroupKFold` bölmelerini ve tohum 42 ile iç `GroupShuffleSplit` ayrımını yeniden kurdum. Üç katın her birinde **176 eğitim, 44 doğrulama ve 110 test** kişisi var. Kat içindeki üç küme ayrık. Her kişi yalnız bir kez dış testte ve kayıtlı bütün XGBoost OOF satırları o kişinin gerçek test katında. Üç XGBoost adayı arasında konfigürasyon ve 0,05–0,95 karar eşiği iç doğrulama F1’iyle seçilmiş. Eşitlikte ilk konfigürasyon ve yüksek eşik tercih ediliyor. Seçim sonrası yeniden fit veya erken durdurma yok. Kayıtlı modellerin medyanlarını ilgili eğitim satırlarından ayrıca hesaplayıp eşledim. Kat bazlı hiperparametre veya eşik seçiminde dış test skorunu kullanan bir yol bulmadım. [Bölme kodu](../src/models/threshold_exploration.py#L51) · [Model seçimi](../src/models/refinement_exploration.py#L69) · [Fit içindeki ön işleme](../src/models/tree_models.py#L36)

| Kayıtlı dış test tahminlerinden bağımsız hesap | V1 | Category_v2 |
|---|---:|---:|
| F1, üç katın aritmetik ortalaması | **0,526880517** | **0,509755697** |
| AP, üç katın aritmetik ortalaması | **0,541978274** | **0,482536644** |
| FP / değerlendirilen katılımcı-gün, üç katın aritmetik ortalaması | **2,350093652** | **1,562409464** |
| Toplam yanlış pozitif pencere | 20.709 | 13.769 |
| Toplam değerlendirilen katılımcı-gün | 8.812 | 8.812 |

F1, eşiklenmiş kararların `2TP/(2TP+FP+FN)` değeridir. AP, bağlı skorları birlikte alan, recall artışlarını precision ile ağırlıklandıran ortalama kesinliktir. Yanlış alarm paydasını kişi ve **tahmin anının kaynak yerel tarihi** üzerinden yeniden saydım. Kat paydaları 2.931, 2.940 ve 2.941. Tek uygun pencerenin bulunduğu kısmi tarih de bir gün sayılıyor. Yayımlanan değer önce kat içinde FP/gün hesaplanıp üç oranın eşit ağırlıkla ortalanmasıyla elde ediliyor. Her FP bir pencere kararıdır. Cihazda gönderilmiş bildirim sayısı ayrıca ölçülmemiştir. [Metrik kodu](../src/models/real_data_exploration.py#L77) · [V1 yerel gün ve kat ortalaması](../src/models/refinement_exploration.py#L57) · [Kayıtlı karşılaştırma](../reports/paper_experiments/target_definition/category_v2_xgboost/comparison.csv)

### KRİTİK — Kayıt sonundaki açık oturum, bazı girdilerde gelecek bilgisine bağımlılık yaratıyor

Özgün üretici, bir oturumu özellik hesabına ancak daha sonra `Off` olayı bulunursa ekliyor. Normal biçimde kapanacak bir oturum için tahmin anına kadar geçen süreyi üç saatle sınırlamak nedensel olarak uygulanabiliyor. Ancak kaydın sonuna kadar kapanış gelmeyen oturum geriye dönük olarak tamamen düşüyor. Tahmin anındaki cihaz, bundan sonra kapanış gelip gelmeyeceğini bilemez. [Oturumun listeye eklenmesi](../src/data/mpu_pipeline.py#L112) · [Özelliklerin bu listeden üretilmesi](../src/data/mpu_pipeline.py#L158)

**Gerçek etkisi:** 77 kişinin kaydı açık oturumla bitti. O anda bilinebilen başlangıç ve geçen süreyi hesaba katınca **12 kişinin 19 modelleme girdisi** değişti. Bu, V1 satırlarının yaklaşık %0,0052’si. Category_v2 aynı girdileri devralıyor. Önceki örneklemli kesme testlerinin sıfır uyuşmazlık bulması bu uç durumu dışlamamış. Kişiselleştirmede fiilen kullanılan genel arşiv, kişisel geçmiş ve test satırlarında aynı uç durumdan etkilenen satır sayısını ayrı ayrı **sıfır** buldum. [Özgün örneklemli test](../src/data/mpu_pipeline.py#L289) · [Kişiselleştirmenin açık oturum hesabı](../src/models/personalization_data.py#L74)

**Düzeltme ve eğitim gereği:** Tarihsel OOF rakamları doğru. Makalede bunları mevcut arşiv üreticisinin sonuçları olarak verip 19 satırlık istisnayı açıklamak eğitim gerektirmez. Tam tahmin-anı eşliği veya düzeltilmiş özelliklerle elde edilmiş performans ileri sürülecekse açık oturum kuralı düzeltilmeli ve etkilenen V1/Category_v2 eğitim, seçim ve test aşamaları yeniden yürütülmelidir. Mevcut skorlardan bu düzeltmenin performans etkisi çıkarılamaz.

### ÖNEMLİ — Uygulama geçişi ve yerel saat ölçümlerinin sınırları

- **Uygulama geçişi.** Kod üç sistem önekini eliyor, ardından ardışık `App_Value` değerlerini karşılaştırıyor. İki tarafta da tanımlı bir uygulama paketi bulunmasını şart koşmuyor. Ham kayıtlardan özgün sayacı yeniden ürettim. **33.437 sayılmış geçişte** en az bir uç eksik uygulama değeriydi. Bunlar **9.123 uygun girdi penceresine ve 107 kişiye** yayıldı. Gerçek bir uygulama değişimi olup olmadığı bu kayıtlardan bilinemez. Üç deneyde de özellik, “gözlenen App işaretlerindeki değişim sayacı” olarak tanımlanmalı ve eksik değerin etkisi açıklanmalı. Bu raporlama düzeltmesi eğitim gerektirmez. Yalnız doğrulanabilen paket değişimlerini kullanan bir modele performans atfetmek yeniden eğitim gerektirir. [App olaylarının okunması ve sayılması](../src/data/mpu_pipeline.py#L148)
- **Saat ve gece etiketi.** Üretici `ts_raw/1000 + (timezone+1)×3600` kullanıyor. Seçili 330 kişinin kaynak tarih sınırları içindeki 3.570.677 ham Screen/App satırında, ayrı `ts` alanıyla bu formülü karşılaştırdım. Yinelenen kayıtlar ayıklanmadan önce **73 kişide 41.813 olayda en az beş dakikalık fark** vardı. Hangi alanın fiilî yerel saati daha iyi temsil ettiğini bu karşılaştırma çözmüyor. Gece hedefi, gün sınırları ve FP/gün için “kaynak yerel saati” ifadesi korunmalı. Gerçek yerel saat iddiası için saat doğrulaması gerekir. Mevcut tanımı açıklamak eğitim gerektirmez. [Zaman dönüşümü](../src/data/mpu_pipeline.py#L63)

## 2. Category_v2 alternatif hedef deneyi

### DOĞRULANDI — Hedef çıkarımı ve karşılaştırma tasarımı

Sözlüğün ilk sürümünde 70 kayıt ve 34 dışlama adayı, ikinci sürümünde 103 kayıt var. İkinci sürümde 88 kayıt kaynakla doğrulanmış olarak işaretli. Dışlanan 44 paketin **12’si mesajlaşma, 18’i harita/navigasyon/ulaşım ve 14’ü müzik/podcast** grubunda. Seçim, paket kimliği, kaynakta bildirilen işlev, olay sıklığı ve atfedilen süre üzerinden yapılmış. Snapchat ve Skype gibi karma kullanımlar tutulmuş. iVoox podcast ağırlıklı kabul edilmiş, genel radyo tutulmuş. Taksi çağırma ulaşım kapsamına alınmış. Snapchat’in Mart 2016 tarihli kendi duyurusu, o dönemde sohbet ve Stories işlevlerinin birlikte bulunduğunu doğruluyor. [Sözlük v1](../reports/paper_experiments/target_definition/app_categories_v1.csv) · [Sözlük v2](../reports/paper_experiments/target_definition/app_categories_v2.csv) · [Snap’in 2016 tarihli duyurusu](https://newsroom.snap.com/chat-2.0?lang=en-GB)

Kaynağın sensör belgesi App olayını ön plan uygulaması değiştiğinde üretilen paket kaydı olarak tanımlıyor. Nihai etiket kodu süreyi aynı oturum içinde olaydan sonraki olaya veya güvenilir sınıra kadar ileri taşıyor. Beş dakikalık kesme yalnız önceki kapsam karşılaştırmasında kullanılmış. Nihai yöntemde ekran sıfırlaması, çelişkili eşzamanlı işaret ve gözlemsiz V1 yarım saati atfı kesiyor. Önceki uygulama yeni oturuma taşınmıyor. Bilinmeyen süre, doğrulanmış bir dışlama gibi çıkarılmıyor. Uzun oturumda dışlanan aralığın iki yanındaki kısa parçalar birbirine eklenmiyor. Gece saatleri ve 300 saniye eşiği korunuyor. [Atıf ve boşluk kodu](../src/models/category_targets.py#L34) · [Kalan süre ve etiket bileşenleri](../src/models/category_targets.py#L131) · [Önceki 300 saniyelik kapsam hesabı](../src/models/audit_app_categories.py#L97)

**10 saniye eşiğinin dayanağını ham veriden yeniden hesapladım.** 365.262 kapanmış başlangıcın 309.366’sında kapanıştan önce paket biçimli kayıt vardı. Bunların 279.138’i ilk 10 saniyedeydi. Gecikmenin 90. yüzdeliği **9,806 saniye** çıktı. Bu ön sayım güvenilirlik veto kurallarından önceki dağılımdır. Uygulanan kural ilk güvenilir paket için çalışır, tekrarlı kilit açmayı ayrı başlangıç saymaz. Belgede 10 saniye doğru biçimde araştırma varsayımı olarak belirtilmiş. [İlk paket kuralı](../src/models/category_targets.py#L80) · [Karar gerekçesi](model_development_plan.md#L90)

330 kişinin **429.613 tam ızgara satırında** boş dışlama sözlüğüyle üç V1 bileşeni ve birleşim birebir üretildi. Aynı ham olaylarla v2 kurallarını bellekte uygulayıp kayıtlı 362.255 hedef satırıyla karşılaştırdım. Katılımcı, gerçek pencere anahtarı, uygunluk ve kat üyeliği aynı. Alternatif dosya yalnız yeni hedefleri taşıyor ve eğitim kodu iki koşul için aynı yedi özellik değerini kullanıyor. [Boş sözlük denetimi](../src/models/category_targets.py#L271) · [Özellik ve anahtar eşliği](../src/models/category_target_experiment.py#L100)

| V1 → Category_v2 | Satır |
|---|---:|
| 0 → 0 | 320.287 |
| 0 → 1 | **0** |
| 1 → 0 | **12.074** |
| 1 → 1 | 29.894 |

Her bileşeni de ayrı kontrol ettim. Yeni pozitif oluşmadı. Uzun oturumda 6.682, gecede 844 ve sık başlangıçta 5.905 bileşen pozitifi düştü. Bir pencere birden fazla bileşende değişebildiği için bu sayılar birleşik düşüş olarak toplanamaz.

Üç eğitimde V1’in kat bazlı **derinlik/ağaç sayısı 5/150, 3/300, 5/150** sabit tutulmuş. V1’in karar eşikleri 0,25 / 0,25 / 0,30 iken Category_v2 için iç doğrulamada aynı F1 seçim kuralıyla 0,30 / 0,30 / 0,25 elde edilmiş. Kaydedilen eğrilerin kazananlarını, seçim kaydını, model karmalarını ve dış test tahminlerinin bu kayda bağını doğruladım. 5–6 Aralık’taki karar kayıtlarında sözlük, hedef ve sabit hiperparametre kararı alternatif modelin dış değerlendirmesinden önce yer alıyor. Performansa göre sonradan kategori değiştirilmesine ilişkin kanıt bulmadım. **Deney, seçilmiş hiperparametreleri sabit tutan kontrollü karşılaştırmadır.** [Eğitim ve seçim](../src/models/category_target_experiment.py#L183) · [Donmuş seçim ve model kontrolü](../src/models/category_target_experiment.py#L222)

### ÖNEMLİ — AP ve yanlış alarm farkının anlamı

Pozitif oranı **%11,585’ten %8,252’ye** düştü. AP’nin referans düzeyi sınıf yaygınlığıyla birlikte değişiyor. FP sayısında ise hem negatifin tanımı hem karar eşiği değişti. Bu nedenle savunulabilir sonuç, *aynı kişiler ve pencereler üzerinde, her tanımın kendi etiketine göre ölçülen performans ve alarm yükünün yukarıdaki değerlere değiştiğidir*. Kullanıcıyı daha az rahatsız etme, istenmeyen kullanımı daha iyi tanıma veya daha iyi bir müdahale sonucu gösterilmedi. Bu yorum düzeltmesi eğitim gerektirmez. [Hedef karşılaştırma tablosu](../reports/paper_experiments/target_definition/category_v2_xgboost/comparison.csv)

Paket kimliği o anda yapılan işi kanıtlamıyor. Örneğin LINE ve Viber aramayı da desteklemelerine rağmen mesajlaşma ağırlıklı sayılmış. Sözlüğün süre dökümünde temiz hedef ekran süresinin **%20,72’si doğrulanmamış paketlere** ait. Ayrıca düzenli sensörden bir kayıt gelen yarım saatin tamamında App değişimlerinin yakalandığı garanti edilemiyor. Kategori tasarımı aynı kohortun, dış kat kişilerini de içeren **etiketsiz olay ve süre dağılımından** yararlanmış. Bu, sonuçları görerek eşik ayarlamaya dair kanıt oluşturmuyor, fakat sözlüğün bağımsız bir popülasyonda geliştirilmiş gibi sunulmasını engelliyor. Uygun düzeltme kapsamı ve belirsizliği makalede belirtmektir. Eğitim gerektirmez. [Sözlük gerekçeleri](../reports/paper_experiments/target_definition/app_categories_v2.csv#L6) · [Atıf ve kapsam kaydı](../data/processed/paper_experiments/target_definition/labels_category_v2/summary.json)

## 3. Tam V1 kişiselleştirme deneyi

### DOĞRULANDI — Eğitim kaynakları, zaman kesimi ve etiket erişilebilirliği

2.402 fit kaydının model ve skor karmalarını denetledim. İlgili genel ve kişisel eğitim satırlarını yeniden kurup kayıtlardaki veri karmalarıyla eşledim.

- **General** yalnız o katın 176 genel eğitim katılımcısını kullandı. Katlara göre 185.276 / 187.267 / 184.912 eğitim satırı vardı. İlgili dış test kişisi, o katın genel eğitiminde veya seçiminde bulunmadı.
- **Personal-only** yalnız hedef kişinin ilgili geçmiş bandındaki erişilebilir satırları kullandı.
- **Weighted** General ile aynı genel havuzu ve yalnız hedef kişinin kişisel satırlarını kullandı. Başka dış test kişisinin geçmişinin karıştığı kayıt bulmadım. [Eğitim girdilerinin denetimi](../src/models/personalization_experiment.py#L57) · [Veri karmalarının fit kaydına bağlanması](../src/models/personalization_full.py#L107)

İlk kısmi yerel gün atlanıyor. Ortak fit kesimi 15. günün başlangıcı. Kişisel geçmiş kesimden önceki son 1, 3, 7 veya 14 gün. Aynı kişinin 15–21. günlerdeki test pencereleri dört koşulda aynı. Her gün en az 24 geçerli yarım saat ve her test tarihinde değerlendirilebilir çift aranıyor. Bant başında önceki uygulama ve oturum durumunun dışarıdan taşınmasını önleyen eşzamanlama kuralı var. Kesimi aşan girdi–hedef çiftleri kullanılmıyor. Test haftasında model güncellenmemiş. Bütün General skorlarının ve eşiklerinin dört N boyunca aynı olduğunu satır düzeyinde doğruladım. [Zaman ve bant kodu](../src/models/personalization_data.py#L114) · [Ortak haftanın kurulması](../src/models/personalization_data.py#L174)

**27,38 gün ile 13 saat 12 dakika farklı soruların cevabıdır.** Ham olaylardan bağımsız hesabım şu sonucu verdi:

| Hedef penceresi bittikten sonra beklenen bilgi | Bulgum |
|---|---|
| Geçerli süre katkısının kapanış veya üç saatlik zarfla çözülebilmesi | 48.627 çiftte gecikme, sonlu azami 10.799,881 saniye |
| Pencerede başlayan bütün oturumların kapanması | 39.117 sonlu gecikme, sonlu azami **2.365.241,816 saniye ≈ 27,38 gün**. Ayrıca 76 kapanışsız aday |
| Birleşik ikili etiketin olası devamlar arasında gerçekten değişebilir kalması | 41.556 çiftte gecikme, sonlu azami **47.525,309 saniye ≈ 13 saat 12 dakika**. Hedef bitişinden üç saat sonra hâlâ belirsiz 10 çift |

Örneğin başka bir bileşen kesin pozitifse açık oturumun kapanışı birleşik etiketi değiştiremez. Deney daha ihtiyatlı davranıp ilgili bütün bileşenler için yeterli kanıt bekliyor. Her kişisel N bandında tutulan satırların nominal hedef bitişini ve ham olaylardan hesaplanan kanıt zamanını fit kesimine karşı kontrol ettim. N koşullarındaki 6.004 / 20.433 / 49.568 / 101.271 geçmiş satırının tamamı kurala uydu. Bunlar iç içe geçmiş satır kümeleridir. Etiket için açık oturuma yapay `Off` verilmemiş. Sabit bir üç saat veya 27,38 gün tamponuna güvenilmiyor. Bu doğrulama **olay zamanına** ait. Cihazdan gerçek teslim gecikmesini ölçen bağımsız bir varış saati yok. [Bileşen kanıt zamanları](../src/models/personalization_data.py#L88) · [Kesim ve önekten doğrulama](../src/models/personalization_data.py#L126)

### DOĞRULANDI — Kohortlar, ağırlıklar ve seçimler

330 kişiden 80’i yetersiz süre, 64’ü geçmiş günlerinin kapsamı, 15’i test günlerinin kapsamı, 8’i her test gününde değerlendirilebilir çift olmaması nedeniyle dışarıda kaldı. **163 zaman-uygun kişi, 49.947 benzersiz test penceresi ve 1.141 kişi-gün** kaldı. Test haftasında hiç pozitif olmaması kişiyi dışlamıyor. Kişisel model için en az 12 uygun geçmiş satırı ve iki eğitim sınıfı gerekiyor. Weighted tek sınıflı kişisel geçmişi genel havuzla kullanabiliyor. Bir günlük koşulda 36 kişide tek sınıf, üç kişide hiç kullanılabilir geçmiş yoktu. Eğitilemeyen kollar için tahmin satırı üretilmedi. [Kişi ve model uygunluğu](../src/models/personalization_data.py#L194)

| Geçmiş | N bazında üç kol, kişi / pencere | Daha geniş General–Weighted, kişi / pencere |
|---|---:|---:|
| 1 gün | 124 / 38.300 | 160 / 49.011 |
| 3 gün | 157 / 48.157 | 163 / 49.947 |
| 7 gün | 162 / 49.627 | 163 / 49.947 |
| 14 gün | 163 / 49.947 | 163 / 49.947 |

Dört N’de ortak üçlü kohort **124 kişi, 38.300 pencere, 868 kişi-gün**. Katlarda 39 / 42 / 43 kişi bulunuyor. Sürenin etkisini değerlendirmek için bu kohort uygun. N bazlı tablolarda süreyle birlikte katılımcı bileşimi de değişiyor. Geniş 14 günlük kapsamda 163 kişinin yalnız 160’ında AP farkı tanımlı. [Kohortların kurulması](../src/models/personalization_experiment.py#L129) · [Kayıtlı karşılaştırmalar](../reports/paper_experiments/personalization_v1/full-20261206/comparisons.csv)

Genel satır sayısı `g`, kişisel satır sayısı `p`, kişisel/genel toplam ağırlık oranı `r` ise genel satır başına `1/(1+r)`, kişisel satır başına `r·g/[p·(1+r)]` uygulanıyor. Toplam ağırlık `g`, iki grubun toplam ağırlık oranı `r`. Ağırlık dizisi birleştirilmiş eğitim satırlarıyla aynı indekste kuruluyor. Ağırlık sınıflandırıcıya veriliyor. Her kolun medyanları kendi fit satırlarından ağırlıksız öğreniliyor. [Ağırlık formülü](../src/models/personalization_experiment.py#L73) · [İndeks ve sınıf ağırlığı kontrolleri](../src/models/tree_models.py#L13)

Kayıtlı **iç doğrulama skorlarından** %1, %5, %20 oranlarını ve kol başına eşikleri yeniden seçtim. Her N’de tanımlı kişi AP’leri eşit ağırlıkla ortalanıyor, ardından dört N eşit ağırlıkla birleştiriliyor. Oran eşitliğinde küçük oran kazanıyor. Eşik seçiminde en az bir pozitif iç doğrulama hedefi olan kişilerle aynı kişi-sonra-N ortalaması F1 için alınıyor, eşitlikte yüksek eşik kazanıyor. Bu son kural, eşik seçiminde pozitif içermeyen haftaların yanlış alarmlarını doğrudan cezalandırmıyor. Dış değerlendirmede bu haftalar korunmuş. [Seçim kodu](../src/models/personalization_metrics.py#L41)

| Kat | Seçimde kullanılan uygun iç kişi | Seçilen oran | General / Personal-only / Weighted eşiği | İç / dış fit |
|---|---:|---:|---|---:|
| 1 | 24 | %5 | 0,25 / 0,05 / 0,25 | 378 / 405 |
| 2 | 23 | %1 | 0,20 / 0,05 / 0,20 | 361 / 452 |
| 3 | 26 | %1 | 0,20 / 0,05 / 0,20 | 408 / 398 |

Toplam **1.147 iç fit**: 3 General, 271 Personal-only, 873 Weighted. **1.255 dış aşama kişisel fit**: 606 Personal-only, 649 Weighted. Genel toplam **2.402**. Dış aşamada üç General artefaktı yeniden kullanılmış. Üç katın seçim dosyası, iç skor karmaları, dış iş listesi ve sonuç dosyaları birbirine bağlanıyor. Birincil karşılaştırmanın ortak 124 kişi ve 14 günlük Weighted − General AP olarak belirtildiği zaman damgalı proje talimatı da tam koşunun dış sonuçlarından önce mevcut. Bunu yalnız sonuçlarla aynı commit’te yer alan protokole dayanarak söylemiyorum. Resmî bir önkayıt belgesi görmedim. [Seçimlerin dondurulması](../src/models/personalization_full.py#L166) · [Dış aşama](../src/models/personalization_full.py#L210)

### DOĞRULANDI — Birincil nokta tahmini ve istatistiksel yorum

| Ortak 124 kişide katılımcı ortalama AP | 1 gün | 3 gün | 7 gün | 14 gün |
|---|---:|---:|---:|---:|
| General | 0,428690 | 0,428690 | 0,428690 | 0,428690 |
| Personal-only | 0,136182 | 0,235093 | 0,301334 | 0,347126 |
| Weighted | 0,429540 | 0,429605 | 0,431923 | 0,431671 |

Teslim skorlarından kişi başına AP’yi ve sonra aynı kişi içindeki farkları hesapladım. Birincil 124 farkın hepsi tanımlı. Ortalama **+0,002981115583**. Kayıtlı %95 GA **[−0,000155966076, +0,007021534981]**. Yedi günlük fark **+0,003232835076**, kayıtlı aralığı **[+0,000305630102, +0,006492178784]**. Yedi gün ikincil karşılaştırmadır ve çoklu karşılaştırma düzeltmesi yoktur. Keşifsel raporlanması uygundur. Personal-only’nin geçmişle iyileştiği ve dört sürede de ortalama AP bakımından General’in gerisinde kaldığı sonucu destekleniyor. Birincil aralığın sıfırı kapsaması üstünlük iddiasını desteklemiyor. Modellerin eşdeğerliği de sınanmış değil. [Metrik tablosu](../reports/paper_experiments/personalization_v1/full-20261206/metrics.csv) · [Eşlenik farklar ve kayıtlı aralıklar](../reports/paper_experiments/personalization_v1/full-20261206/comparisons.csv)

Bootstrap kodunda örnekleme birimi **katılımcı**. Her dış katta kendi kişi sayısı kadar yerine koyarak çekim yapılıyor. Aynı kişinin bütün haftasından hesaplanan kol ve N değerleri aynı çekim çokluğunu alıyor. Bu, ortak kohorttaki süreler arası farkların eşleşmesini koruyor. N’ye özgü farklı kohortlar kendi kapsamlarında ayrıca değerlendiriliyor. AP ve recall pozitif hedef yoksa, precision pozitif karar yoksa, F1 kendi paydası sıfırsa tanımsız. Katılımcının tanımsız karşılaştırması ilgili tekrardaki paydaya girmiyor. Hiç tanımlı çift kalmayan tekrar sayılıyor. `default_rng(42)`, 10.000 tekrar ve %2,5–%97,5 yüzdelikleri uygulanmış. Bu aralık, sabit modeller ve seçimler altında katılımcı değişkenliğini ölçüyor. Modeli başka bir eğitim örnekleminde yeniden kurmaktan doğacak belirsizliği kapsamıyor. [Bootstrap uygulaması](../src/models/personalization_metrics.py#L122)

**DOĞRULANAMADI — Tarihsel aralık uçlarının bu denetimde birebir üretimi.** JSON ve CSV’deki uçlar eşleşiyor. Özgün rapor kodunda farklı bir hesap yoluyla yapılan ikinci bootstrap kontrolünü ve başarılı kontrol kaydını inceledim. Bu denetimde yeni bootstrap çalıştırmadığım için uçları kendim yeniden elde etmiş saymıyorum. Nokta tahminini, paydaları ve eşleşmeleri ise bağımsız olarak yeniden hesapladım. [Özgün ikinci kontrol](../src/models/personalization_report.py#L247)

### ÖNEMLİ — Sonuçların geçerli olduğu popülasyon ve zaman düzeni

Genel eğitim havuzu **hazır tarihsel arşiv** varsayımına dayanıyor. Katılımcı saat kaymasını geri alarak kontrol ettim. **163 kişinin tamamında**, dolayısıyla ortak 124 kişinin de tamamında, genel eğitim havuzunda kişisel fit kesiminden daha geç mutlak tarihli hedef penceresi vardı. Kişinin kendisi genel eğitimden ayrı ve kendi testi zamanda ileride. Buna karşılık deney, bütün eğitim ve seçimlerin gerçek dünyada ortak bir tarihte bitirildiği prospektif dağıtımı göstermiyor. [Arşiv ve kişi ayrımı](personalization_protocol.md#L15)

Ayrıca 342→330 seçimi tüm kayda, 330→163 seçimi 21 günlük süre ve gelecekteki gözlenebilirliğe, 163→124 seçimi ise kısa kişisel geçmişin eğitilebilirliğine bağlı. Test etiketinin pozitif değerine göre seçim bulmadım. Bununla birlikte kayıt sürekliliği ve yeterli kişisel sınıf çeşitliliği olan kullanıcılar daha fazla temsil ediliyor. **Düzeltme:** Makalede 124 kişiyi birincil eşlenik kohort, 163 kişiyi zaman-uygun kohort olarak ayrı tanımlayın. Yeni kullanıcıların tümüne veya gerçek zamanlı dağıtıma genelleme yapmayın. Mevcut sonuçları doğru raporlamak eğitim gerektirmez. [Kohort kuralları](../src/models/personalization_data.py#L185)

## 4. Katılımcı tahmin teslim paketi

**DOĞRULANDI.** Üç ana CSV’yi, üç tamamlayıcı CSV’yi ve README’yi inceledim. Altı CSV’nin SHA-256 değerleri teslim kayıtlarıyla eşleşti. Kişi ve pencere belirteçlerini yerelde kaynak anahtarlardan kontrol ettim. Tahmin olasılıklarını yalnız sayısal toleransla değil, **kaynakta kayıtlı ondalık metinleriyle** karşılaştırdım. [Teslim üreticisi](../src/models/prediction_delivery.py#L388) · [Teslim README’si](../data/processed/paper_experiments/prediction_delivery_v1/README.md)

| Ana dosya | Sütun | Tahmin satırı | Doğrulanan kapsam |
|---|---:|---:|---|
| Özgün V1 | 4 | 362.255 | 330 kişi, gerçek dış test OOF satırları |
| Category_v2 | 4 | 362.255 | V1 ile birebir aynı kişi ve pencere |
| Kişiselleştirme | 9 | 584.671 | 163 kişi, 49.947 benzersiz pencere |
| **Toplam** | | **1.309.181** | **Tahmin kaydı sayısı** |

İlk iki dosya tam olarak `participant_id, fold, probability, y_true` içeriyor. Sıra ortak, anahtarlı ve zamansal değil. Kaynak `(kişi, pencere)` anahtarı üzerinden eşliği doğruladım. Dört sütunlu biçimin bir sonucu olarak, alıcı dosyalardan birini ayrı sıralarsa ortak satır numarası pencere eşliğini kaybeder. Özgün dosyaların karmalarını ve sırasını korumak yeterli. Hocanın final XGBoost için istediği dört sütunlu dosya hazırlanmış. [Dışa aktarım ve sıra](../src/models/prediction_delivery.py#L413)

Kişiselleştirmede opak pencere kimliği, model kolu, geçmiş süresi, gerçek etiket, donmuş eşik ve ortak kohort bayrağı kaynakla eşleşti. Uygunluk dosyasından üç karşılaştırma kohortunu ve eksik kolları yeniden kurdum. İki gün dosyası gerçek pencere tarihlerinden sayılan 8.812 ve 1.141 kişi-günü verdi. Teslimden kişiselleştirmenin **396 yayımlanmış metrik özetini ve 217 karşılaştırmanın nokta tahmini ile eşlenik kişi sayısını** yeniden ürettim. Kişi ortalaması, eşit kat ortalaması ve havuzlanmış pencere hesapları kayıtla uyumlu. Aynı pencerenin farklı kollar ve N’ler için tekrarlanması nedeniyle 1.309.181’i örneklem büyüklüğü olarak kullanmak yanlış olur. [Özet tablolar](../reports/paper_experiments/personalization_v1/full-20261206/metrics.csv) · [Teslimde kohortların açıklaması](../data/processed/paper_experiments/prediction_delivery_v1/README.md#L24)

**MİNÖR — Tarihsel bootstrap çekiminin dışarıdan birebir tekrarı.** Paket bağımsız, katmanlı ve eşlenik bootstrap için yeterli. Tarihsel kod kat içinde özgün kişi sırasını, alıcı ise takma kimlikleri görüyor. Aynı tohum aynı indeksleri üretse de bunlar farklı kişilere karşılık gelebilir. Bu, nokta tahminini değiştirmez. Sonlu Monte Carlo aralığının son basamaklarını etkileyebilir. **Çözüm:** Tarihsel aralığı sürümleyerek kaydedin. İzinli bir gelecek doğrulamasında takma kimliklerin standart sırasından üretilen aralığı ayrı sürüm olarak raporlayın. Özgün kişi sırasını veya gizli anahtarı paylaşmaya gerek yok. Model eğitimi gerektirmez. [Teslimde bootstrap açıklaması](../data/processed/paper_experiments/prediction_delivery_v1/README.md#L71)

## 5. Gizlilik, lisans ve Git geçmişi

**ÖNEMLİ — Satır düzeyi türevlerin paylaşım yetkisi açıkça kurulmamış.** Veri sağlayıcısı 342 kişinin anonimleştirilmiş kaynak kopyasını ve istenen atfı açıklıyor. Özgün yayın, uygulama içi bilgilendirilmiş onamı ve hassas erişilebilirlik/bildirim olayları için özel bilgilendirmeyi bildiriyor. CRAWDAD’ın arşiv koşulları kaynağa atıf yapılmasını, kişileri yeniden tanımlamaya çalışılmamasını ve veri setinin yeniden dağıtılmamasını istiyor. Arşiv daha sonra IEEE DataPort’a taşınmış. İncelediğim metinler, bu projedeki **katılımcı-pencere düzeyindeki tahmin ve etiketlerin belirli bir akademik alıcıya iletilmesini** açıkça düzenlemiyor. Tam onam formunu, yerel kopya edinilirken kabul edilen sözleşmeyi ve alıcıya özel kurumsal yetkiyi doğrulayamadım. Aynı çalışma kapsamında kullanım, ham veriyi yeniden dağıtmaktan farklıdır. Bu fark tek başına izin belgesi sağlamaz. [Veri sağlayıcısı](https://sites.google.com/view/mobile-phone-use-dataset) · [Özgün yayın, §§4.4–4.6](https://pielot.org/pubs/Pielot2017-UbiComp-Engagement.pdf) · [CRAWDAD kullanım koşulları](https://rcweb.dartmouth.edu/RCStaff/crawdad/faq.html) · [IEEE DataPort’a geçiş](https://www.crawdad.org/)

Teslimin altı CSV’sinde özgün katılımcı kodu, zaman damgası, uygulama paketi, ham özellik, sensör kaydı veya kimlik eşleme anahtarı bulunmadığını doğruladım. Gizli anahtar teslim klasörünün dışında. Teslim ve özel dizindeki on yol Git tarafından dışlanıyor. İncelenen yerel Git referanslarının geçmişinde araştırma tahmin CSV’leri veya eğitimli model dosyaları görünmüyor. Buna karşın ortak takma kimliklerle davranış örüntüleri birleştirilebiliyor. Teslimin kendi içinde yalnız **kat, benzersiz test penceresi sayısı ve pozitif pencere sayısı** kullanıldığında 163 kişinin **161’i** bu üçlü bakımından tekil. Bu, gerçek kimlik tespiti yapıldığı anlamına gelmez. Bağlanabilirlik riskinin somut bir ölçüsüdür. [Git dışlamaları](../.gitignore#L11) · [Takma kimlik üretimi](../src/models/prediction_delivery.py#L388)

**ÖNEMLİ — Git’teki eski raporda kaynak koduyla eşlenmiş kişi-pencere örnekleri var.** `95aa5c1` ile eklenen veri hazırlama PDF’sinin 3. sayfasında üç kaynak katılımcı kodu davranışsal örneklerle birlikte geçiyor. 14. sayfada beş başka kaynak koduyla **15 pencerenin** pencere numarası, saati, ekran süresi ve oturum başlangıçları yer alıyor. Sekiz kodun da gerçek kaynak envanterinde bulunduğunu doğruladım. Üretici betiğin komut satırı yardımında da iki gerçek kaynak kodu örnek verilmiş. Bunlar kişilerin adları değil, ancak özgün veriyle doğrudan bağ kurulmasını sağlıyor. “Hassas satır düzeyi içerik hiç commit edilmedi” iddiası bu nedenle desteklenmiyor. **Çözüm:** Yeni dış paylaşım öncesi eski PDF ve örnek kodları ekip ve kurumla değerlendirin. Kamusal örnek gerekiyorsa sentetik kodlar ve sentetik pencereler kullanın. Geçmiş sürümlerin görünürlüğünü de hesaba katın. Eğitim gerektirmez. [Veri hazırlama raporu, s. 3 ve 14](data_preparation_model_exploration.pdf) · [Komut satırı örneği](../src/data/mpu_pipeline.py#L474)

**MİNÖR — Teslim README’sinin başlığı yanlış anlaşılabilir.** Üst satırdaki “Satır düzeyi paylaşım yetkisi açık” ifadesi izin verilmiş gibi okunabiliyor. Aynı belgenin gizlilik bölümü ise yetkinin henüz doğrulanmadığını doğru açıklıyor. Önerilen ifade **“Satır düzeyi paylaşım izni henüz doğrulanmadı.”** İzin netleşene kadar altı teslim CSV’si, ham ve işlenmiş kişi tabloları, kişi düzeyindeki skor ve metrikler, kişiye özel modeller, bölme listeleri ve özel anahtar yerel veya yetkili erişim altında tutulmalı. Bu düzeltme eğitim gerektirmez. [README başlığı](../data/processed/paper_experiments/prediction_delivery_v1/README.md#L3) · [Aynı belgenin gizlilik bölümü](../data/processed/paper_experiments/prediction_delivery_v1/README.md#L84)

## 6. Teknik bütünlük, testler ve kanıt sınırı

| Aşama | Bağımsız denetim sonucu |
|---|---|
| Git geçmişi | `af64193` hazırlanmış V1 üzerindeki model deneyini, `46d7bba` veri üreticisini, `88b5c84` kategori deneyini, `89237a2` tam kişiselleştirmeyi kaydediyor. Teslim üreticisi çalışma ağacında. Yalnız son commit’i alan biri teslim üreticisini edinemez. |
| Önceki artefaktlar | Category_v2 seçiminde korunan **48** dosya ve kişiselleştirmede korunan **67** dosya için güncel SHA-256 değerlerini tarihsel kayıtlarla eşledim. 342 ham dosyanın ve ayrı olarak 330 kişilik kohortun birleşik karmaları da eşleşti. |
| Kişiselleştirme | 2.402 model ve bunlara bağlı 2.402 skor dosyasının karmaları, eğitim satırı karmaları, rol, iş listesi ve satır sayıları eşleşti. Kayıtlı seçimlerden dış çıktıya uzanan karma zinciri tutarlı. |
| Ortam | Python 3.11.15, NumPy 2.4.6, pandas 3.1.0, scikit-learn 1.9.1, XGBoost 3.2.0 ve joblib 1.6.0 deney kayıtlarında var. Katlar, ayarlar, tohumlar ve seçim ızgaraları mevcut. `requirements.txt` tam ortam kilidi değil. |
| Category_v2 üretici sürümü | Eğitim kodu karması `6bcd7c70…`, mevcut doğrulama sürümü `ebf9a51e…`. Oturumdaki değişikliği bellekte geri uygulayınca **tam eğitim karmasını** elde ettim. Fark grafik lejantı, doğrulamada CSV okuma seçeneği ve rapora iki karma alanının eklenmesiydi. İlk ve son karşılaştırma CSV’leri bayt düzeyinde aynı. Eğitim işlevinde değişiklik bulmadım. |
| Teslim bütünlüğü | Altı CSV bugün kaynaklarla birebir eşleşiyor. Önceki teslim kaydındaki **7.945 dosya** sayısı, üreticinin çalışırken yaptığı önce/sonra karşılaştırmasının kaydıdır. Bu 7.945 dosyanın tarihsel iki kopyasını bugün ayrı ayrı karşılaştırmış değilim. |

Yeniden üretim için en önemli küçük eksik, teslim üreticisinin sürümlenmemiş olması ve Category_v2’nin tam eğitim sürümünün tek başına Git commit’inden alınamaması. İzinli bir sonraki bakımda kod sürümü ve ortam tanımı arşivlenebilir. Satır düzeyi verileri Git’e koymak veya model eğitmek gerekmez. [Category_v2 üretici karmaları](../src/models/category_target_experiment.py#L443) · [Tam koşu manifesti](../src/models/personalization_full.py#L62) · [Teslimin önce/sonra kontrolü](../src/models/prediction_delivery.py#L687)

**DOĞRULANDI — 123 ile 121+2 farkı.** 6 Aralık oturumlarının gerçek komut ve terminal çıktılarını inceledim. Tam kişiselleştirme aşamasında geçici ONNX bağımlılık dizini `PYTHONPATH` üzerinden verilmiş ve **123 test geçmiş**. Teslim aşamasında temel `.venv` ile **121 geçmiş, 2 atlanmış**. İki test, aynı ONNX dışa aktarım testinin eksik değer bulunan/bulunmayan iki parametrelemesi. Testte `onnx`, `onnxruntime` ve `onnxmltools` için `importorskip` var. Temel ortamda bu modüller yok. Toplam test sayısında bir azalma veya iki başarısız araştırma testi görmedim. [ONNX testleri ve bağımlılık koşulu](../tests/test_mobile_export.py#L12)

Teslim aşamasındaki genel `pytest` çağrısı gerçekten sentetik model eğitimi, skor üretimi ve bootstrap kodunu tetiklemiş. Bu işlem yalnız dışa aktarım için gerekenden genişti. Testler sentetik girdiler ve geçici model yolları kullanıyor. Gerçek araştırma artefaktlarının değiştiğine dair kanıt bulmadım. Mevcut model, skor ve koruma karmaları da bunu destekliyor. Android cihaz testlerinin o aşamada çalıştırılmamış olması bu çevrimdışı hesapları geçersiz kılmaz. Cihazda özellik eşliği, gerçek bildirim davranışı veya müdahale etkisi için ayrıca cihaz/pilot kanıtı gerekir. [Sentetik model testi](../tests/test_refinement_exploration.py#L90) · [Bootstrap testi](../tests/test_personalization.py#L169)

### İncelenen ve doğrulanamayan kaynaklar

- **İnceledim:** AGENTS.md, README, görev dağılımı, geliştirme notları, takvim, model planı, kişiselleştirme protokolü, ilgili klasör belgeleri, araştırma ve uygulama PDF’leri, özgün kaynak yayın ve sensör belgeleri, iki kategori sözlüğü, veri/model/teslim kodları, test kaynakları, Git geçmişi ve ilgili proje oturumlarının yöntem kararları ile test çıktıları. [Model planı](model_development_plan.md) · [Kişiselleştirme protokolü](personalization_protocol.md)
- **Gerçek artefakttan bağımsız doğruladım:** Katılımcı envanteri, tam ve uygun pencere sayıları, ham olaylardan hedefler ve zaman bağımlılıkları, modelleme girdilerindeki belirtilen kusurlar, dış kat üyelikleri, kaydedilmiş seçimler, kişisel eğitim satırları, model/skor karmaları, teslim eşliği, katılımcı-günler, ana metrikler ve karşılaştırmaların nokta tahminleri.
- **Önceki kayda dayanan hususlar:** Tarihsel bootstrap uçlarının ikinci çalıştırmada da elde edilmesi, modellerin ilk kaydetme/yükleme anındaki skor eşliği ve teslim anındaki 7.945 dosyalık önce/sonra karşılaştırması. Bunların kod ve kayıtlarını inceledim. Yeni inference veya bootstrap ile tekrar etmedim.
- **DOĞRULANAMADI:** Tam onam metni ve türev paylaşımı için alıcıya özel izin, her paketin 2016 sürümündeki bütün işlevleri, kullanıcının bir oturumdaki gerçek amacı, eksik olaylar arasındaki gerçek ön plan durumu, gerçek yerel saat ve olay teslim gecikmesi. Klinik bağımlılık, kullanıcının istemediği kullanım ve müdahale başarısı bu üç deneyin ölçtüğü sonuçlar arasında bulunmuyor.

## 7. Sekiz nihai hüküm

1. **Özgün V1 güvenilir mi?** Evet, tanımlanmış davranışsal proxy’nin arşiv üzerindeki katılımcı-ayrık OOF performansı olarak. Girdilerin her satırda bütünüyle canlı ve sızıntısız olduğu iddiası, 19 satırdaki somut karşı örnek nedeniyle savunulamaz.
2. **Category_v2 güvenilir mi?** Evet, aynı girdiler, katlar ve sabit V1 hiperparametreleriyle yapılan kontrollü hedef tanımı karşılaştırması olarak. Paket düzeyinde atıf, gerçek işlev ve kullanıcı niyeti hakkındaki yorumu sınırlar.
3. **Kişiselleştirme güvenilir mi?** Evet, hazır genel arşiv ve tanımlanmış kohortlarla yapılan kişi-içi ileri hafta karşılaştırması olarak. Birincil sonuç Weighted üstünlüğünü göstermiyor. Personal-only daha fazla geçmişle iyileşiyor ve ortak kohortta General’in altında kalıyor.
4. **Tahmin paketi teknik olarak doğru ve yeterli mi?** Evet. Dört sütunlu özgün V1 talebini, kaynak hassasiyetini, eşlenik analizleri ve metrik yeniden hesabını karşılıyor. Tarihsel bootstrap uçlarının aynı tohumla birebir tekrarı için gereken özgün sıralama paylaşılmamış.
5. **Paylaşım yetkisi çözülmüş mü?** Hayır. Hocaya kontrollü erişim ile kamuya açık dağıtım ayrı değerlendirilmelidir. Eski Git PDF’sindeki kaynak kodlu kişi-pencere örnekleri de bu incelemeye alınmalıdır.
6. **Hocanın ilk üç talebi karşılanmış mı?** **Teknik içerik bakımından evet.** Kategori hedefi deneyi yapılmış, üç kişiselleştirme kolu dört geçmiş süresinde karşılaştırılmış ve seçili XGBoost’un dört sütunlu dış test CSV’si hazırlanmış. Birinci talep, sonradan açıkça kararlaştırılan sabit hiperparametre tasarımıyla yerine getirilmiş. Üçüncü talepte dosyanın hazır olması ile paylaşım yetkisi ayrı durumlardır.
7. **Makale yazımından önce zorunlu düzeltme var mı?** **Yeni eğitim zorunlu değil.** Yöntem ve sonuç anlatımında 19 satırlık zaman bağımlılığı, eksik App değerli geçişler, kaynak yerel saati, retrospektif kohort seçimi, hazır arşiv varsayımı ve proxy’nin klinik sınırı açıkça yer almalı. Satır düzeyi teslimden önce izin ve eski PDF’nin görünürlüğü çözülmeli. Tam nedensel, düzeltilmiş V1 performansı iddia edilecekse yeniden eğitim gerekir.
8. **Hangi çalışmalar isteğe bağlı veya geleceğe ait?** Eksik App kayıtlarına ve kategori atfına duyarlılık analizi faydalı bir ek analizdir. Takma kimlik sırasıyla sürümlenmiş bootstrap tekrar üretilebilirliği iyileştirir. Bağımsız kohort, ortak mutlak takvim kesimli prospektif değerlendirme ve kullanıcı geri bildirimiyle müdahale doğrulaması gelecek çalışmadır. Bunlar mevcut üç deneyin doğrulanmış betimleyici sonuçlarını yazmak için önkoşul değildir.

## 8. Aksiyon tablosu

| Önem | Bulgu | Aksiyon | Yeniden eğitim |
| --- | --- | --- | --- |
| KRİTİK | V1 ve Category_v2’de 12 kişinin 19 girdi satırı kapanışın daha sonra kayda geçmesine bağlı. | İstisnayı makalede bildir. Tam tahmin-anı eşliği istenecekse açık oturum girdilerini düzelt ve iki deneyi yeniden değerlendir. | Raporlama için hayır. Düzeltilmiş performans için evet. |
| ÖNEMLİ | Eksik App değeri içeren 33.437 sayılmış geçiş, 9.123 uygun pencereye ve 107 kişiye yayılıyor. | Üç deneyde `app_switches` tanımını ve eksik değer etkisini açıkla. Yalnız doğrulanmış paket geçişlerine dayanan bir özellik değerlendirilecekse eksik olay kuralını önceden belirle. | Açıklama için hayır. Özellik değiştirilirse evet. |
| ÖNEMLİ | Sabit kaynak saati dönüşümü ile ayrı ham `ts` alanı arasında uyuşmazlık var. | Gece, gün kesimi ve FP/gün için kaynak yerel saati tanımını belirt. Gerçek yerel saat iddiası gerekiyorsa zaman alanlarını doğrula. | Raporlama veya yalnız metrik paydası değişikliği için hayır. Eğitim girdisi, hedef veya eğitim bölmesi değişirse evet. |
| ÖNEMLİ | Eski PDF’de kaynak katılımcı kodlu örnekler, üretici betiğin yardımında gerçek kaynak kodu örnekleri var. | PDF’nin 3. ve 14. sayfalarını ve betik örneklerini ekiple değerlendir. Yetki alındığında sentetik örnekler kullanmayı ve eski sürümlere erişimi ayrıca ele al. | Hayır. |
| ÖNEMLİ | Satır düzeyi paylaşım izni doğrulanmadı. Ortak takma kimlik deneyler arası bağlantı sağlıyor. | Alıcıya özel yetkiyi, kullanım koşullarını ve onam kapsamını doğrula. O zamana kadar kişi düzeyi dosyaları ve özel anahtarı yetkili erişim altında tut. | Hayır. |
| ÖNEMLİ | Category_v2’de sınıf yaygınlığı, negatif tanımı ve karar eşikleri değişiyor. Paket atfı belirsizlik içeriyor. | Metrikleri her proxy’nin kendi tanımıyla raporla. Kategori kapsamını ve belirsiz süreleri makalede belirt. | Hayır. |
| ÖNEMLİ | Kişiselleştirme kapsamı yeterli kayda ve eğitilebilir geçmişe bağlı. Genel havuz hazır arşiv varsayımını kullanıyor. | Birincil ve geniş kohortları, takvim varsayımını ve genellenebilirlik sınırını açıkla. Yedi günlük bulguyu keşifsel sun. | Mevcut sonuçların raporlanması için hayır. |
| MİNÖR | Teslim üreticisi sürümlenmemiş. Category_v2’nin tam eğitim sürümü yalnız Git commit’inden edinilemiyor. Bağımlılık listesi tam ortam kilidi içermiyor. | Onaylı bir bakımda üretici ve eğitim kodu sürümlerini arşivle. Sürüm, karma ve bağımlılık kayıtlarıyla yeniden üretim tarifini tamamla. | Hayır. |
| MİNÖR | Takma kimlik sırası ile özgün kişi sırası farklı. Tarihsel bootstrap uçları teslimden aynı tohumla birebir elde edilemeyebilir. | Tarihsel uçları sakla. İzinli yeni doğrulamada takma kimlik sırasıyla hesaplanan aralığı ayrı sürüm olarak raporla. | Hayır. |
| MİNÖR | Teslim README’sindeki denetim anına ait başlık izin verilmiş gibi okunabiliyordu. | Başlık “Satır düzeyi paylaşım izni henüz doğrulanmadı.” olarak düzeltildi. | Hayır. |
