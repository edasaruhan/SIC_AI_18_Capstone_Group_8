# MPU araştırması — bağımsız nihai denetim

## 1. Yönetici özeti ve nihai karar

**Karar: Küçük düzeltmelerle teslime hazır.** Bu karar, araştırmanın çevrimdışı vekil hedef sonuçları ve yerel teknik teslim paketi için geçerlidir. Satır düzeyi dış paylaşım yetkisi mevcut belgelerle doğrulanamadı.

Ham arşivden **443.636 fiziksel pencereyi** ayrı bir hesapla kurdum. Sabit 330 kişideki 429.513 pencere dahil, yedi girdi özelliğinde, heartbeat ve hedef kapsamı seçiminde, iki hedefin operasyonel ve belirsizlik kontrolünden geçmiş etiketlerinde arşivle fark bulmadım. **2.395 araştırma modelini** yeniden yükledim. Kayıtlı doğrulama ve test skorları eşleşti. Genel deneylerin **36 güven aralığını** ve kişiselleştirmenin birincil aralığını bağımsız olarak yeniden hesapladım.

Önceki Astra denetimindeki üç sorun, nihai verinin tanımlı olay-zamanı sözleşmesi altında giderilmiş. Yeni bir sentetik karşı örnek, ekran olayındaki çelişkinin etkisinin sonraki pencereye taşabileceğini gösterdi. Arşivdeki 11 gerçek çelişki grubunun 22 tekil çözümünde ana deneyin birleşik etiketleri değişmedi. Mevcut araştırma sonuçlarını geçersiz kılan kritik bir kusur veya zorunlu bir yeniden eğitim saptamadım.

Denetim `research/paper-experiments` dalında, `89237a27ffba3a432776ea69ccc449d1907d9332` HEAD’i üzerinde yürütüldü. Beş izlenen dosyadaki yerel değişiklikleri, Git’e eklenmemiş nihai kod ve raporları ve Git dışında tutulan veri, model ve tahminleri kapsadı. Çalışma ağacı ve araştırma artefaktları değişmedi. Yeni araştırma modeli eğitilmedi ve veri dışarı gönderilmedi. [Geliştirme planı](../documents/model_development_plan.md) · [Nihai sonuç raporu](../documents/mpu_final_results.md)

## 2. Önceki Astra bulgularının kapanış durumu

| Astra bulgusu | Bağımsız denetim sonucu |
|---|---|
| **A. Eksik App paketlerinin sahte geçiş üretmesi** | Özgün V1’de eksik uçlu **33.437 geçişi**, **9.123 pencereyi** ve **107 kişiyi** yeniden buldum. Nihai sayaç boş, eksik ve literal `null` değerlerini, ayrıca `+`, `=` ve `-` öneklerini atlıyor. Aynı milisaniyede birden çok bilinen paket varsa grubu atlıyor ve son bilinen paketi koruyor. Değişim ikinci kaydın penceresine yazılıyor. Ortak 361.950 çiftte V1 **734.514**, ilk oturum sınırlı sürüm **459.635**, nihai sürüm **708.024** geçiş üretti. Aşırı düşüş giderilmiş. Özellik, ekran ve oturum sınırlarını aşabilen **ardışık bilinen ön plan kayıtları arasındaki değişim** olarak doğru tanımlanmış. |
| **B. `ts` ve `ts_raw` uyuşmazlığı** | Sıra, süre ve fiziksel ızgara `ts_raw` milisaniyelerine bağlı. Eski sabit dönüşümle `ts` arasında en az beş dakika fark bulunan **41.813 Screen/App olayı ve 73 kişi** yeniden bulundu. Baskın fark 326 kişide +2 saatti. 319 kişide Screen/App olaylarının en az %99’u kendi baskın farkıyla uyuştu. Yerel takvim, yalnız o ana dek görülen oylarla ilerliyor. Mutlak yerel saatin bağımsız doğrulaması bulunmuyor. |
| **C. Kapanışı olmayan oturumların geçmiş girdilerden düşmesi** | Özgün kapsamda **12 kişinin 19 girdi penceresini** yeniden buldum. On dokuzunun da nihai fiziksel karşılığında ekran süresi sıfırdan büyük ve bağımsız olay-zamanı hesabıyla eşleşiyor. Bunların **7’si operasyonel değerlendirmede** yer alıyor. Ortak belirsizlik filtresinden geçen ana kapsamda bu 19 satırdan hiçbiri yer almıyor. Açık oturumun girdi katkısı sonradan bir `Off` bulunmasına bağlı olmaktan çıkmış. |

[Astra raporu](../documents/paper_experiments_audit.md:46) · [Özgün V1 yükleyicisi ve oturum kodu](../src/data/mpu_pipeline.py:63) · [Nihai App sayacı](../src/data/mpu_causal_v1.py:64)

## 3. Mentör talepleriyle uyumluluk

İletilen 8 Aralık talepleriyle çelişen bir uygulama saptamadım. Bilinen App paketlerini karşılaştırma, kişi düzeyinde saat farkı incelemesi, tek fiziksel eksen, `Off`/yeni `On`/30 dakikalık boşlukla kapanış, kayıt sonunu aşan hedeflerin çıkarılması ve donmuş katlarla yeniden değerlendirme kod ve artefaktlarda mevcut. Eski `timezone + 1` formülünün artı bir saati, özgün kod ve yöntem raporunda yaz saati düzeltmesi olarak açıklanıyor. Yan yana F1, AP ve kural sonuçları kayıtlı tahminlerden yeniden üretilebiliyor. [Mentör karar kaydı ve kıyaslar](../documents/mpu_final_results.md:134) · [data_preparation_model_exploration.pdf](<../documents/data_preparation_model_exploration.pdf>)

**5.032 ilave dışlama araştırma ekibinin kararı.** Mentörün kayıt sonu talebiyle çıkarılan 305 çift her iki nihai kapsamın dışında. Duyarlılık deneyi, diğer 5.032 çifti operasyonel etiketleriyle geri alıyor, altı ayrı modeli eğitilmiş olarak saklıyor ve sabit ana modelleri de geniş kapsamda değerlendiriyor. Böylece mentörün istediği veri kapsamı ayrıca incelenmiş. Mentör görüşmesinin bağımsız bir kaydı elimde bulunmadığından talep karşılaştırması, ilettiğiniz maddeler ve yerel karar kaydıyla sınırlı. [Ana protokol](../documents/mpu_causal_v1_main_experiment.md) · [Duyarlılık protokolü](../documents/mpu_causal_v1_operational_sensitivity.md)

## 4. Veri hazırlama ve zamansal nedensellik denetimi

Arşiv **342 kişi ve 31.562.291 ham olay** içeriyor. Nihai modelleme kapsamı aynı **330 kişi** ve **31.310.001 ham olay**. Kaynak tarihleri iki günlük toleransla sabit arşiv kabul filtresine dönüştürülüyor. Bu retrospektif filtre, tam kayıt üzerinden hesaplanan kişi uygunluğu ve arşiv sonu, çevrimiçi tahmin koşullarından ayrı varsayımlar. Nihai uygunluk hesabı tarihsel 330 kişilik kümeye kimseyi eklememiş veya kümeden çıkarmamış. İki ardışık yarım saatte uygun heartbeat ve hedef bitişinin son güvenilir kayıt içinde kalması, operasyonel çift koşullarını yeniden üretti. Bir heartbeat, pencerenin kesintisiz izlendiğini göstermez. [Arşiv kabulü](../src/data/mpu_causal_v1.py:96) · [Uygunluk ve paket üretimi](../src/data/build_mpu_causal_v1.py:35)

Özelliklerin eğitim ve çıkarım sırası aynı. `screen_s` toplam varsayılan ekran kullanım örtüşmesi, `sessions_started` gözlenen oturum başlangıcı sayısı, `longest_run_s` girdi penceresindeki en uzun oturum parçası, `app_switches` bilinen paket değişimi sayısı, `prev_session_s` pencere başından önce kapanış kanıtı erişilebilir olan son oturumun süresi. Süre alanları saniye. `hour` 0–23, `dow` Pazartesi 0 olacak şekilde 0–6. Son iki alan pencere başındaki saat durumunu, FP/gün paydası tahmin anındaki yerel tarihi kullanıyor. [Özellik üretimi](../src/data/mpu_causal_v1.py:331)

Saat kalibrasyonunda tekil Screen/App milisaniyeleri, en yakın tam saate **±2 saniye** içinde uyuyorsa oy veriyor. Onay için **20 ardışık oy** ve **en az 60 saniye** yayılım gerekiyor. Çelişki ve geçersiz oy aday dizisini kesiyor. Uzun gözlem boşluğu yeniden doğrulama başlatıyor. Onay ileriye uygulanıyor. Sabit 330 kişide kaynak satır sırasına göre **2.870 güvenilir olay geri sıçraması** 30 dakikayı aştı. `ts` ile **38.779**, `ts_raw` ile **11** çelişkili ekran grubu buldum. Bu sayılar fiziksel eksen tercihini destekliyor ve cihazın kaydetme sırasının doğrulanmasına yetmiyor. Esm için gönderim, tıklama ve yanıt zamanları ayrı anlamlar taşıyor. Photo’da `Photo_TakenAt` alanı var ve toplama periyodik olabiliyor. İki kaynak da saat oyu, heartbeat ve timeout akışına alınmamış. [Saat kalibrasyonu](../src/data/mpu_causal_v1.py:159) · [Mobile Phone Use Log Data Set.pdf](<../src/data/mobile_phone_use/Mobile Phone Use Log Data Set.pdf>)

Durum makinesinde ilk `Unlocked` açıyor, tekrarı yeni başlangıç eklemiyor. `Off` normal kapatıyor. Son `Unlocked` üzerinden bir saniyeden fazla geçmişse tekil `On` çıkarımsal kapanış veriyor. Gözlem boşluğunda tahmini bitiş son güvenilir olay, timeout kanıtı ise **30 dakika sonrası**. Tam son tarihte yeni bir güvenilir olay timeout’u önlüyor. Kayıt sonundaki açık oturuma yapay `Off` yazılmıyor. Sabit kapsamda **364.050 Off, 782 On, 1.475 timeout ve 74 açık son** var. Girdi hesabı timeout öğrenilene dek açık durumu taşıyor. `prev_session_s` kapanışın erişim zamanı pencere başından kesin olarak önceyse güncelleniyor. Arka plan olayları gözlemin sürdüğüne ilişkin kanıt sağlıyor. [Oturum ve zamanlayıcı](../src/data/mpu_causal_v1.py:210)

Depodaki 429.513 pencerelik kontrol, toplu tarama ve artan olay öneki hesabının eşliğini sınar. İkisi `State`, `Clock` ve kaynak kabulünü paylaştığından ortak yöntem hatasını tek başına yakalayamaz. Ayrı olay işleyicimle tüm ham arşivde aynı yedi çıktıyı elde ettim. Ek olarak tahmin sınırındaki ekleme, gelecek kapanışını değiştirme ve gelecek olayını silme deneylerinde geçmiş girdiler sabit kaldı. Bu doğrulama **olay-zamanı nedenselliği** içindir. Arşivde gerçek cihaz varış zamanları yok. [Önek denetimi](../src/data/mpu_causal_v1.py:398) · [Zaman sınırı testleri](../tests/test_mpu_causal_v1.py:23)

## 5. Temel ve Category_v2 hedef denetimi

Temel etiket, sonraki fiziksel yarım saatte şu üç bileşenin **VEYA**’sı olarak yeniden üretildi:

- Pencereyle pozitif süre örtüşmesi olan, **tam süresi en az 20 dakika** olan geçerli oturum. Pencere içindeki örtüşme 20 dakikadan kısa olabilir.
- Pencerenin yerel başlangıç saati 00.00–05.00 aralığındayken en az **300 saniye** temiz kullanım.
- En az **altı** kabul edilmiş oturum başlangıcı.

Girdide üç saat, oluşan süreye uygulanan üst sınır. Hedefte üç saati aşan kapanışın temiz süre katkısı dışlanıyor, gözlenen başlangıcı sayılabiliyor. Operasyonel etiket, çıkarımsal kapanış için belirlenen bitişi kullanıyor. Belirsizlik hesabında güvenilir `Off` alt sınıra katkı yapabiliyor, `On` varsayılan bir üst sınır, timeout ve açık son için olası devam başlangıçtan üç saate kadar uzanabiliyor. Belirsiz yerel saat ve çelişkili ekran işaretleri olasılık aralığını genişletiyor. Kesin pozitif bileşen birleşik hedefi belirleyebiliyor. Çözülemeyen birleşik hedef ana kapsamda boş kalıyor. [Hedef ve kanıt hesabı](../src/data/mpu_causal_v1.py:432)

Category_v2 sözlüğünde **102 paket** var. **87** paket doğrulanmış olarak kayıtlı, 15 paket incelemede. Dışlanan **44** paketin 12’si mesajlaşma, 18’i navigasyon/ulaşım, 14’ü müzik/podcast. Sözlükte adayların doğrulama durumu, kaynak alanları ve kategori kısıtları uygulamayla uyumlu. Paketlerin 2016’daki tüm işlevleri ve oturumdaki gerçek kullanım amacı mevcut kayıtlardan belirlenemiyor. Süre atfı oturum içinde ileriye doğru işliyor. Boş veya çelişkili paketin süresi önceki uygulamaya eklenmiyor. Sistem işaretleri ve gözlem boşlukları atfı kesebiliyor. Sık başlangıç bileşeni ilk güvenilir App gözlemi için **10 saniye** kullanıyor. Dışlanan süre çıkarıldıktan sonra uzunluk kalan kesintisiz parçalar üzerinde değerlendiriliyor. [Sözlük](../reports/paper_experiments/target_definition/app_categories_v2.csv) · [Süre atfı](../src/models/category_targets.py:34) · [Nihai Category_v2 adaptörü](../src/models/causal_dataset_v1.py:220)

Ham arşivde **443.636 pencerenin tamamı** için iki hedefin bileşenlerini, birleşik değeri, belirsizlik maskesini ve sonraki pencereye kaydırmayı yeniden hesapladım. Boş sözlükle temel hedefin yeniden oluştuğunu doğruladım. Temel ve Category_v2, her deney kapsamında aynı fiziksel anahtarları, yedi girdiyi ve rol üyeliklerini kullanıyor. Arşiv eşliği, belirsizlik modelinin bütün olası ekran davranışlarını kapsadığını göstermez. Çelişkinin sonraki pencereye taşmasına ilişkin karşı örnek Bölüm 14’te. [Kapsam eşleme kodu](../src/models/causal_dataset_v1.py:114)

## 6. Ana ve operasyonel deney denetimi

| Kapsam | Çift | Temel pozitif | Category_v2 pozitif | Kişi-gün |
|---|---:|---:|---:|---:|
| Ana, iki hedef de belirsizlik kontrolünden geçmiş | 356.918 | 40.425 | 28.690 | 8.781 |
| Operasyonel | 361.950 | 42.061 | 30.016 | 8.807 |
| Yalnız eklenen çiftler | 5.032 | 1.636 | 1.326 | 2.195 |

Özgün 362.255 çiftin operasyonel kapsam dışındaki **305’inin tamamında** hedef bitişi arşivi aşıyor. Kalan çiftler arasında 4.607 satırda iki hedef de belirsiz, 228’de yalnız temel, 197’de yalnız Category_v2 belirsiz. Ortak ana satırlarda iki deneyin girdileri ve iki etiketi birebir aynı. Temelden Category_v2’ye **11.735 ana** ve **12.045 operasyonel** birleşik etiket 1→0 döndü. 0→1 dönüşü yok. Eklenen satırların temel pozitifliği **%32,51**, Category_v2 pozitifliği **%26,35**. Operasyonel kapsamın tamamında bu oranlar sırasıyla **%11,62 ve %8,29**. Ana küme zor ve pozitifliği yüksek pencereleri orantısız dışlıyor. Operasyonel deney bu seçilim etkisini görünür kılıyor. Ek satırların 2.195 kişi-gününün çoğu zaten ana kapsamda başka pencerelerle temsil edildiğinden geniş kapsamın net artışı 26 kişi-gün. [Veri kapsam sözleşmesi](../data/processed/mpu_causal_v1_final/experiment_scopes.json) · [Ek çiftlerin nedenleri](../data/processed/paper_experiments/prediction_delivery_final_v1/results/operational_exclusion_reasons.csv)

## 7. Katılımcı ayrımı ve veri sızıntısı denetimi

Tarihsel V1, Category_v2 ve nihai rol listeleri birebir eşleşti. Her katta **176 eğitim, 44 iç doğrulama, 110 dış test** üyesi var. Kat içinde roller ayrık ve her kişi yalnız bir dış test katında değerlendiriliyor. Ana deneyin üç adayı **3/150, 5/150 ve 3/300**. Kayıtlı iç doğrulama skorlarında 0,05–0,95 eşik taramasını yeniden yaptım. Üç katta da **5/150** kazandı. Ana temel eşikleri **0,25 / 0,25 / 0,30**, ana Category_v2 **0,30 / 0,30 / 0,25**. Operasyonel eşikler temelde **0,25 / 0,25 / 0,30**, Category_v2’de **0,25 / 0,30 / 0,25**. Category_v2 temel hedefin ağaç ayarlarını, operasyonel modeller ilgili ana ayarları kullanıyor. Dış test verisinin seçim hesabına girdiğine ilişkin bulgu yok. [Ana fit ve seçim](../src/models/causal_main_experiment.py:108) · [Operasyonel seçim](../src/models/causal_operational_experiment.py:145)

Ana **12** ve operasyonel **6** modelin tamamını yeniden yükledim. Eğitim satırlarından yeniden hesaplanan medyanlar ve eksiklik göstergeleri kayıtlı ön işleyicilerle uyuştu. Yedi girdide gözlenen eksik değer yoktu. İç doğrulama skorları, seçilen dış test skorları ve sabit ana modellerin genişletilmiş test skorları birebir eşleşti. Kural skorunu da tamamlanan penceredeki üç koşulun sağlanma oranı olarak yeniden ürettim. Kuralın hedefe veya gelecek pencereye erişimi yok. [Ön işleme](../src/models/tree_models.py:36) · [Kural hesabı](../src/models/refinement_exploration.py:39)

## 8. Kişiselleştirme denetimi

**330 kişinin 557.307 bant kaydını** bağımsız anahtar hesabıyla yeniden kurdum ve depodaki ham bant önek denetimini ayrıca çalıştırdım. İkisi de mevcut anahtarları doğruladı. Zaman uygunluğu **162 kişi, 48.998 fiziksel test penceresi ve 1.134 kişi-gün**. Diğer 168 kişinin 95’inde gerekli takvim kenarı eksik, 66’sında günlük kapsama yetersiz, 7’sinde testin yedi günü temsil edilmiyor. Dört süre ve üç kolda ortak kapsam **122 kişi, 37.132 pencere ve 854 kişi-gün**. Pozitif test etiketi uygunluk koşulu değil. [Bant ve gün seçimi](../src/models/causal_dataset_v1.py:131) · [Ham kesim denetimi](../src/models/causal_personalization.py:71)

D1–D14 içinde son 1/3/7/14 gün birbirinin alt kümesi. Model D15 başlangıcında donuyor ve D15–D21 ortak testinde güncellenmiyor. Bant başlangıcından sonraki `Off`, ardından gözlenen normal kapanışlı oturum ve bilinen App işareti, App ve ekran durumunun bant öncesinden kontrolsüz taşınmasını önlüyor. Yerel takvim, önceden onaylanmış farkı taşıyabiliyor. Uygun 162 kişinin günlük sınırlarında 173 `carried` ve 68 `same_candidate` kenarı gördüm. En eski taşınan onayın yaşı yaklaşık **21,8 gün**. Bu varsayımın kohortu etkilediği açıkça yazılmalı. [Nihai kişiselleştirme protokolü](../documents/mpu_causal_v1_personalization.md)

General ve Weighted aynı sıralı genel arşivi kullanıyor. Katlara göre yalnız eğitim rolünden **170 / 168 / 168 kişi** ve **177.576 / 175.736 / 175.600 satır** katkı verdi. Personal-only yalnız ilgili kişinin izinli geçmişini kullanıyor. **2.377 fitin tamamında** genel ve kişisel eğitim girdisi karmalarını, eğitim satırı sayılarını, model ön işleyicisini ve yeniden yüklenen skorları doğruladım. Ağırlık formülünün satır sırasıyla eşliğini, toplamın `g`, kişisel/genel ağırlık oranının `r` olduğunu kontrol ettim. Saklanan model, eğitim kütüphanesine geçmişte iletilen ağırlık vektörünün bağımsız kaydını içermiyor. Bu kısım, kod yolu, sıralı girdi kayıtları ve aritmetik eşlikle doğrulandı. [Fit girdileri ve ağırlıklar](../src/models/personalization_experiment.py:45) · [Fit kayıtları](../src/models/personalization_full.py:97)

Kişi-sonra-süre AP hesabı **0,05 / 0,01 / 0,01** Weighted oranlarını seçti. General eşikleri **0,25 / 0,20 / 0,20**, Personal-only her katta **0,05**, Weighted her katta **0,20**. Eşikler yalnız iç doğrulamada kişi-sonra-süre F1 ile belirlendi. Pozitifsiz doğrulama haftaları F1 seçimine katılmıyor. Kol uygunluğu Personal-only için ≥12 satır ve iki sınıf, Weighted için ≥12 satır. Süre sırasıyla Personal-only **122 / 156 / 161 / 162**, Weighted **159 / 162 / 162 / 162** kişide mevcut. Eksik kollara vekil skor atanmadı. General skorları dört sürede birebir aynı. 1.131 iç doğrulama fiti, 1.246 dış test fiti ve **573.085 dış test satırı** doğrulandı. [Seçim ve toplulaştırma](../src/models/personalization_metrics.py:42)

Ortak kohortta Personal-only AP **0,13434 → 0,23780 → 0,30712 → 0,35222**, General AP **0,41937**. Tarihsel birincil fark **+0,00298112**, %95 GA **[−0,00015597, +0,00702153]**. Nihai birincil sonuç aynı karşılaştırma kuralıyla elde edildi. Tarihsel ve nihai üç kollu ortak kümelerin fiziksel kesişiminde **121 kişi ve 36.901 pencere** var. **36.887 pencerenin** etiketi aynı. Eski ve yeni kişisel geçmişler değişebildiği için bu eşleme tek başına yöntem etkisini ayırmıyor. [Tarihsel protokol](../documents/personalization_protocol.md) · [Nihai kişiselleştirme sonuçları](../documents/mpu_final_results.md:94)

## 9. İstatistiksel güven aralıkları denetimi

Genel deneylerin **12 karşılaştırması × 3 metriği** için teslim skorlarından ayrı bir hesap yazdım. Her dış katta 110 kişiyi yerine koyarak çektim. Eşlenik koşullara aynı çekimleri uyguladım. Bir kişinin tüm pencereleri ve kişi-gün katkısı çekilme çokluğuyla birlikte taşındı. AP’de bağlı skorları aynı eşik grubu olarak aldım. Her çekimde önce kat metriğini, sonra eşit üç kat ortalamasını hesapladım. Seçili gerçek çekimlerde AP’yi fiziksel satır çoğaltarak `average_precision_score` ile de sınadım. Depodaki sentetik satır çoğaltma testi geçti. **Tohum 42 ve 10.000 tekrar ile 36 nokta tahmini, dağılım ve aralık ucu kayıtlı değerlerle eşleşti.** Tanımsız genel tekrar yoktu. [Bootstrap uygulaması](../src/models/participant_bootstrap.py:30) · [Tam aralık tablosu](../data/processed/paper_experiments/prediction_delivery_final_v1/results/participant_bootstrap_intervals.csv)

Kişiselleştirmede önce her kişinin AP’sini, sonra 14 günlük Weighted − General farkını hesapladım. Kat içinde eşlenik kişi çekimini yeniden kurdum. **122 kişi için fark +0,0026005312, %95 GA [−0,0010725681, +0,0071040666]**. Üç katın tanımlı kişi sayıları **39 / 42 / 41**. Bu istatistik genel deneylerdeki kat içi pencere AP’sinden farklı bir birimle hesaplanıyor. Aralıklar sabit modeller, seçimler ve katlar altındaki kişi değişkenliğini kapsıyor. Yeniden eğitim belirsizliği kapsam dışında. Genel aralıklar keşifsel ve çoklu sınama düzeltmesi uygulanmamış. Sıfırı içeren aralıklardan eşdeğerlik sonucu çıkarılmamış. [Bootstrap protokolü](../documents/mpu_final_bootstrap_protocol.md)

## 10. Nihai teslim paketi denetimi

İlk iki CSV’nin sütunları tam olarak **`participant_id,fold,probability,y_true`**. Her biri seçilmiş XGBoost modelinin **356.918 gerçek dış test** tahminini içeriyor. İki dosyayı kaynak tahminler ve opak pencere anahtarı üzerinden satır satır eşledim. Olasılık metni, hedef ve sahip kat birebir uyuştu. `main_window_index.csv` 1 tabanlı özgün satır eşliğini veriyor. README, dosyalardan biri bağımsız sıralanır veya filtrelenirse bu eşliğin kaybolacağını açıkça söylüyor. [Teslim README’si](../documents/mpu_final_delivery_readme.md:5) · [Satır eşleme kodu](../src/models/final_prediction_delivery.py:320)

Kişiselleştirme, operasyonel, sabit ana, kural ve eşlenik tarihsel dosyalarını kaynaklarla karşılaştırdım. **330** takma kimliğin dış test üyeliği ve önceki teslimle tutarlılığı doğrulandı. **713.836** tarihsel eşlenik satır, `common_cohort` bayrakları, eksik kollar, tekrarlanan hafta tahminleri ve kişi-gün paydaları eşleşti. Üç ana CSV’de **1.286.921** tahmin satırı var. **34 içerik dosyasının** SHA-256 değeri doğrulandı. SHA-256 listesinin kendisiyle dizinde **35 dosya** var. Paket, metrikleri yeniden hesaplamaya yetecek tahmin, karar eşiği ve paydaları taşıyor. Takma kimlikler deneyler arasında bağlantı kurabildiğinden dış paylaşım yetkisi ayrıca önem taşıyor. [Teslim bütünlük listesi](../data/processed/paper_experiments/prediction_delivery_final_v1/SHA256SUMS)

## 11. Bağımsız yeniden hesaplanan sayısal sonuçlar

F1, AP, precision, recall ve FP/gün sütunları **üç dış katın eşit ağırlıklı ortalaması**. Karışıklık matrisi üç katın toplamı ve sırası **TN / FP / FN / TP**.

| Kapsam | Hedef / model | F1 | AP | FP/gün | Precision | Recall | TN / FP / FN / TP |
|---|---|---:|---:|---:|---:|---:|---|
| Tarihsel | Temel / Kural | 0,4496 | 0,2779 | 1,7399 | 0,5201 | 0,3960 | 304.953 / 15.334 / 25.345 / 16.623 |
| Tarihsel | Temel / XGBoost | 0,5269 | 0,5420 | 2,3501 | 0,5204 | 0,5355 | 299.578 / 20.709 / 19.565 / 22.403 |
| Tarihsel | Category_v2 / XGBoost | 0,5098 | 0,4825 | 1,5624 | 0,5206 | 0,5002 | 318.592 / 13.769 / 14.976 / 14.918 |
| Ana | Temel / Kural | 0,4505 | 0,2786 | 1,6477 | 0,5246 | 0,3948 | 302.023 / 14.470 / 24.457 / 15.968 |
| Ana | Temel / XGBoost | 0,5304 | 0,5503 | 2,1958 | 0,5282 | 0,5346 | 297.210 / 19.283 / 18.891 / 21.534 |
| Ana | Category_v2 / Kural | 0,4253 | 0,2360 | 2,0346 | 0,4129 | 0,4386 | 310.360 / 17.868 / 16.120 / 12.570 |
| Ana | Category_v2 / XGBoost | 0,5125 | 0,4940 | 1,4719 | 0,5260 | 0,5002 | 315.304 / 12.924 / 14.378 / 14.312 |
| Operasyonel | Temel / Kural | 0,4519 | 0,2811 | 1,6958 | 0,5269 | 0,3955 | 304.952 / 14.937 / 25.418 / 16.643 |
| Operasyonel | Temel / XGBoost | 0,5321 | 0,5492 | 2,3050 | 0,5271 | 0,5388 | 299.590 / 20.299 / 19.466 / 22.595 |
| Operasyonel | Category_v2 / Kural | 0,4277 | 0,2389 | 2,0901 | 0,4169 | 0,4393 | 313.524 / 18.410 / 16.846 / 13.170 |
| Operasyonel | Category_v2 / XGBoost | 0,5130 | 0,4942 | 1,6834 | 0,5112 | 0,5178 | 317.108 / 14.826 / 14.547 / 15.469 |

Havuzlanmış hesaplar ayrıca doğrulandı. Örneğin ana temel XGBoost’un havuzlanmış **F1/AP’si 0,53012/0,54916**, eşit kat ortalaması **0,53041/0,55032**. Doğal tarihsel kapsam 362.255 pencere ve 8.812 tarihsel kişi-gün, ortak fiziksel kıyaslar 356.918 pencere ve 8.781 nihai kişi-gün kullanıyor. [Kat metrikleri](../data/processed/paper_experiments/prediction_delivery_final_v1/results/fold_metrics.csv)

| XGBoost kıyası | Temel | Category_v2 |
|---|---|---|
| Ortak pencerede tarihsel → nihai, her koşulun kendi etiketi, F1/AP | 0,52991/0,55112 → 0,53041/0,55032 | 0,51528/0,49489 → 0,51251/0,49399 |
| Ortak pencerede nihai − tarihsel, aynı yeni etiket, ΔF1 / ΔAP / ΔFP-gün | +0,00157 / +0,00061 / −0,04484 | −0,00170 / +0,00036 / +0,01419 |
| Ortak pencerede operasyonel − ana, aynı yeni etiket, ΔF1 / ΔAP / ΔFP-gün | +0,00031 / −0,00045 / +0,04329 | −0,00105 / +0,00072 / +0,14745 |
| Sabit ana model, geniş test, F1 / AP / FP-gün | 0,53166 / 0,54947 / 2,26105 | 0,51340 / 0,49344 / 1,53333 |
| Sabit ana model, yalnız 5.032 ek çift, F1 / AP | 0,56530 / 0,56970 | 0,53346 / 0,52214 |

Ortak pencerede operasyonel − ana XGBoost F1 ve AP aralıkları iki hedefte de sıfırı içeriyor. FP/gün artış aralıkları temelde **[+0,03406, +0,05245]**, Category_v2’de **[+0,12771, +0,16834]**. Aynı yeni etiketle tarihsel → nihai AP fark aralıkları da iki hedefte sıfırı içeriyor. Kendi etiketiyle, aynı yeni etiketle ve doğal kapsamla hesaplanan kıyasların ayrı verilmesi bilimsel olarak doğru. [Tarihsel fiziksel kıyaslar](../data/processed/paper_experiments/prediction_delivery_final_v1/results/historical_physical_comparisons.csv) · [Operasyonel kapsam kıyasları](../data/processed/paper_experiments/prediction_delivery_final_v1/results/operational_scope_metrics.csv)

## 12. Makalede savunulabilir ve savunulamaz iddialar

| İddia | Hüküm | Savunulabilir ifade |
|---|---|---|
| XGBoost sabit kurala göre daha yüksek F1 ve AP sağlıyor | **Doğrudan desteklenen** | Her iki vekil hedef ve iki nihai kapsamda geçerli. Ana F1 kazancı temelde +0,07989, Category_v2’de +0,08722. Temel hedefte bununla birlikte FP/gün artıyor. |
| Category_v2, XGBoost’un yanlış pozitif yükünü azaltıyor | **Sınırlı veya koşullu desteklenen** | Her hedef kendi etiketi ve dondurulmuş eşiğiyle değerlendirildiğinde yanlış pozitif **pencereler** azalıyor. Ana fark −0,724, operasyonel fark −0,622 FP/kişi-gün. Sabit kuralda yön ters. |
| Düzeltmelerden sonra yönsel bulgular korunuyor | **Sınırlı veya koşullu desteklenen** | Tarihsel ve nihai doğal kıyaslarda temel yönler korunuyor. Ortak yeni hedefle, tarihsel → nihai Category_v2 FP/gün küçük bir artış gösteriyor. Hazırlama değişikliğinin tekil nedensel etkisi ayrıştırılamaz. |
| Belirsiz hedeflerin dahil edilmesine karşı sonuçlar duyarlı | **Doğrudan desteklenen** | XGBoost–kural sıralaması korunuyor. Ortak pencerelerde F1/AP farkları küçük, FP/gün artışı ölçülebilir. Sabit ana model kıyası test kapsamının katkısını ayrıca gösteriyor. |
| Personal-only daha fazla geçmişle iyileşiyor | **Sınırlı veya koşullu desteklenen** | Sabit 122 kişilik kohortta ortalama AP ve F1 artıyor, dört sürede de General gerisinde. Her kişinin iyileştiği sonucu çıkarılamaz. |
| Weighted’ın General’a istatistiksel üstünlüğü gösterilemedi | **Doğrudan desteklenen** | Birincil 14 günlük AP aralığı sıfırı içeriyor. Sonuç eşdeğerlik veya olası etkinin yokluğu için kanıt sağlamıyor. |

Türkçe ve İngilizce özetler genel olarak bu sınırları koruyor. AP yorumunda pozitiflik farkı, FP/gün yorumunda pencere düzeyindeki karar birimi belirtilmeli. Klinik bağımlılık tespiti, kullanıcının istemediği kullanım, gerçek hatırlatma yükü ve müdahale başarısı bu deneylerden **desteklenmiyor**. Aynı katların tekrar kullanımı ve hazır genel arşiv varsayımı nedeniyle bağımsız dış replikasyon ve prospektif dağıtım performansı **mevcut kaynaklarla doğrulanamıyor**. [Türkçe ve İngilizce özetler](../documents/mpu_final_results.md:124)

## 13. Test, bütünlük ve yeniden üretilebilirlik

- **Testler:** Python testleri önbellek yazımı kapalı olarak çalıştırıldı. **148 başarılı, iki ONNX testi atlandı.** Atlamalar çevrimdışı araştırma model skorlarını ve aralıkları etkilemiyor. Android `0.8.2` belgeleri tarihsel V1 fold 1 modelini gösteriyor. Nihai araştırma modellerinin Android’e aktarıldığına ilişkin kanıt bulunmuyor. [Testler](../tests/test_mobile_export.py:19) · [Mobil model paketi](../documents/mobile_model_export.md)
- **Bütünlük:** Nihai veri manifestinin **362 girdisi ve 10 çıktısı**, deney manifestlerindeki model/yerel/rapor dosyaları, teslim listesi ve bulunabilen ara aşama başlangıç anlık görüntüleri mevcut dosyalarla uyuştu. Kişiselleştirme üretici manifestindeki **13 kaynak karması** da eşleşti. Teslimin koruma kurallarıyla bugünkü **15.245** dosyalık kapsamı saydım. Tam teslim öncesi ve sonrası karşılaştırmasının geçmişteki yürütülmesi yerel makbuzda kayıtlı. Bulunabilen başlangıç listeleri kapsadıkları dosyalara kanıt sağlıyor. Karma, kayda alınmasından önceki dosya durumunu veya çalışma sırasını kendi başına kanıtlayamaz. [Veri manifesti](../data/processed/mpu_causal_v1_final/manifest.json) · [Teslim makbuzu](../data/processed/paper_experiments/prediction_delivery_final_v1/verification.json)
- **Yeniden üretim:** Python **3.11.15**, NumPy **2.4.6**, pandas **3.1.0**, scikit-learn **1.9.1**, XGBoost **3.2.0** ve joblib **1.6.0** ile kayıtlı sonuçlar yeniden okunabiliyor. Üretim protokolleri, model ayarları, rol listeleri, fiziksel anahtarlar ve veri sözleşmeleri mevcut. Baştan üretim için yetkili ham arşiv, nihai yerel kaynak ağacı ve uyumlu ortam gerekiyor. `requirements.txt` tam bağımlılık kilidi sağlamıyor. Baştan model eğitimi yeniden çalıştırılmadığından birebir yeniden fit eşliği bu denetimin dışında. [Yeniden üretim yöntemi](../documents/mpu_causal_v1.md:70) · [Bağımlılıklar](../requirements.txt)

## 14. Bulunan yeni sorunlar ve önem dereceleri

**Orta — Çelişkili ekran olayının etkisi sonraki pencereye eksik taşınabiliyor.** Çelişki sayacı kendi penceresini işaretliyor. Açık oturum yokken gelen `Off`/`Unlocked` çelişkisi olası bir yeni oturum dalı açmıyor. Sentetik örnekte pencere sonundaki çelişkiyi `Unlocked` olarak çözünce sonraki pencerenin birleşik etiketi 0’dan 1’e döndü. Özgün kod sonraki pencereyi belirsizlik kontrolünden geçmiş 0 saymıştı. Arşivdeki **11 gerçek grubun 22 tekil çözümünde** ana deneyin iki birleşik etiketinde sıfır değişim buldum. Bu, kodda doğrulanmış bir sınır kusuru ve mevcut ana sonuçlarda ölçülmüş bir bozulma yok. Teslim metninde kapsamı açıkça belirtin ve yöntemin sonraki sürümünde oturum dallarını kapanışa kadar izleyen bir regresyon testi ekleyin. Kod değişikliğinde önce gerçek veri ve bant anahtarlarını karşılaştırın. Eğitim girdisi, etiketi veya seçimi değişen deneyler için yeniden fit gerekir. Yalnız test satırları etkilenirse sabit modelleri yeniden değerlendirmek yeterlidir. [Ekran durumu](../src/data/mpu_causal_v1.py:228) · [Hedef belirsizlik sınırı](../src/data/mpu_causal_v1.py:432)

**Düşük — Kişiselleştirme kesimindeki eşitlik, protokolün ima ettiğinden daha dar.** Bant filtresi hedef sonunun kesime eşitliğine izin veriyor, ancak kanıt alanı hedef sonundan başlatılıyor ve kişisel geçmiş ile testte `evidence < cutoff` gerekiyor. Dolayısıyla hedef sonu kesime eşit olan satırlar fiilen seçilemiyor. Bant denetiminde diğer koşulları sağlayıp iki zaman alanı da kesime eşit olan **127 test adayı** ve süreye göre **122–125 geçmiş adayı** gördüm. Uygulama muhafazakâr ve zaman sızıntısı oluşturmuyor. Teslim için fiilî kuralı yazmak yeterli. Eşit bitişli satırları dahil etmek ayrı bir yöntem değişikliği olur ve değişen eğitim bantlarına göre kişiselleştirme fitleri ile eşik seçiminin tekrarlanmasını gerektirebilir. [Bant filtresi](../src/models/causal_dataset_v1.py:155) · [Kanıt zamanı alt sınırı](../src/data/mpu_causal_v1.py:439)

**Düşük — Teslim README’sinin eşik hassasiyeti tarifi üreticiden farklı.** Ana ve operasyonel üreticiler `float32` model skorunu `float64`’e genişletip eşiği uyguluyor. README genel kararı `float32` karşılaştırması olarak tarif ediyor. Ana, operasyonel ve sabit ana dış test satırlarında iki yorum arasında **sıfır karar farkı** buldum. Üreticinin karşılaştırma tarifini yazmak yeterli. Yeniden eğitim gerekmiyor. [Ana tahmin kodu](../src/models/causal_main_experiment.py:224) · [Teslim eşiği açıklaması](../documents/mpu_final_delivery_readme.md:32)

**Yüksek, önceki bulgu yeniden doğrulandı — Dış paylaşım yetkisi ve tarihsel raporun görünürlüğü.** Satır düzeyi türevlerin belirtilen alıcıya iletim yetkisi yerel belgelerden doğrulanamıyor. Git’te izlenen eski veri hazırlama PDF’sinin 3. ve 14. sayfalarında gerçek kaynak envanteriyle eşleşen **sekiz katılımcı kodu** bulunduğunu yeniden doğruladım. Nihai tahmin paketindeki takma kimlikler ve ayrı pencere anahtarları bu eski raporun görünürlüğünü çözmüyor. Ekip ve yetkili kurum, satır düzeyi dış aktarım öncesinde paylaşım kapsamını ve eski örneklerin görünürlüğünü değerlendirmeli. Model eğitimiyle ilişkisi yok. [Önceki gizlilik bulgusu](../documents/paper_experiments_audit.md:172) · [data_preparation_model_exploration.pdf](<../documents/data_preparation_model_exploration.pdf>)

## 15. Kalan bilimsel sınırlılıklar

- **Ölçüm:** Eksik ekran olayları, App gözlemleri arasındaki bilinmeyen süre, arka plan olayları ve çıkarımsal kapanışlar ekran kullanımını dolaylı biçimde ölçüyor. Belirsizlik filtresi belirli olasılık sınırları sağlıyor. Kaydedilmemiş oturum dizileri ve 2016 uygulamalarının gerçek kullanım amacı çözülemiyor.
- **Zaman:** `ts_raw` fiziksel hesap için en tutarlı kaynak. Gerçek yerel saat, cihaz saatinin doğruluğu ve olayların cihaza varış gecikmesi bağımsız olarak doğrulanmadı. Son onayın taşınması, gün sınırlarının kesintisiz doğrulanmış olduğu anlamına gelmez.
- **Kapsam:** Uygunluk tam arşiv üzerinden belirleniyor. Belirsiz hedeflerin çıkarılması ana deneyin prevalansını ve test bileşimini değiştiriyor. Kişiselleştirmenin birincil sonucu dört geçmiş süresinde de üç kolu çalıştırılabilen 122 kişiye ait.
- **Genelleme:** Aynı kaynak, tekrar kullanılan katlar, farklı hedef prevalansları ve hazır genel arşiv varsayımı altında sonuçlar çevrimdışı çalışma için savunulabilir. Klinik, gerçek cihaz bildirimi ve müdahale etkisi için ayrı doğrulama gerekiyor. [Nihai yorum sınırları](../documents/mpu_final_results.md:165)

## 16. Teslim öncesi zorunlu işlemler

1. **Yöntem metnini netleştirin.** Ekran çelişkisinin sonraki pencereye taşabileceği sınır durumu, kişiselleştirmede fiilen uygulanan kesin kesim ve doğru eşik hassasiyeti tarifi yazılmalı. Yeni fit gerekmiyor.
2. **Yeniden üretim için denetlenen sürümü sabitleyin.** Nihai üretici, deney kodu, protokol, ortam sürümleri ve manifestler birlikte tanımlanmalı. Mevcut HEAD tek başına denetlenen araştırma sürümünü içermiyor. Ham arşiv, kişi düzeyi artefakt ve özel anahtar yetkili yerel erişimde kalmalı.
3. **Satır düzeyi dış aktarım öncesi yetkiyi doğrulayın.** Paylaşımın kapsamı ve eski PDF örneklerinin görünürlüğü çözülene kadar bilimsel sonuçların toplu tablolarla sunulması mümkün. Yerel CSV’lerin teknik doğruluğu doğrulandı.

## 17. Nihai hazır olma kararı

**Küçük düzeltmelerle teslime hazır.** Önceki üç Astra bulgusu arşivdeki nihai yöntem için kapanmış. Temel sayılar, dış test skorları, kişi ayrımı, kişiselleştirme sonucu ve güven aralıkları bağımsız kontrollerde yeniden üretildi. Mevcut bilimsel sonuçlar için yeniden eğitim zorunluluğu görmedim. Dışarıya satır düzeyi teslim, paylaşım yetkisinin doğrulanmasına bağlı.
