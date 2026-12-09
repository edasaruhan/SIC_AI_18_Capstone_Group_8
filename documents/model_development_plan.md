# Model geliştirme ve deney kaydı

Bu dosya tamamlanan model araştırmasını, yöntem kararlarını ve geliştirme sırasında kaydedilen deney kanıtlarını bir araya getirir. İlk aşama planı ve doğrulama günlükleri tarihsel kayıtlardır.

## Mevcut çalışma durumu

| Alan | Güncel kayıt |
| --- | --- |
| Araştırmanın durumu | Araştırma eğitimleri tamamlandı. Nihai sonuçlar ve yerel tahmin teslimi doğrulandı. |
| Nihai sürüm | Araştırma geliştirme kapandı. Nihai yöntem belgeleri, toplu raporlar ve yerel yeniden üretim kaynakları sürüm envanterinde kayıtlı. |
| Doğrulanan çıktılar | 2.395 tamamlanmış fit, üç ana CSV'de 1.286.921 dış test kaydı ve 36 tamamlayıcı katılımcı bootstrap aralığı doğrulandı. |
| Açık değerlendirme | Satır düzeyi dış paylaşım yetkisini ve tarihsel PDF örneklerinin görünürlüğünü yetkili kapsamda değerlendir. |
| Yerel ve dış teslim | Yerel araştırma paketi doğrulandı. Katılımcı düzeyinde dış aktarım yetkisi açık. |

## Makale — Birleşik sonuçlar ve nihai yerel teslim

Ana ve operasyonel deneyler için doğal kapsam, fiziksel kesişim ve aynı yeni vekil etiket karşılaştırmaları ayrı kaydedildi. Üç dış kat ortalaması korunarak 12 eşlenik genel karşılaştırmanın F1, AP ve FP/katılımcı-gün aralıkları katılımcı bootstrap ile hesaplandı. 14 günlük birincil kişiselleştirme AP farkı +0,0026005312, %95 aralık [−0,0010725681, +0,0071040666]. [Merkezi araştırma raporu](mpu_final_results.md) · [Bootstrap protokolü](mpu_final_bootstrap_protocol.md)

Yerel `data/processed/paper_experiments/prediction_delivery_final_v1/` paketinin üç ana CSV'si, eşleme ve payda tabloları, eşikler ve SHA-256 doğrulaması hazır. Önceki 330 katılımcı takma kimliği korundu. 15.245 tarihsel ve nihai kaynak dosyasının işlem öncesi ve sonrası karması eşleşti. Eğitim artefaktları korunuyor. Bağımsız nihai denetim **Küçük düzeltmelerle teslime hazır** hükmünü verdi. Araştırma ve eğitim aşaması kapandı. Zorunlu yeniden eğitim bulunmuyor. [Denetim](paper_experiments_final_audit.md) · [Teslim sözleşmesi](mpu_final_delivery_readme.md) · [Yeniden üretim kaydı](mpu_final_reproduction.md)

## Makale — Nihai nedensel kişiselleştirme v1

Donmuş 330 kat üyesinden 162 kişi, 48.998 pencere ve 1.134 kişi-günle zaman açısından uygun. Dört N ve üç kolda ortak test 122 kişi, 37.132 pencere ve 854 kişi-gün. Genel eğitim arşivleri donmuş eğitim üyelerinin alt kümelerinden geliyor. 557.307 bant üyeliği ham olay zamanından yeniden oynatıldı. 1.131 iç fit ve 1.246 dış kişiselleştirme fiti tamamlandı. Üç General modeli iç aşamada eğitildi ve dış aşamada yeniden kullanıldı. Weighted oranları kat sırasıyla 0,05 / 0,01 / 0,01.

Birincil 14 günlük Weighted − General kişi-ortalama AP farkı +0,002600531. %95 eşlenik katmanlı bootstrap aralığı [−0,001072568, +0,007104067], tanımlı 122 çift. Aralık sıfırı içeriyor. Personal-only'nin AP ve F1'i geçmişle arttı ve dört N'de de General değerlerinin altında kaldı. Ortak A kapsamındaki Personal-only FP/gün 28,89'dan 14,96'ya düştü, General 3,73. Weighted 14 günlük FP/gün farkı +0,282. Bunlar pencere ölçümleridir.

Tarihsel ve yeni üç kollu ortak kapsamlar 121 kişide ve 36.901 fiziksel test penceresinde kesişti. Zaman-uygun listelerin kesişimi 161 kişi ve 48.767 fiziksel pencereydi. 8.084 korunan dosyanın karması bu deney aşamasında eşleşti. Nihai yerel tahmin teslimi yukarıda kayıtlı. [Protokol ve yöntem farkları](mpu_causal_v1_personalization.md) · [Tam sonuçlar](../reports/paper_experiments/mpu_causal_v1_personalization_v1/results.json)

## Makale — Operasyonel hedef duyarlılığı v1

Nihai veride 330 kişi ve 361.950 fiziksel çift kullanıldı. Ana 356.918 çiftin iki hedefi ve yedi girdisi birebir eşleşti. Eklenen 5.032 çiftte 4.607 iki hedefte, 228 yalnız temel hedefte ve 197 yalnız Category_v2'de belirsiz. Ağaç konfigürasyonları ana kayıttaki 5/150 ile sınırlı. Temel eşikler 0,25 / 0,25 / 0,30, Category_v2 eşikleri 0,25 / 0,30 / 0,25.

Üç kat ortalaması F1/AP/FP-gün, temel sabit kural için 0,4519 / 0,2811 / 1,6958 ve XGBoost için 0,5321 / 0,5492 / 2,3050. Category_v2 sabit kural için 0,4277 / 0,2389 / 2,0901 ve XGBoost için 0,5130 / 0,4942 / 1,6834. Ana bulguların yönü korundu. Ortak pencerelerde XGBoost F1 ve AP farkları küçük, FP/gün her iki hedefte arttı. Sabit ana modellerle genişletilmiş değerlendirmede de FP/gün arttı. Kişiselleştirme ve nihai yerel teslim sonraki aşamalarda tamamlandı. [Protokol](mpu_causal_v1_operational_sensitivity.md) · [Tam sonuçlar](../reports/paper_experiments/mpu_causal_v1_operational_v1/results.json)

## Makale — Ana Rule-based ve XGBoost deneyleri v1

Nihai ortak kapsam 330 kişi ve 356.918 çifttir. Üç katın her birinde 176 eğitim, 44 iç doğrulama ve 110 dış test üyesi kullanıldı. Temel hedefte üç aday yalnız iç doğrulama F1 ile seçildi. Üç katta da derinlik 5 ve 150 ağaç seçildi. Temel eşikler 0,25 / 0,25 / 0,30, Category_v2 eşikleri 0,30 / 0,30 / 0,25. Alternatif hedef aynı kat ayarlarıyla üç ayrı fit kullandı.

Üç dış kat ortalamasında temel sabit kural F1/AP/FP-gün 0,4505 / 0,2786 / 1,6477 ve XGBoost 0,5304 / 0,5503 / 2,1958. Category_v2 sabit kural 0,4253 / 0,2360 / 2,0346 ve XGBoost 0,5125 / 0,4940 / 1,4719. 8.028 korunan dosyanın karması eşleşti. Kat, negatif/pozitif ve fiziksel pencere karşılaştırmaları sonuç dizininde. Kural bazlı hedef duyarlılığı, kişiselleştirme ve nihai yerel tahmin teslimi sonraki aşamalarda tamamlandı. [Protokol](mpu_causal_v1_main_experiment.md) · [Tam sonuçlar](../reports/paper_experiments/mpu_causal_v1_main_v1/results.json)

## Makale — Nihai nedensel veri hazırlama v1

`mpu_causal_v1_final` yalnız eksik App paketlerini atlayan ana sayacı kullanır. İlk oturum sınırlı sayaç ve ilk nedensel paket tarihsel olarak korunur. Nihai kişiselleştirme takvimi, aynı fark yeniden doğrulanırken son doğrulanmış farkı taşır. Saat kalibrasyonu, oturumlar ve hedeflerin belirsizlik kontrolü ilk nedensel sürümle eşleşti.

Ana ortak deneyde 330 kişi ve 356.918 hedef çifti, kural bazlı duyarlılıkta 330 kişi ve 361.950 çift var. Kişiselleştirmede 162 zaman-uygun kişi ve 48.998 test penceresi var. Dört geçmiş süresinde ve üç kolda ortak kapsam 122 kişi ve 37.132 pencere. Donmuş üyelik, fiziksel anahtarlar ve boş Category_v2 sözlüğü eşliği doğrulandı. 143 test geçti, ONNX gerektiren iki mevcut mobil test atlandı. İlk paket, özgün deneyler ve ham veri korunuyor. Bu veri hazırlama aşamasını nihai eğitim ve karşılaştırmalar izledi. [Sonuçlar](mpu_final_results.md) [Karar kaydı ve sonuçlar](mpu_causal_v1.md)

## Makale — Özgün V1’in bağımsız bilimsel ve teknik denetimi

Bu bölüm ilk denetimin inceleme anındaki bulgularını kaydeder. Nihai yöntem ve teslim, [ayrı nihai denetimde](paper_experiments_final_audit.md) değerlendirildi.

Kayıtlı dış test tahminlerinden V1 için F1 0,526881, AP 0,541978 ve FP/katılımcı-gün 2,350094 doğrulandı. Category_v2 için aynı ölçütler sırasıyla 0,509756, 0,482537 ve 1,562409. Kişiselleştirmede 124 kişilik ortak kohortta 14 günlük Weighted − General AP farkı +0,002981 olarak yeniden hesaplandı. Kayıtlı %95 güven aralığı [−0,000156, +0,007022] sıfırı kapsıyor. Aralığın uçları tarihsel kayıttan aktarıldı.

- **Zamansal bağımlılık.** V1 ve Category_v2’nin ortak girdilerinde 12 kişiye ait 19 satır, kayıt sonunda oturumun açık kalmasından etkileniyor. Kişiselleştirmede kullanılan satırlarda bu uyuşmazlık görülmedi.
- **Ölçüm.** Eksik App değerleri `app_switches` sayacında 9.123 uygun pencereyi etkiliyor. Kaynak yerel saatinin sabit kayması, ayrı ham saat alanıyla uyuşmayabiliyor. Gece etiketi, gün kesimleri ve FP/gün bu saat varsayımıyla yorumlanmalı.
- **Gizlilik ve yetki.** Eski veri hazırlama PDF’sinde kaynak katılımcı kodlarıyla eşlenmiş örnek pencereler var. Üretici betiğin komut satırı yardımında da özgün katılımcı kodları örnek verilmiş. Satır düzeyi tahminlerin paylaşım izni henüz doğrulanmadı.
- **Yeniden üretilebilirlik.** Teslim üreticisi sürümlenmemiş. Category_v2’nin tam eğitim kodu sürümü ayrı arşiv kaydı gerektiriyor. Bağımlılık listesi tam kilit içermiyor ve teslimdeki takma kimliklerle tarihsel bootstrap çekimi aynı tohumla birebir eşlenemiyor.

Önem seviyeleri, önerilen işlemler ve yeniden eğitim koşulları [tam denetim raporunun aksiyon tablosunda](paper_experiments_audit.md#8-aksiyon-tablosu) kayıtlı.

## Kaynaklar ve kapsam

- [README](../README.md): Araştırma sorusu, proje kapsamı ve başlangıç yapısı.
- [Proje çalışma alanları](task_distribution.md): Araştırma ve prototip çıktıları.
- [Geliştirme notları](development_notes.md): Veri, etiket, değerlendirme ve mobil kısıtlar.
- [Tarihsel takvim](schedule.md): Başlangıçta hedeflenen aşamalar.
- [Veri](../data/README.md), [kaynak kod](../src/README.md), [raporlar](../reports/README.md) ve [bağımlılıklar](../requirements.txt): Mevcut çalışma alanları ve başlangıç araçları.
- [Literatür, veri ve teknoloji incelemesi](literature_data_technology_review.pdf) ile [uygulama planı](concept_note_implementation_plan.pdf): Ayrıntılı yöntem ve araştırma sınırlılıkları.

Araştırma sorusu: Çok kullanıcılı veriden öğrenilen bilgi, kişiselleştirmenin ilk günlerinde yalnızca kişisel veriye göre fayda sağlıyor mu; bu katkı kişisel geçmiş arttıkça nasıl değişiyor?

İlk kaynak 342 katılımcılı Mobile Phone Use Dataset'tir; ilişkili yayın 337 kullanıcıyı analiz eder. Veri setinde doğrudan istenmeyen kullanım etiketi yoktur. Tamamlanan 30 dakikalık pencerenin özellikleri sonraki pencerenin yoğun kullanım proxy sonucunu tahmin eder. Kullanıcı geri bildirimi ayrı bir etiket kaynağıdır. Proje farkındalık desteğidir; tanı, tedavi veya bağımlılık azalması iddiası üretmez.

Başlangıç yöntemleri sabit kural ve Logistic Regression; ana modeller Random Forest ve XGBoost'tur. Kişiselleştirmede, kişisel geçmişe daha yüksek örnek ağırlığı verilerek ortak veride yeniden eğitim sınandı. LSTM, yeni model aileleri, backend, ekran görüntüsü veya kaydırma analizi bu planın ilk kapsamına eklenmez. Tarihsel V1 modelinin ONNX paketi ve emülatörde skor eşliği doğrulandı. Fiziksel cihazdaki eşdeğer model doğrulaması açık kaldı.

İlk repo incelemesinde yalnızca README ve yer tutucular vardı. Bu başlangıç gözlemidir; güncel kod/deney kanıtları üst takip tablosunda ve günlükte yer alır. 11 Kasım'da hazırlanmış V1 verisi ve özgün üretim betiği incelendi.

## İlerleme ölçütleri

Bir iş, ilgili kod, test veya doğrulanmış çıktı mevcut olduğunda tamamlanır. Sentetik kontroller gerçek veri performansından; proxy etiketler kullanıcı geri bildiriminden ayrı değerlendirilir. İlerleme kayıtları deney amacı, veri/bölme/ayarlar, sonuçlar, önemli kararlar ve açık bağımlılıklarla sınırlı tutulur. Ayrıntılı sayılar ve ortam sürümleri ilgili deney JSON dosyalarında yer alır.

## Makale — Uygulama kategorisine göre hedef tanımı

**6 Aralık 2026 · Tarihsel deney kaydı.** Kategori dışlamalı hedef ve V1'e karşı kontrollü XGBoost karşılaştırması doğrulandı. Kişiselleştirme ve tahmin teslimi daha sonra tamamlandı.

### Sabit karşılaştırma zemini

Final kaynak kaydı [V1 deney raporu](../reports/model_refinement_dataset_v1/results.json). Özgün yedi özellik sırasıyla `screen_s`, `sessions_started`, `longest_run_s`, `app_switches`, `prev_session_s`, `hour`, `dow`. Kontrollü karşılaştırma aynı 330 kullanıcıyı, 362.255 `target_ok` girdi satırını, kayıtlı üç dış katı ve her katın 176 eğitim / 44 doğrulama / 110 test kullanıcısını kullanır. Alternatif etiket, özgün tam ızgarada sonraki pencereye kaydırıldı ve ayrı bir tablodan `(uuid, w_start_s)` anahtarıyla V1 kohortuna bağlandı. Uygulama adı veya kategori model girdisine girmez. Kaynak V1 özellik tablosu, bölmeler, model artefaktları ve mobil paket denetim girdileridir.

| Alan | Makale konumu |
| --- | --- |
| Yerel paket envanteri, kategori kapsamı, alternatif etiketler ve deney tahminleri | `data/processed/paper_experiments/target_definition/` |
| Yerel model artefaktları | `models/paper_experiments/target_definition/` |
| Eşleme sözlükleri ve toplu karşılaştırma | `reports/paper_experiments/target_definition/` |

### Paket eşlemesi ve ölçüm yöntemi

Ham veri `App` olayını ön plan değişimi olarak, `Screen` olayını `On`, `Off` veya `Unlocked` olarak kaydediyor. `App_Value` paket değeri. `+`, `=` ve `-` önekleri sırasıyla başlatıcı, klavye ve sistem. Kaynakta uygulama kategorisi yok. `Notif_App` bildirim sahibini, `Audio_Music` ses durumunu gösteriyor. Uygulama içi içerik veya arka plan oynatıcısı bu bilgilerden saptanamaz. Kaynaklar yerel `Sensors.xlsx` ve `Mobile Phone Use Log Data Set.pdf`.

[Eşleme v1](../reports/paper_experiments/target_definition/app_categories_v1.csv) tam paket kimliği, uygulama adı, kategori, URL, doğrulama durumu, önerilen kapsam ve gerekçe içeriyor. Kaynaklar 5 Aralık 2026'da incelendi. Öncelik ham olay sıklığına, ekran süresi kapsamına ve üç kategoriyle ilişkili olası paketlere verildi. Geliştiricinin mağaza kaydı veya tarihsel üretici listesi/AOSP manifesti kullanıldı. Tarihsel kaynaklarla doğrulanabilen paketler `verified_historical`, güncel resmî paket kaydıyla doğrulananlar `verified_official`. Bunlar paket ve ürünün ana işlevine dair kanıt sağlar. Özellikle zamanla değişen ürünlerde kayıt günündeki tekil kullanım amacı belirsizdir. `unverified` kayıtlarında uygulama adı ve doğrulama URL'si boştur. Genişletmeler olay ve süre sırasına göre, açık karar gerekçesiyle ve yeni sözlük sürümüyle yapılmalı. `candidate` önerilen çekirdek kapsamı, `review` açık kapsam veya kaynak sorununu, `keep` çekirdek kapsam dışında tutulması önerilen eşlemeyi gösterir.

Denetim, V1'in kapanmış ve geçerli `Unlocked → Off` oturumlarıyla sınırlı. Süre paydası, 362.255 girdi satırının **sonraki** hedef pencerelerinde bulunan V1 `clean_screen_s` toplamı. Ön plan aralığı oturum içindeki ilk güvenilir paket zamanından bir sonraki App işaretine, ek ekran geçişine veya `Off` sınırına kadar taşınıyor. Oturumun başına geriye doldurma ve oturumlar arası paket taşıma yok. Boş değerler, önekli olaylar, çelişen eşzamanlı olaylar ve oturum içi yeni ekran işaretleri pakete atfı kesiyor. Önceki kapsam denetiminde olaydan olaya taşıma, araştırma amaçlı seçilen 300 saniyelik atıf sınırıyla karşılaştırıldı. Kaynak dokümantasyonunda beş dakikalık App kayıt periyodu veya geçerlilik süresi bulunmuyor. Bu sınır daha önceki duyarlılık ölçümünü tanımlar ve asıl hedef için önerilmez.

```bash
.venv/bin/python -B -m src.models.audit_app_categories \
  --output data/processed/paper_experiments/target_definition/audit_v1
```

Komut yeni bir yerel çıktı dizini ister. `coverage.json` denetim ayarlarına karşılık gelen toplu kapsamı ve kaynak, kat, sözlük, betik SHA-256 değerlerini kaydeder. `package_inventory.csv` paket başına olay, katılımcı ve atfedilen süre toplamlarına göre sonraki incelemeyi destekler. Satır düzeyi katılımcı kimliği veya zaman damgası bu iki çıktıya yazılmaz. [Denetim kodu](../src/models/audit_app_categories.py) · [Sınır testleri](../tests/test_audit_app_categories.py)

**Ölçülen kapsam.** 342 ham dosyada ortak 80 sütun ve 1.945.785 App olayı var. 1.033.116 olay 3.114 farklı paket biçimli değer taşıyor. 4.670 App değeri boş. Eşleme v1'de 70 kayıt, 61 kaynakla doğrulanan eşleme ve 34 çekirdek dışlama adayı var. Doğrulanmış paketler, paket biçimli olayların %66,01'ini kapsıyor. Üç aday kategori 318.914 ham App olayı (%16,39) ve 341 ham katılımcıyı kapsıyor.

| Çekirdek kategori | Paket | Ham App olayı | Ham katılımcı | 300 sn atıf saati | 300 sn payı | V1 hedef penceresinde süre atfedilen kişi |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mesajlaşma | 11 | 309.897 | 340 | 3.003,35 | %13,47 | 328 |
| Harita, navigasyon ve toplu taşıma | 13 | 4.619 | 253 | 78,83 | %0,35 | 236 |
| Müzik ve podcast | 10 | 4.398 | 146 | 39,75 | %0,18 | 137 |
| Üç kategorinin birleşimi | 34 | 318.914 | 341 | 3.121,93 | %14,00 | 329 |

Yüzdelerin süre paydası 22.291,84 saat. Yeniden kurulan temiz ekran süresinin V1'den azami pencere farkı 0 saniye. Olaydan olaya taşıma ile herhangi bir pakete %69,60, adaylara %15,93 atfedildi. 300 saniye sınırıyla bu oranlar %49,95 ve %14,00. Beş dakikalık ölçümde toplam sürenin %15,59'u paket biçimli fakat doğrulanmamış bir değere düştü. İlk güvenilir kayıt öncesinde %7,44, taşıma süresi dolduğu için %19,66 atıfsız kaldı. 22 ilgili sentetik ve veri sözleşmesi kontrolü geçti. Bu ölçümler sözlük v1 ile yapılan süre atfı denetimine aittir.

**App kayıt ritmi ve atıf önerisi.** Kaynak App sensörünü değişimde tetiklenen sensör olarak tarif eder. V1 zaman temizliği sonrası 330 katılımcının geçerli ve kapanmış oturumlarında, araya başka App veya ekran işareti girmeyen 214.119 ardışık paket kaydı çiftinden 1.690'ında paket aynıydı. Tekrarların 1.339'u bir saniyeden kısa aralıklıydı. 299–301 saniye aralığında bir tekrar vardı. Bu örüntü genel bir beş dakikalık yeniden kayıt kuralını desteklemiyor. Google Maps için V1 hedef pencerelerine temas eden 40 dakika veya daha uzun 16 aralık bulundu. Bunlardan 46 dakika 26 saniyelik bir aralıkta 48 düzenli sensör olayı vardı. Başka bir uzun aralıkta bu sensörlerin en büyük kayıt boşluğu 114 dakikayı aştı. Süre için öneri son güvenilir paketi sonraki geçerli sınıra kadar taşımak, aynı paketin tekrarını kesinti saymamak ve bağımsız gözlem boşluğu veya belirsiz ekran geçişinde paketi bilinmiyor bırakmak. Diğer sensörler kayıt devamlılığını destekleyebilir. Ön plan değişimlerinin eksiksiz yakalandığını doğrulayamaz.

**Sözlük açıkları.** Olaydan olaya atıfta temiz ekran süresinin %24,64'ü doğrulanmamış paket biçimli değerlere düştü. Sonraki kaynak kontrolünde eşleme v1 dışında kalan [Music Player – Audio Player](https://play.google.com/store/apps/details?id=media.music.musicplayer) ve [TomTom – Maps & Traffic](https://play.google.com/store/apps/details?id=com.tomtom.speedcams.android.map) tam paket kimlikleriyle bulundu. Eşleme ve ölçülen kapsam v1 kaydı olarak duruyor. Sözlük v2 için olası kapsam açıkları olay sıklığı, atfedilen süre ve paket kaynakları üzerinden yeniden incelendi.

### Uygulanan alternatif proxy

| Bileşen | Uygulanan kural | Yorum sınırı |
| --- | --- | --- |
| Uzun oturum ≥20 dk | V1'in geçerli ekran oturumundan doğrulanmış dışlama aralıkları çıkarıldı. Hedefe temas eden kalan kesintisiz parça ≥20 dakika ise pozitif. | Bilinmeyen süre V1 katkısı olarak kalır. İki kısa parça dışlanan aralığın üzerinden birleştirilmez. |
| Gece 00.00–05.00, ≥300 sn | Geçerli oturumun pencereye düşen ekran süresinden doğrulanmış dışlama saniyeleri çıkarıldı. | Yerel saat, eşik ve belirsiz sürelerin katkısı V1 ile aynı. |
| ≥6 oturum başlangıcı | V1'in saydığı bütün kapanmış oturumlarda, açılıştan itibaren ilk 10 saniyede aynı oturum içindeki ilk güvenilir pakete bakıldı. İlk paket dışlama kapsamındaysa başlangıç çıkarıldı. | İlk paket niyetin ölçümü değildir. Geç, bilinmeyen veya çelişkili ilk paket katkıyı korur. Süresi 3 saati aşan kapanmış oturumların başlangıçları da V1'e uygun biçimde değerlendirilir. |

Ön plan durumu bir sonraki App veya ekran sınırına kadar taşındı. Aynı paket tekrarı süreyi bölmez. İlk olay öncesine atıf yapılmadı. Başlatıcı, klavye, sistem/Keyguard, çelişkili eşzamanlı olay ve oturum içindeki ekran işareti paket durumunu keser. V1'in düzenli sensör olayı bulunmayan geçersiz yarım saatine girildiğinde durum unutulur ve geçerli bir penceredeki yeni App kaydıyla yeniden kurulur. Geçerli pencerede bir düzenli olayın varlığı kesintisiz gözlem garantisi vermez. Özgün satır uygunluğu ve yedi özellik bu işlemin dışında.

10 saniye kaynak kuralı değildir. Eşik, yeni etiketler hesaplanmadan önce App ve Screen zamanlarından seçildi. 365.262 kapanmış başlangıcın 309.366'sında kapanıştan önce paket biçimli bir App kaydı bulundu. Bunların 279.138'i (%90,2) 10 saniye içindeydi ve gecikmenin 90. yüzdelik değeri 9,806 saniyeydi. Bu ön sayım güvenilirlik veto kurallarından önce yapıldı. Başlangıçta tekrar kilit açma yeni oturum sayılmaz. Özgün kapsamda bulunmayan açık son oturuma yeni etiket katkısı verilmez.

### Sözlük v2 ve doğrulanan sonuç

[Sözlük v2](../reports/paper_experiments/target_definition/app_categories_v2.csv) nihai kayıt sayımında 103 veri satırı içeriyor. 88 paket kaynakla doğrulanmış olarak işaretli, 44'ü dışlama kapsamında. Doğrulanmamış paketler olay ve atfedilen süre sıralamasındaki ilk 25'er kayıt ve hedef kategoriyle ilişkili olabilecek süre sırasındaki 45 aday üzerinden incelendi. Resmî mağaza, üretici veya tarihsel AOSP kanıtı kullanıldı. Uber, Cabify ve Freenow/mytaxi ulaşım kapsamında. Genel radyo, Skype, Snapchat, müzik tanıma ve çok amaçlı sosyal/video paketleri korundu. Podcast ağırlıklı iVoox kapsamda kaldı. [Skype'ın ürün açıklaması](https://ukstories.microsoft.com/features/the-next-generation-of-skype-is-here-to-help-you-chat-call-and-share/) · [Snapchat Chat 2.0](https://newsroom.snap.com/chat-2.0?lang=en-GB) · [Freenow ve mytaxi](https://www.free-now.com/es/declaracion-de-accesibilidad-del-sitio-web/)

```bash
.venv/bin/python -B -m src.models.category_targets \
  --output data/processed/paper_experiments/target_definition/labels_category_v2
```

[Üretici](../src/models/category_targets.py) yeni bir yerel dizinde yalnızca alternatif hedef anahtar ve sütunlarını içeren `targets.csv.gz`, yerel `participant_summary.csv` ve kimlik içermeyen `summary.json` yazar. Yeniden çalıştırmada boş bir dizin kullanılır. Önce 429.613 özgün pencere ve 362.255 kaydırılmış model satırı boş sözlükle birebir doğrulandı. Kaynak V1 üreticisi, sabit tohum 42 ile seçilen beş katılımcının 5.394 penceresinde ayrıca çalıştırıldı. Kaydedilen hedef dosyası yeniden okunarak V1 anahtarlarıyla birebir birleştirildi. Yedi özellik ve kayıtlı eğitim/doğrulama/test üyelikleri eşleşti.

Alternatif hedef için de katılımcı ve pencere anahtarına göre sıralı tablodan, tohum 42 ile her bileşende üç `1→0` ve üç `1→1` örneği seçildi. Bu 18 pencerede ham olaylardan pencere bazında doğrudan hesaplanan üç bileşen kaydedilen hedefle eşleşti. [Etiket testleri](../tests/test_category_targets.py)

| Bileşen | V1 pozitif | Alternatif pozitif | 1→0 | 0→1 |
| --- | ---: | ---: | ---: | ---: |
| Uzun | 29.783 | 23.101 | 6.682 | 0 |
| Gece | 8.308 | 7.464 | 844 | 0 |
| Sık başlangıç | 9.271 | 3.366 | 5.905 | 0 |
| Birleşik | 41.968 | 29.894 | 12.074 | 0 |

Birleşik pozitif oran %11,59'dan %8,25'e indi. Tüm satırların %3,33'ü değişti. 948 satırda en az bir bileşen değişirken birleşik pozitif etiket kaldı. 313 katılımcıda birleşik hedefte en az bir değişim var. Hedef pencerelerindeki temiz ekran süresinin %15,99'u (3.564,12 saat) çıkarıldı, %51,26'sı güvenilir kategori atfı olmadan korundu. Aynı pencerelerde 359.058 başlangıcın 123.857'si (%34,49) çıkarıldı, 165.333'ü (%46,05) kategorisi güvenilir biçimde belirlenmeden korundu. Kat, katılımcı ve bileşen kesişimleri yerel çıktılarda.

Bilgi ufku bir özellik değildir. Kaydedilmiş olayların muhafazakâr sınırı, 48.532 hedef penceresinde süre bileşenleri, 39.117 pencerede başlangıç bileşeni için hedef bitimini aştı. V1'in çok geç kapanan oturumları sayması nedeniyle gözlenen en büyük başlangıç gecikmesi 27,38 gün. Bu süre yoğun kullanım süresi olarak yorumlanmaz. Kapanmamış son oturumla olası kesişim 95 hedef penceresinde kaydedildi. Bu bilgi ve uygulama kategorileri yedi model girdisine dahil edilmedi.

### Sabit hiperparametrelerle XGBoost karşılaştırması

V1'de seçilen derinlik/ağaç sayısı, kat sırasıyla **5/150**, **3/300** ve **5/150** olarak korundu. Her model kendi katının V1 ile eşleşen 176 eğitim kullanıcısını ve yedi V1 özelliğini kullandı. Ön işleme eğitim medyanı ve eksiklik göstergeleriyle, sınıflandırıcı V1 ayarları ve tohum 42 ile çalıştı. Aday araması, early stopping ve doğrulama verisiyle refit uygulanmadı. Her katın 44 doğrulama kullanıcısında 0,05–0,95 ızgarasında F1 eniyilendi ve eşitlikte yüksek eşik seçildi. **0,30 / 0,30 / 0,25** eşikleri dış test skoru üretilmeden kaydedildi. Toplam üç araştırma eğitiminin fit süresi **5,234 saniye**. [Deney üreticisi](../src/models/category_target_experiment.py)

| Kat | F1, V1 → v2 | AP, V1 → v2 | Yanlış alarm/katılımcı-gün, V1 → v2 |
| --- | ---: | ---: | ---: |
| 1 | 0,5379 → 0,5289 | 0,5610 → 0,5079 | 2,3255 → 1,4753 |
| 2 | 0,5071 → 0,4952 | 0,5049 → 0,4500 | 2,6214 → 1,3861 |
| 3 | 0,5356 → 0,5052 | 0,5600 → 0,4897 | 2,1034 → 1,8259 |
| Ağırlıksız ortalama | 0,5269 → 0,5098 | 0,5420 → 0,4825 | 2,3501 → 1,5624 |

Ortalama precision 0,5204'ten 0,5206'ya, recall 0,5355'ten 0,5002'ye değişti. Pozitif oranı %11,59'dan %8,25'e düştü. AP'nin referans düzeyi pozitif oranıyla, F1 ve yanlış alarm hesabı ise hem hedef tanımı hem seçilen karar eşiğiyle değişir. Yanlış alarm, kendi hedefinde negatif olan bir pencereye pozitif karar verilmesidir. Kat başına payda V1 ile eşleşti. Üç dış katta toplam 8.812 katılımcı-gün ve 20.709 → 13.769 yanlış pozitif kaydedildi. Düşüş gerçek bildirim etkisi, kullanıcı tercihiyle uyum veya klinik geçerlilik kanıtı sağlamaz. [Tam sonuç ve farklar](../reports/paper_experiments/target_definition/category_v2_xgboost/results.json) · [Karşılaştırma tablosu](../reports/paper_experiments/target_definition/category_v2_xgboost/comparison.csv) · [Ölçüt grafikleri](../reports/paper_experiments/target_definition/category_v2_xgboost/metrics.png) · [Karıştırma matrisleri](../reports/paper_experiments/target_definition/category_v2_xgboost/confusion_matrices.png)

362.255 dış test satırı ve 29.894 alternatif pozitif, kaydedilmiş olasılık ve etiketlerden doğrulandı. AP, eşit skorlar tek grup kabul edilerek bağımsız tekrar hesaplandı. Karıştırma matrisi, F1, precision, recall ve yanlış alarm/gün eşleşti. Üç kaydedilmiş model tüm dış test skor ve kararlarını birebir üretti. Alternatif hedefte pozitif örneği olmayan dört katılımcı testte kaldı. Katılımcı düzeyinde AP ve recall 4, precision 6, F1 3 kişide tanımsız olarak tutuldu. V1'in 48 korunan dosyasının karması eşleşti. **107 otomatik test geçti**, içerdikleri 8 sentetik XGBoost eğitimi araştırma eğitimlerinden ayrı.

`python -m src.models.category_target_experiment` komutunun `preflight`, `train`, `evaluate` ve `verify` aşamaları sırasıyla çalıştırılır. Tekrar için kullanılmamış bir `--run-name` verilir. Yerel `data/processed/paper_experiments/target_definition/category_v2_xgboost/` dizininde bölmeler, tahminler ve katılımcı metrikleri bulunur. `models/paper_experiments/target_definition/category_v2_xgboost/` dizininde üç model ve dondurulan seçim kaydı bulunur. Veri, sözlük, üretici ve bölme karmaları, ortam, süreler ve ayarlar deney kayıtlarındadır.

## Başlangıç geliştirme aşamaları

Aşağıdaki maddeler başlangıç planını, o tarihteki doğrulama ölçütlerini ve ilerleme işaretlerini korur. İşaretler tarihsel durumu gösterir. Tamamlanan çevrimdışı deneylerin kanıtı [nihai sonuçlarda](mpu_final_results.md), prototipin kanıtı [Android doğrulama kaydında](../android/ROADMAP.md) yer alır. SHAP, yaş grubu analizi ve kapsamlı gerçek cihaz/pilot doğrulaması tamamlanmış çıktı olarak kaydedilmedi.

## Aşama 1 — Problem ve veri sözleşmesi

**Plan kaydı:** Aşama içi kontrol listesi.

**Amaç:** Tahmin problemini, modelin tükettiği tabloyu ve ürettiği çıktıyı ortak ve sınanabilir biçimde tanımlamak.

**Özgün kontrol listesi**

- [x] Tamamlanan pencere → sonraki pencere hedefini; özellik, tahmin ve sonuç zamanlarını örnek zaman çizelgesiyle doğrula. Pencere sınırı, saat dilimi ve kayıt günü tanımındaki açık kararları ayır. Kanıt: [zaman sözleşmesi taslağı](model_data_contract.md); sentetik doğrulama kaydı aşağıdaki günlükte.
- [x] Aday özelliklerin ad, sıra, veri tipi, birim, eksiklik ve geçersiz pencere kurallarını taslaklaştır; sadece Python/Android'de ortak hesaplanabilir özellikleri esas al. Kanıt: [aday özellik şeması](model_data_contract.md#7-aday-özellik-şeması). Taslak tamamlandı; gerçek veri ve Android eşliği henüz doğrulanmadı.
- [ ] Proxy göstergelerini, eğitimde seçilecek eşikleri, gece aralığını ve etiket sürümünü netleştir; proxy ile gerçek istenmeyen kullanım arasındaki sınırlılığı kaydet.
- [ ] Tahmin olasılığı/skoru, karar etiketi, karar eşiği ve model sürümü için girdi/çıktı sözleşmesini netleştir; sabit kuralın çıktı anlamını ayrıca belirt.
- [ ] Katılımcı ve zaman ayrımları için kullanıcı kimliği, özellik/sonuç aralıkları ve geçmiş uygunluğu metaverisini tanımla; kimlik ve hedef sütunlarının yanlışlıkla özellik yapılmasını önle.
- [ ] Aynı pencere etiketi, gelecekten kişisel ortalama/geri bildirim, ön işlemenin tüm veriye uygulanması ve sınırdaki örtüşmeler gibi sızıntı risklerini kaydet.
- [ ] Veri, değerlendirme ve entegrasyona bağlı çıktıları ve kesinleşmemiş kararları kaydet; sentetik sözleşme örnekleriyle bağımsız ilerlenebilecek kısmı belirle.

**Bağımlılıklar:** Örnek veri tablosu, kalite bilgisi, bölme gereksinimleri, ortak format ve özelliklerin cihazda üretilebilirliği. Nihai şema bu bileşenlerin doğrulanmasına bağlıydı.

**İlgili dosyalar:** [Geliştirme notları](development_notes.md), [veri notu](../data/README.md), [model veri sözleşmesi taslağı](model_data_contract.md), bu plan; ileride gerekirse `tests/fixtures/` altında sentetik örnekler. Veri hazırlama, değerlendirme ve entegrasyon bağımlılıkları ayrıca kapsamlandırıldı.

**Tamamlanma kriterleri:** Zaman ilişkisi, özellik/çıktı şeması, proxy tanımı ve sürümü, eksik/geçersiz kayıt kuralları ve bölme metaverisi belgelenmiş; ilgili ekip girdileriyle doğrulanmış; uygulamayı etkileyen açık kararlar çözümlenmiş olmalı. Yalnızca taslak üretmek aşamayı tamamlamaz.

**Doğrulama/test yöntemi:** Küçük sentetik pencere örnekleriyle özellik/sonuç ayrımı, sınır ve eksiklik senaryolarını kontrol et; örnek tablo varsa şemaya karşı incele. Her kararı kaynak belgeye veya kaydedilmiş ekip/kullanıcı kararına dayandır. Bu aşama eğitim veya performans deneyi gerektirmez.

## Aşama 2 — Baseline modeller

**Durum:** `Completed`

Kullanıcı önceliğiyle, Aşama 1'in nihai ekip doğrulaması beklenmeden yapılandırılabilir model prototipleri geliştirildi. Tamamlanma kapsamı sentetik kod/arayüz doğrulamasıdır; gerçek veri başarısı veya kesinleşmiş etiket/entegrasyon sözleşmesi değildir. Diğer ekiplerin veri işleme, değerlendirme ve entegrasyon kodu değiştirilmedi.

**Amaç:** Ana modellerin karşılaştırılacağı sabit kural ve Logistic Regression yöntemlerini çalıştırılabilir, ortak arayüzlü bir başlangıca dönüştürmek.

**Özgün kontrol listesi**

- [x] İlk çalışan Python ortamını ve kullanılan bağımlılık sürümlerini doğrula; ortamla ilgili gereken değişikliği ayrıca kapsamlandır. Baseline için yerel `.venv`, Python 3.11.15; sürümler günlükte kayıtlı, `pip check` başarılı.
- [x] Aşama 1 sözleşmesine göre eğitim ve tahmin arayüzlerini kur; hedef/kimlik sütunları, özellik sırası ve uyumsuz girdiler için açık kontroller ekle. `fit`, `predict_scores`, `predict`; adla seçim ve kontrollü sıralama, açık girdi/etiket hataları.
- [x] Geçmiş/girdi bilgisinden gelecek pencere kararı veren sabit kuralı tanımla; gelecekteki gerçek hedefi kullanan bir “baseline” kurma. Kural ile proxy hedefinin farkını açıkla. Kural eşiği kullanıcı parametresi; model sonraki pencere etiketini üretmez/girdi yapmaz, kural skoru olasılık değildir.
- [x] Logistic Regression için gereken eksik değer işleme ve ölçeklemeyi eğitimde öğrenen pipeline'ı kur; dönüşümleri doğrulama/test verisinde yeniden öğrenme. Eğitim medyanı, eksiklik göstergeleri, ölçekleyici ve sınıflandırıcı aynı pipeline'da.
- [x] Eğitim ve tahmini küçük sentetik tabloyla çalıştır; model bazında olasılık/skor ve karar çıktısını doğrula. Demo: 48 eğitim satırı, 8 yeni sentetik tahmin; sonraki pencere oyuncak etiketi ayrı üretiliyor.
- [x] Özellik sırası, eksik/yanlış tip, sınır değerleri ve tek sınıflı eğitim durumu için anlamlı testler ekle; elde edilen sonucu bu plana kaydet. `37 passed`; yalnızca model testleri, katılımcı/zaman değerlendirmesi değil.

**Bağımlılıklar:** Kullanılabilir sözleşme taslağı; gerçek veri deneyi için uygun özellik ve hedef tablosu ile doğrulanmış bölmeler. Kesinleşmeyen sözleşmeyle sentetik çalışma yapılırsa geçici kararlar işaretlenir; nihai entegrasyon gibi sunulmaz.

**İlgili dosyalar:** `src/models/`, model testleri için `tests/`, sentetik girdiler için `tests/fixtures/`, keşif gerekiyorsa `notebooks/`; [requirements.txt](../requirements.txt) ortam doğrulamasının kaynağıdır.

**Tamamlanma kriterleri:** İki baseline ortak arayüzden eğitilip tahmin üretebilmeli; ön işleme yalnızca eğitimde öğrenilmeli; uygun sentetik testler geçmeli; çalıştırma komutları ve sonuçları kaydedilmiş olmalı. Gerçek veri başarısı bu aşamayı tamamlamak için uydurulmaz.

**Doğrulama/test yöntemi:** Deterministik küçük sentetik örnekler, ön işlemenin eğitim verisine bağlılığı, tahmin boyutu/değer aralığı, karar eşiği ve beklenen hata durumları. Gerçek veriyle çalıştırma varsa ayrı deney kaydı tutulur.

## Aşama 3 — Ana makine öğrenmesi modelleri

**Durum:** `Completed`

Tamamlanma model tarafındaki ortak API, örnek ağırlığı, test ve gerçek genel-model deneyi kapsamındadır; nihai ekip veri sözleşmesi, kişiselleştirme veya mobil uygunluk tamamlanmış sayılmaz.

**Amaç:** Random Forest ve XGBoost'u baseline'larla aynı veri ve arayüz düzeninde tekrar üretilebilir biçimde eğitmek.

**Özgün kontrol listesi**

- [x] Model Exploration için Random Forest'ı mevcut iki baseline ile aynı gerçek veri araştırmasında çalıştır; ayarları ve kanıtları kaydet. Kanıt: [deney kodu](../src/models/real_data_exploration.py) ve [sonuçlar](../reports/model_exploration/results.json). XGBoost ve ana modellerin nihai ortak API'si bu işlemde tamamlanmadı.
- [x] Random Forest ve XGBoost'u ortak `fit`, `predict_proba`, `predict_scores`, `predict` arayüzüne bağla. Kanıt: `src/models/tree_models.py`; yapılandırılabilir özellikler, eğitim medyanı/eksiklik göstergeleri ve ayrı karar eşiği.
- [x] Başlangıç ayarlarını ve tohumunu kaydet. RF: 100 ağaç, derinlik 8, minimum yaprak 5, balanced; XGBoost: 150 ağaç, derinlik 3, learning_rate=0.05, min_child_weight=5, subsample=0.8, reg_lambda=1, hist, seed=42. Sınırlı arama ve seçim gerekçeleri aşağıdaki günlükte/deney JSON'unda.
- [x] Aynı veri/bölme/etiket sürümünü ve sıralı yedi özelliği yeni deney JSON'unda kaydet; kaynak SHA256'larını koru. V1 sütun anlamları eski taslakla birebir aynı varsayılmadı.
- [x] Örnek ağırlığının iki modelin öğrenmesini değiştirdiğini, sıra/boyut/geçerlilik kontrollerini sentetik testlerle doğrula. Gerçek kişiselleştirme ağırlığı seçilmedi.
- [x] RF sınıf ağırlığı yalnızca fitting etiketlerinden; XGBoost scale_pos_weight=1. Tuning yalnızca ayrı doğrulama kullanıcılarında; test skorundan ayar seçimi ve seçim sonrası refit yok.
- [x] Çalışan komut, 21 sınırlı model fit'i, 86 test, sürümler, toplu sonuçlar ve yerel model/satır çıktıları kaydedildi. Kanıt: `reports/model_refinement_dataset_v1/` ve aşağıdaki günlük.

**Bağımlılıklar:** Aşama 2 arayüzü ve ortamı; gerçek veri eğitimi için veri ve hedef sürümü ile doğrulanmış bölmeler.

**İlgili dosyalar:** `src/models/`, `tests/`, yerel model çıktıları için `models/`, paylaşılabilir deney kayıtları için `reports/`.

**Tamamlanma kriterleri:** İki model ortak arayüzde eğitim/tahmin ve örnek ağırlığı desteğiyle çalışmalı; ayarlar ve sürümler kayıtlı, uygun testler başarılı olmalı. Gerçek veri eğitiminin yürütülüp yürütülmediği açıkça belirtilmeli; henüz yürütülmediyse performans iddiası olmamalı.

**Doğrulama/test yöntemi:** Sabit tohumla sentetik çalışma, çıktı biçimi ve olasılık aralığı kontrolleri, örnek ağırlığının eğitim arayüzüne doğru aktarılması. Gerçek veri çalışmasında veri/bölme/ayar kaydıyla yeniden çalıştırılabilirlik kontrolü.

## Aşama 4 — Model değerlendirme ve karşılaştırma

**Plan kaydı:** Aşama içi kontrol listesi.

**Amaç:** Ortak değerlendirme düzeninde bütün modelleri aynı koşullarla karşılaştırmak; genelleme ve sızıntı risklerini görünür kılmak.

**Özgün kontrol listesi**

- [x] İlk keşif karşılaştırması üretildi: 12 kullanıcı, 3 katlı GroupKFold, eğitim-katı proxy eşikleri, üç model, metrikler ve OOF görselleri. Kanıtlar `reports/model_exploration/` altında; kullanıcı bazlı ve satır düzeyindeki çıktılar yerel `data/processed/model_exploration/` altında.
- [x] Aynı araştırmayı mevcut 342 kullanıcının tamamına genişlet; kapsam/dışlama sayılarını, kullanıcı ayrımını ve model sonuçlarını doğrula. Kanıt: [tam veri raporu](../reports/model_exploration_all_342/results.json), `data/processed/model_exploration_all_342/` yerel çıktıları ve 53 başarılı test. Önceki alt küme raporlarının üzerine yazılmadı.
- [x] LR/RF karar eşiklerini ayrı doğrulama kullanıcılarında seç; aynı eğitilmiş modelin 0,50 kontrolü ile seçilen eşiğini dış test kullanıcılarında karşılaştır. Kanıt: [eşik çalışması](../reports/model_exploration_thresholds/results.json), 63 test, yerel bölme ve doğrulama kayıtları. Proxy/kalite duyarlılığı veya nihai bildirim bütçesi çözülmüş sayılmaz.
- [x] V1 üzerinde dört yöntemi aynı kullanıcı ayrımlarıyla karşılaştır; ilk ayar/0,50 kontrolünü doğrulamada seçilen ayarla aynı deney içinde karşılaştır. Eğitim/doğrulama/test, kullanıcı metrikleri ve toplu görseller mevcut. Yaş kırılımı yapılmadı.
- [ ] Katılımcıya göre gruplanmış ve zaman temelli bölmeleri kullan.
- [ ] Eğitim/doğrulama/test kullanıcılarını ve özellik/sonuç aralıklarını kontrol et; genel modelin test kullanıcısını eğitimde görmediğini doğrula.
- [ ] Precision, recall, F1, PR-AUC ve confusion matrix çıktıları ile gerekli karşılaştırma görsellerini ortak metrik düzeninden elde et.
- [ ] Kullanıcı bazlı sonuçları, ortalamaları, günlük yanlış uyarıları ve geçerli örnek/gün sayılarını raporla; yanlış uyarı tanımını ve gün paydasını netleştir.
- [ ] Baseline, Random Forest ve XGBoost için aynı hedef, veri bölmesi ve eşik seçme politikasını kullan; modelin kendi eşiğini doğrulamada seçebilmesine ilişkin politikayı kaydet.
- [ ] Eğitim/doğrulama farkını, aşırı öğrenmeyi ve sınıf dengesizliğini incele; test verisinden ayar seçilmediğini doğrula.
- [ ] Gerçek veride karşılaştırma tablosunu, başarısız koşulları ve negatif sonuçları kaydet; yaş grubu kırılımlarını veri elverdiği ölçüde raporlamaya dahil et.

**Bağımlılıklar:** Aşama 2–3 modelleri; doğrulanmış gerçek veri tablosu, model girdi/çıktı sözleşmesi, bölmeler, sızıntı kontrolleri ve metrik çıktıları.

**İlgili dosyalar:** `src/models/`, değerlendirme çıktıları, ilgili `tests/`, karşılaştırmalar için `reports/`; yerel bölmeler `data/processed/` altında tutulabilir.

**Tamamlanma kriterleri:** Dört yöntem gerçek veride aynı protokolle karşılaştırılmış; sızıntı kontrolleri geçmiş; kullanıcı bazlı ve toplu metrikler ile karıştırma matrisi kayıtlı olmalı. Hesaplanamayan koşullar gerekçeli olmalı. Yalnızca sentetik metrik hesabı aşamayı tamamlamaz.

**Doğrulama/test yöntemi:** Katılımcı ayrımı ve sızıntı testleri ve elle kontrol edilebilir küçük tahminler üzerindeki metrik kontrolleri; ardından kayıtlı gerçek veri karşılaştırması. PR-AUC hesaplama yöntemi ve tek sınıflı test durumunun nasıl raporlanacağı açıkça belirtilir.

## Aşama 5 — Kişiselleştirme deneyleri

**Durum:** `Completed` · Özgün V1 hedefiyle sabit test haftalı kişiselleştirme deneyi ve sonuç doğrulaması tamamlandı.

**Amaç:** Çok kullanıcılı bilginin cold-start koşullarında kişisel veriye katkısını ölçmek.

**Özgün kontrol listesi**

- [x] Genel modeli her katta ayrılmış 176 genel eğitim katılımcısının uygun kayıtlarıyla eğit.
- [x] Personal-only modeli yalnızca değerlendirme katılımcısının erişilebilir geçmiş kayıtlarıyla eğit.
- [x] Weighted modeli aynı genel havuz ve ilgili kişinin geçmişini ağırlıklandırarak eğit.
- [x] Ağırlığı ve karar eşiklerini yalnızca iç doğrulamada seç. Kişisel geçmiş özelliklerinin ilgili bilgi kesimindeki eşliğini denetle.
- [x] Sabit test haftasından hemen önceki 1, 3, 7 ve 14 günü uygula. Ham olayları izinli zaman aralıklarından yeniden oynatarak girdi, hedef ve kanıt zamanlarını doğrula. İlk N gün ve değişken test haftası ikincil tasarımlardır. [Yöntem ve sayımlar](personalization_protocol.md)
- [x] 21 ardışık gün ve günlük izleme kapsamı kurallarını uygula. Boşluk, sınır, geç etiket ve eksik eğitim nedenlerini kaydet.
- [x] Her üç kolu ortak test pencerelerinde karşılaştır. Ortak A, N'ye göre üçlü B ve daha geniş General–Weighted C kapsamlarını raporla.
- [x] Kişi düzeyi ve toplu farkları, eşlenik güven aralıklarını ve eğitim kapsamını raporla.

Tam koşu 32 dk 49 sn sürdü. 124 kişilik ortak kohortta Weighted'ın 14 günlük AP farkının %95 güven aralığı sıfırı kapsadı ve istatistiksel üstünlük gösterilemedi. Yedi günlük ikincil bulgu keşif niteliğindedir. Personal-only, geçmiş arttıkça iyileşti ve dört sürede de kişi ortalaması AP'de General'in gerisinde kaldı. Kayıtlı tahminlerden metrikler bağımsız hesaplandı, 2.402 modelin kaydetme/yükleme eşliği ve 67 önceki dosyanın bütünlüğü doğrulandı. Python paketinde 123 test geçti. Pilot geri bildirimi ayrı sonuç olarak tutulur. [Tam deney ve doğrulama](personalization_protocol.md#9-tam-v1-deneyinin-doğrulanmış-sonuçları)

**Bağımlılıklar:** Aşama 4 protokolü ve gerçek veri; yeterli kayıt günü olan katılımcılar; kişisel geçmiş ve test ayrımları; Aşama 3 örnek ağırlığı desteği. Geri bildirim doğrulaması, ayrıca yetişkin pilotunun izinli çıktısına bağlıdır.

**İlgili dosyalar:** `src/models/`, model testleri, değerlendirme çıktıları, yerel `data/processed/` ve `models/`, sonuçlar için `reports/`.

**Tamamlanma kriterleri:** 1/3/7/14 gün koşullarında üç yaklaşım gerçek veride değerlendirilmiş; ağırlık seçimi, uygun katılımcı/etiket sayıları ve katkı analizleri kayıtlı olmalı. Veri yetersizliğinin olduğu koşullar açık raporlanmalı; “tamamlandı” başarılı kişiselleştirme anlamına gelmez.

**Doğrulama/test yöntemi:** Gelecek veri erişimini, kullanıcı ayrımını, geçmiş uzunluğunu ve ağırlık atamasını sentetik zaman çizelgesiyle sınama; gerçek veride kaydedilmiş bölmelerle aynı test satırlarında üçlü karşılaştırma. Geri bildirim azsa yalnızca uygulanabilirlik bulgusu sunulur.

## Aşama 6 — Açıklanabilirlik ve model seçimi

**Plan kaydı:** SHAP çalışması başlatılmamıştı.

**Amaç:** Tahminlere katkı veren özellikleri incelemek ve performans, yanlış uyarı yükü ve mobil uygulanabilirlik açısından model seçimini gerekçelendirmek.

**Özgün kontrol listesi**

- [ ] Random Forest/XGBoost için uygun SHAP TreeExplainer analizini kur; kullanılan örneklem ve açıklama ayarlarını kaydet.
- [ ] Özellik katkılarını toplu ve gerekli kullanıcı örnekleri düzeyinde incele; ilişkili özellikler ve kişisel geçmiş yetersizliği gibi yorum sınırlarını belirt.
- [ ] Karar eşiğini doğrulama verisinde değerlendir; precision/recall ve günlük yanlış uyarı dengesini yorumla. Eşik için test verisinde ayar seçme.
- [ ] Tahmin kararı ile uygulamanın hatırlatma sınırı/sessiz saat politikasını ayır; model yanlış uyarıları ve gösterilen bildirimleri birbirine karıştırma.
- [ ] Baseline'ları da içeren sonuçlara göre seçimi veya ML üstünlük sağlamadıysa plandaki alternatif yaklaşımı gerekçelendir; SHAP'ı nedensellik veya zarar kanıtı gibi sunma.
- [ ] Mobil format, boyut ve gecikme bulgularını seçim için mevcutsa değerlendir; yoksa seçimi mobil uygunluk açısından koşullu olarak kaydet.

**Bağımlılıklar:** Aşama 4–5 gerçek veri sonuçları; doğrulama/test ayrımı; SHAP ortam uyumluluğu; mobil uygulanabilirlik için cihazda uyumluluk ve performans ölçümleri.

**İlgili dosyalar:** `src/models/`, ilgili `tests/`, yerel `models/`; açıklamalar, eşik analizi ve seçim gerekçesi için `reports/`, keşif gerekiyorsa `notebooks/`.

**Tamamlanma kriterleri:** Gerçek model ve veri üzerinde açıklamalar, doğrulamada seçilmiş eşik ve test değerlendirmesi, sınırlılıklar ve seçim gerekçesi mevcut olmalı. Mobil uygunluk doğrulanmadıysa teslim için açık koşul olarak kalmalı.

**Doğrulama/test yöntemi:** Açıklanan tahmin, özellik sırası ve seçilen model sürümünü karşılaştır; açıklama/çıktı biçimi için uygun küçük testler uygula. Eşik karşılaştırmasını kayıtlı doğrulama bölmesinde, nihai raporlamayı ayrılmış testte yap.

## Aşama 7 — Model teslimi ve entegrasyon desteği

**Plan kaydı:** Aşama içi kontrol listesi.

Fold_1 XGBoost [teslim paketi](mobile_model_export.md) masaüstünde ve Pixel 8 API 37 ARM64 emülatöründe doğrulandı. Karar eşiği kayıtlı model ve doğrulama artefaktından alındı (`score >= 0.25`). T20 ve Room akışı sentetik girdilerle geçti. Fiziksel cihaz doğrulaması ile kaynak ve Android saat kurallarının olay düzeyindeki farkı açık.

**Amaç:** Seçilen modeli, beklediği girdiler ve çıktı anlamıyla birlikte doğrulanabilir bir mobil paket olarak hazırlamak.

**Özgün kontrol listesi**

- [x] Seçilen modeli ve gerekli ön işlemeyi kaydet; sürüm, eğitim verisi/etiket/bölme bilgilerini ilişkilendir.
- [x] Özellik adları ve sırası, veri tipleri, birimleri ve eksik/geçersiz girdi davranışını belgele.
- [x] Tahmin olasılığı/skoru, karar etiketi, karar eşiği ve model sürümü çıktısını tanımla; tahmin olasılığını doğrulanmış bir klinik risk gibi sunma.
- [x] Kaydedilen model yeniden yüklendiğinde aynı örneklerde tutarlı tahmin ürettiğini doğrula.
- [ ] Entegrasyon formatını ve örnek girdilerin beklenen çıktılarını doğrula; sentetik ortak örnekleri gerçek kullanıcı kayıtlarından ayrı tut.
- [ ] Python–Android özellik eşliğini ve mobil çalıştırma sonuçlarını model sözleşmesine göre kontrol et.
- [x] ONNX Runtime uyumluluğunu ve mobil CPU skor eşliğini doğrula. Pixel 8 API 37 ARM64 üzerinde T20 geçti. Fiziksel cihaz ölçümü açık.

**Bağımlılıklar:** Aşama 6 model seçimi ve gerekiyorsa koşulları; Aşama 1 sözleşmesi; mobil entegrasyon, Android özellik çıkarımı ve test cihazları.

**İlgili dosyalar:** [Dışa aktarım kodu](../src/models/mobile_export.py), [model testi](../tests/test_mobile_export.py), [teslim notu](mobile_model_export.md) ve Git dışında tutulan `models/mobile/dataset_v1-xgboost-fold-1-v1/`. `src/integration/` ve `android/` ekip bağımlılıklarıdır.

**Tamamlanma kriterleri:** Yeniden yüklenebilen model, girdi/çıktı belgesi ve sürüm bilgisi mevcut; entegrasyon formatı doğrulanmış; model teslim ve mobil test sonuçları veya açık sınırlılıkları kaydedilmiş olmalı. Cihazda denenmemiş çıktı mobilde çalışıyor diye sunulmaz.

**Doğrulama/test yöntemi:** Kaydetme/yükleme tahmin eşliği, sıra/tip/eksiklik kontrolleri ve ortak örneklerde entegrasyon karşılaştırması. Yapılabildiğinde cihazda uyumluluk, boyut, gecikme ve ekip ölçümleriyle bellek/pil bulguları kaydedilir.

## Aşama 8 — Model dokümantasyonu ve raporlama

**Plan kaydı:** Aşama içi kontrol listesi.

**Amaç:** Model Exploration ve final rapor/sunumunun model bölümünü yeniden izlenebilir deney kanıtlarıyla hazırlamak. Raporlama önceki aşamalarla paralel yürütülür; bütün deneylerin bitmesini beklemez.

**Özgün kontrol listesi**

- [x] Genel modellerin veri hazırlama, eğitim ve değerlendirme sonuçlarını [Model Exploration raporunda](data_preparation_model_exploration.pdf) sun.
- [x] V1 genel model iyileştirmesini, doğrulamada ayar seçimini ve test sonuçlarını [Model Refinement and Test Submission raporunda](model_refinement_test_submission.pdf) sun. Kişiselleştirme ve Android dağıtımı gelecek çalışma olarak ayrıldı.
- [ ] Veri/etiket/bölme sürümleri, bağımlılık sürümleri, tohumlar, eğitim ayarları ve çalıştırma komutlarını raporla ilişkilendir.
- [ ] Aynı koşullu model karşılaştırma tablolarını, PR/confusion matrix gibi gerekli görselleri ve kişiselleştirme eğrilerini gerçek çıktılardan üret.
- [ ] SHAP bulgularını, eşik ve model seçimi gerekçesini, başarısız koşulları ve negatif sonuçları belgeye aktar.
- [ ] Tarihsel veri aktarımı, proxy geçerliliği, seyrek geri bildirim ve kısa pilot sınırlılıklarını; kapsamı büyütmeden sonraki çalışmaları açıkla.
- [ ] Final raporu ve sunumun model geliştirme bölümünü hazırla; değerlendirme ve model teslim sonuçlarıyla tutarlılığı kontrol et.

**Bağımlılıklar:** İlgili önceki aşamaların doğrulanmış çıktıları; Model Exploration'a özgü ek gereksinimler için kullanıcının sağlayacağı yönerge; final belgelerinin birleştirilmesi için ekip koordinasyonu. Yönerge yokluğu deney kayıtlarını tutmaya engel değildir.

**İlgili dosyalar:** `reports/`, gerektiğinde `notebooks/`, bu plan ve ekip final belgeleri. Mevcut raporlar yukarıda bağlantılıdır; final rapor ve sunum ayrıca hazırlanacaktır.

**Tamamlanma kriterleri:** Model Exploration'ın doğrulanabilen gereksinimleri ve final model bölümü hazırlanmış; her performans iddiası gerçek bir deney kaydına bağlı; yöntem, ayar, sonuç ve sınırlılıklar tutarlı olmalı. Gerçek veri karşılaştırması yoksa bu aşamanın sonuç bölümü tamamlandı sayılmaz.

**Doğrulama/test yöntemi:** Tablo ve grafik sayılarını kayıtlı metriklerle karşılaştır; model/veri sürümlerini ve dosya bağlantılarını kontrol et; kullanıcıyla ödev beklentisini, ekiple bölüm tutarlılığını doğrula. Belge işi için gereksiz model kodu veya yeni altyapı ekleme.

## Deney ve karar özeti

| Tarih | Çalışma ve temel karar | Kanıt / sonuç |
| --- | --- | --- |
| 30 Ekim 2026 | Tamamlanan 30 dakikalık pencereyle sonraki pencereyi hedefleme ve aday özellik sözleşmesi hazırlandı. Ortak Android şeması henüz kesinleşmedi. | [Veri sözleşmesi](model_data_contract.md). |
| 30 Ekim 2026 | Yapılandırılabilir kural ve LR baseline'ları geliştirildi. Eğitimde öğrenilen medyan/göstergeler, LR ölçekleme, açık özellik seçimi ve eksik/geçersiz girdi kontrolleri eklendi. | `src/models/baselines.py`, sentetik demo ve 37 baseline testi. Sentetik başarı gerçek kullanım performansı değildir. |
| 30 Ekim 2026 | Ham dataset auditi: 342 dosya, 31.562.291 olay, ortak 80 sütun; modelle ilgili alanlar tarandı. Olay sırası, kayıt boşluğu ve anket eksiklikleri belirlendi. | `src/models/dataset_audit.py`; satır verileri yerel tutulur. |
| 30 Ekim 2026 | İlk araştırma: alfabetik ilk 12 kullanıcı, 4 özellik, UTC pencereleri, 3 katlı GroupKFold. Proxy eşikleri yalnızca eğitim kullanıcılarının 90. yüzdeliklerinden öğrenildi. Kalite varsayımları: >30 dk boşluk, belirsiz/kesik ve >120 dk oturum dışlamaları. | [İlk deney](../reports/model_exploration/results.json): F1 kural 0,488, LR 0,319, RF 0,489. Bu alt kümenin temsil gücü varsayılmadı. |
| 31 Ekim 2026 | Aynı araştırma 342 kullanıcıya genişletildi. 642 yıl-anomalili olay dışlandı; 444.012 aday pencereden 334.165 geçerli pencere ve 319.614 ardışık çift üretildi. Tüm kullanıcılar en az bir çiftle dahil edildi. | [Tam veri deneyi](../reports/model_exploration_all_342/results.json): F1/AP kural 0,525/0,383, LR 0,425/0,529, RF 0,536/0,547. Dört kullanıcıda yalnızca negatif hedef vardı; tanımsız kullanıcı metrikleri null tutuldu. |
| 1 Kasım 2026 | LR/RF karar eşikleri ayrı doğrulama kullanıcılarında 0,05–0,95 gridinden F1 ile seçildi. Üç dış kullanıcı katı ve iç %20 kullanıcı holdout'u; proxy eşikleri iç eğitimden öğrenildi. Seçim sonrası refit yok. | [Eşik deneyi](../reports/model_exploration_thresholds/results.json): LR F1 0,422→0,537 ve FP/gün 1,332→6,193; RF F1 0,532→0,544 ve FP/gün 7,458→5,202. AP/ROC-AUC aynı modelin yalnızca karar eşiğini değiştirmekle değişmedi. |
| 11 Kasım 2026 | Özgün V1 paketi ve üretim betiği doğrulandı. `src/data/mpu_pipeline.py` gönderilen kodla aynı SHA256'ya sahip. Uygunluk: ekran olayları, ≥7 geçerli-pencere eşdeğer günü, ≥7 aktif ekran günü ve günlük ortalama ≥1 oturum başlangıcı. | 342 kullanıcı / 443.781 pencere; 372.349 geçerli, 366.362 hedefli. Uygun 330 kullanıcıda 362.255 çift ve 41.968 pozitif. 12 kullanıcı / 4.107 hedefli satır dışarıda. Tüm hedef kaydırmaları doğrulandı; örnek doğrulamada 5 kullanıcının 6.464 satırı eşleşti, 70 kesme testinde özellik farkı yok. |
| 11 Kasım 2026 | RF/XGBoost ortak model API'si ve örnek ağırlığı desteği geliştirildi. Yedi v1 özelliği tüm modellerde aynı: screen_s, sessions_started, longest_run_s, app_switches, prev_session_s, hour, dow. Bildirim, kimlik, etiket, retrospektif temiz süre ve kişisel geçmiş alanları girdiye alınmadı. | `src/models/tree_models.py`, `dataset_v1.py`, `refinement_exploration.py`. Python 3.11.15 ve XGBoost 3.2.0; tüm ortam/ayarlar deney JSON'unda. Otomatik özellik seçimi veya ablation yapılmadı. |
| 11 Kasım 2026 | V1 deneyi: 3 dış kullanıcı katı; her katta 176 eğitim / 44 doğrulama / 110 test kullanıcısı. LR 2, RF 2, XGBoost 3 aday; toplam 21 fit. Konfigürasyon ve eşik yalnızca doğrulama F1'iyle seçildi; refit/early stopping yok. | [V1 sonuçları](../reports/model_refinement_dataset_v1/results.json): ortalama test F1/AP kural 0,450/0,278, LR 0,504/0,488, RF 0,524/0,541, XGBoost 0,527/0,542. FP/yerel gün sırasıyla 1,740/2,595/2,386/2,350. XGBoost'un küçük avantajı kesin üstünlük sayılmaz. |
| 11 Kasım 2026 | V1 seçimi: LR C=1 ve eşik 0,25; RF depth=12/leaf=10, eşikler 0,70/0,65/0,75; XGBoost depth/tree 5/150, 3/300, 5/150 ve eşikler 0,25/0,25/0,30. RF sınıf ağırlığı yalnızca eğitimde; XGBoost scale_pos_weight=1. | Aynı v1 deneyinde ilk/seçili F1: LR 0,438→0,504, RF 0,456→0,524, XGBoost 0,453→0,527. Ayar ve eşik etkisi birlikte değerlendirilir; eski veri deneyiyle doğrudan iyileşme karşılaştırması yapılmaz. |
| 11 Kasım 2026 | Doğrulama: 86 test; 1.449.020 test tahmininin kapsamı ve confusion/F1/AP/ROC-AUC kontrolü; 9 seçili modelin kaydet/yükle sonrası tüm test skor ve kararları aynı. | Toplu sonuç/görseller `reports/model_refinement_dataset_v1/`; satır çıktıları `data/processed/`, eğitilmiş modeller `models/` altında yerel tutulur. |
| 12 Kasım 2026 | Genel model iyileştirmesinin yöntem, ayar, test sonuçları ve sınırlılıkları raporlandı. | [Model Refinement and Test Submission](model_refinement_test_submission.pdf). Yeni deney veya kişiselleştirme sonucu içermez. |
| 26 Kasım 2026 | Prototip için önceden belirlenen fold_1 XGBoost modeli, eğitim medyanları ve `0.25` eşiğiyle ONNX'e aktarıldı. | [Teslim kaydı](mobile_model_export.md). 362.255 gerçek pencerede maksimum mutlak skor farkı 6,56 × 10⁻⁷ ve sıfır karar farkı. 16 golden örnek, 128 eksiklik maskesi ve 88 test geçti. Android T20 açık. |
| 26 Kasım 2026 | ONNX paketi Kotlin `Predictor` arayüzüne ve ortak Room kayıt yoluna bağlandı. | [Mobil test kaydı](mobile_model_export.md). Pixel 8 API 37 ARM64 üzerinde T20, 16 sentetik girdi, sıfır karar farkı, 4,17 × 10⁻⁷ maksimum skor farkı. 40 birim testi ve 3 emülatör testi geçti. |
| 26 Kasım 2026 | Model tahmininden Android hatırlatma gönderimine bağlantı eklendi. Hatırlatmalar gönüllü ayarla etkinleştirilir. | [Android doğrulaması](../android/README.md#kullanım-hatırlatmaları). Gerçek model, sentetik olay dizisiyle zamanında pozitif tahmin ve tek bildirim üretti. Gecikmiş ve kapalı ayar kontrolleri geçti. Fiziksel pilot açık. |
| 27 Kasım 2026 | İlk telefon dışa aktarımı için şema, gözlem kalitesi, sonraki pencere eşlemesi ve geri bildirimin erişilebilirlik zamanı incelendi. Kayıtlı fold_1 modelinin kararları Python ve ONNX'te eşleşti. | Aynı APK kalite koşulları uygulandığında kişiye özel eşiği seçmek ve sonraki ayrı yanıtlarda değerlendirmek için uygun kronolojik ayrım bulunmadı. Katılımcı dosyaları ve satır düzeyi skorlar yerel. |
| 27 Kasım 2026 | İlk dışa aktarım geçmiş veri kabul edilerek geri bildirime göre aday eşik seçildi. Mevcut eşik listesinde Evet sınıfı için F1 eniyilendi ve eşitlikte yüksek eşik seçildi. | Aday, model kimliği ve yeni veri değerlendirme kuralı yerel kayıtta sabitlendi. Seçim verisindeki sonuçlar betimleyici. Yeni veriyle doğrulama açık. |
| 27 Kasım 2026 | Ayrı pilot dışa aktarımında sabit eşikleri karşılaştıran [değerlendirme kodu](../src/models/pilot_holdout.py) hazırlandı. | İlk ZIP'in test verisi olarak yeniden kullanımı reddedildi. Sentetik testler önceki ve belirsiz pencere dışlaması, sonraki pencere eşlemesi ve sınıf sayımlarını kapsıyor. Yeni ZIP değerlendirmesi açık. |
| 29 Kasım 2026 | İlk dışa aktarımda seçilen `0.85` aday eşiği ikinci telefon dışa aktarımında `0.25` genel eşikle karşılaştırıldı. Dışa aktarım kimlikleri farklı olduğundan katılımcı devamlılığı ayrıca doğrulandı. | Eşik seçimi sonrasındaki 12 uygun eşleşmenin tamamı Hayır yanıtıydı. İki eşik de 12 pencere için düşük kullanım sinyali üretti. Evet sınıfı F1 tanımsız. APK'daki genel eşik `0.25`. Dışa aktarımlar ve satır düzeyi kayıtlar yerel. |
| 29 Kasım 2026 | [Cihazda günlük kişisel eşik](../android/README.md#günlük-kişisel-eşik) isteğe bağlı olarak eklendi. Yeterli geçmiş yanıt bulununca sınıf dengesiyle sınırlandırılan kişisel pay uygulanır. | Android testi, sentetik örneklerle günlük artışı, aynı günde değişmezliği, veri eklenmeyen günde kararlılığı ve yeni tahminde kişisel eşik kullanımını doğruladı. Gerçek kullanıcıda kişiselleştirme avantajı açık. |
| 29 Kasım 2026 | Günlük kişiselleştirme sürümünün yerinde güncellemesi ve Durum ekranındaki ayarı sınandı. | Pixel 8 emülatöründe geçmiş kayıtlar ve onam korundu. Kişiselleştirme ayarı yeniden başlatmada korundu, kapatılınca günlük eşik kaydı temizlendi. |
| 29 Kasım 2026 | `0.8.2` APK'sındaki günlük eşik hesabı Durum ekranı kapalıyken [arka plan işiyle](../android/README.md#günlük-kişisel-eşik) sınandı. | Emülatörde Android JobScheduler üzerinden tetiklenen WorkManager işi 3 Evet ve 9 Hayır içeren sentetik geçmişle eşiği `0.25`'ten `0.30`'a çıkardı ve gece yarısından sonraki yanıtı dışarıda bıraktı. Fiziksel cihaz zamanlaması açık. |

### Kişiselleştirme öncesi açık kararlar

- V1 uzun oturum etiketi, sonraki pencereye temas eden oturumun tam süresini ve geçmişe dönük ≤3 saat kabulünü kullanır. Hedef penceresinin dışındaki bilgiye erişebilir; kronolojik ayrımdan önce sınırlı proxy veya etiket erişilebilirlik/sonuç bitiş zamanı belirlenmelidir.
- V1 sabit proxy eşiklerini korur; önceki araştırma eğitim yüzdeliklerini kullanmıştır. V1 saatleri `ts_raw/1000 + (timezone+1)*3600` ile üretilir; gerçek DST geçmişi doğrulanmadı. Yeni FP/gün paydası yerel tarih, eski deneylerde UTC'dir.
- `prev_session_s` pencere başlangıcında bitmiş oturumu kullanır; bilinmeyen geçmiş sıfır olabilir. Heartbeat geçerliliği kesintisiz gözlem garantisi değildir. Uygunluk tam kayıt üzerinden geçmişe dönük seçilir; canlı kapsam doğrulaması sayılmaz.
- `hist_days` ve `valid_days` 48-pencere eşdeğeridir. Kişiselleştirme deneyindeki 1/3/7/14 koşulları ardışık yerel takvim günlerini ve kişi başına aynı test haftasını kullandı.
- Kullanıcı geri bildirimi ayrı etikettir. SHAP, kalibrasyon ve cihaz doğrulamaları kendi aşamalarında izlenir.
