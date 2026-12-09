# MPU nihai araştırma sonuçları ve tahmin teslimi

8 Aralık 2026. Bu rapor tamamlanan ana, duyarlılık ve kişiselleştirme deneylerini, tamamlayıcı katılımcı bootstrap analizini ve yerel tahmin teslimini birleştirir. Yeni deneylerde kullanılan aynı 330 kişilik donmuş katlar önceki sonuçlarla ilişki kurmayı sağlar. Bağımsız nihai denetim **Küçük düzeltmelerle teslime hazır** hükmünü verdi. Mevcut araştırma sonuçları için zorunlu yeniden eğitim bulunmuyor. [Denetim raporu](paper_experiments_final_audit.md)

## Doğal kapsam sonuçları

| Deney | Kişi | Benzersiz pencere | Katılımcı-gün | Temel pozitif / negatif | Category_v2 pozitif / negatif | Fit | Dış test tahmin kaydı |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Tarihsel genel | 330 | 362.255 | 8.812 | 41.968 / 320.287 | 29.894 / 332.361 | Tarihsel arşiv | Özgün kapsam |
| Nihai ana | 330 | 356.918 | 8.781 | 40.425 / 316.493 | 28.690 / 328.228 | 12 | 1.427.672 |
| Kural bazlı hedef duyarlılığı | 330 | 361.950 | 8.807 | 42.061 / 319.889 | 30.016 / 331.934 | 6 | 1.447.800 |
| Nihai kişiselleştirme, zaman-uygun | 162 | 48.998 | 1.134 | 5.538 / 43.460 | — | 2.377 | 573.085 |

Kişiselleştirme satırları dört geçmiş süresi ve mevcut kollarda tekrarlanır. Kapsam sütunları benzersiz pencere sayılarıdır. Ana, duyarlılık ve kişiselleştirme fit toplamı 2.395'tir. Üç General fiti bu toplama birer kez dahildir. Sabit ana modellerin genişletilmiş skorlaması fit değildir.

Genel metrikler üç dış katın aritmetik ortalamasıdır. Aşağıdaki basım hassasiyeti hesap kaynağı değildir. [Tam hassasiyetli metrikler](../reports/paper_experiments/prediction_delivery_final_v1/natural_scope_metrics.csv)

| Deney | Hedef | Model | F1 | AP | FP/gün |
| --- | --- | --- | --- | --- | --- |
| Tarihsel | Temel | Sabit kural | 0,449632 | 0,277937 | 1,739909 |
| Tarihsel | Temel | XGBoost | 0,526881 | 0,541978 | 2,350094 |
| Tarihsel | Category_v2 | XGBoost | 0,509756 | 0,482537 | 1,562409 |
| Nihai ana | Temel | Sabit kural | 0,450518 | 0,278554 | 1,647710 |
| Nihai ana | Temel | XGBoost | 0,530408 | 0,550324 | 2,195787 |
| Nihai ana | Category_v2 | Sabit kural | 0,425285 | 0,236046 | 2,034649 |
| Nihai ana | Category_v2 | XGBoost | 0,512506 | 0,493994 | 1,471857 |
| Duyarlılık | Temel | Sabit kural | 0,451874 | 0,281149 | 1,695832 |
| Duyarlılık | Temel | XGBoost | 0,532087 | 0,549211 | 2,304966 |
| Duyarlılık | Category_v2 | Sabit kural | 0,427721 | 0,238911 | 2,090133 |
| Duyarlılık | Category_v2 | XGBoost | 0,512968 | 0,494154 | 1,683420 |

Ana ve duyarlılık koşullarında kuralın skoru ve kararı iki hedef için aynı fiziksel pencerelerde eşleşir. Category_v2 pozitif oranı ana kapsamda %11,33'ten %8,04'e, duyarlılıkta %11,62'den %8,29'a düşer. Temel hedefe göre Category_v2 ana kapsamda 11.735, duyarlılıkta 12.045 pozitif azaltır. İki kapsamda da birleşik hedefte 0→1 geçişi yoktur. Ana kapsamda eşliği bulunan bileşenlerin 1→0 geçiş sayıları uzun oturum 6.384/356.813, gece 789/356.047 ve sık başlangıç 5.847/356.918. Aynı pencere birden fazla bileşende sayılabilir. [Ana geçişler](../reports/paper_experiments/mpu_causal_v1_main_v1/label_transitions.csv) · [Operasyonel geçişler](../reports/paper_experiments/mpu_causal_v1_operational_v1/category_transitions.csv)

## Tarihsel ve nihai fiziksel kıyaslar

Aşağıdaki iki tablo 330 kişi, 356.918 fiziksel aralık ve 8.781 nedensel kişi-günü kapsar. Tarihsel skorlar ve eşikler arşivden alındı. Kendi etiketleriyle tabloda eski ve yeni hedef değerleri ayrı ayrı kullanıldı. Temelde 95 çift 0→1 ve 121 çift 1→0 değişti. Category_v2'de geçiş sayıları 85 ve 86. İkinci tablo her iki skor setini aynı yeni vekil etikete karşı ölçer. Bunun yorumunda eğitim verisi, özellik, hedef ve seçim değişiklikleri birlikte ele alınmalıdır.

### Her koşulun kendi hedefi

| Sürüm | Hedef | Model | F1 | AP | FP/gün |
| --- | --- | --- | --- | --- | --- |
| Nihai | Temel | Sabit kural | 0,450518 | 0,278554 | 1,647710 |
| Nihai | Temel | XGBoost | 0,530408 | 0,550324 | 2,195787 |
| Nihai | Category_v2 | XGBoost | 0,512506 | 0,493994 | 1,471857 |
| Tarihsel | Temel | Sabit kural | 0,452544 | 0,280389 | 1,645781 |
| Tarihsel | Temel | XGBoost | 0,529906 | 0,551122 | 2,234936 |
| Tarihsel | Category_v2 | XGBoost | 0,515281 | 0,494890 | 1,454369 |

### Ortak yeni hedef

| Sürüm | Hedef | Model | F1 | AP | FP/gün |
| --- | --- | --- | --- | --- | --- |
| Nihai | Temel | Sabit kural | 0,450518 | 0,278554 | 1,647710 |
| Nihai | Temel | XGBoost | 0,530408 | 0,550324 | 2,195787 |
| Nihai | Category_v2 | XGBoost | 0,512506 | 0,493994 | 1,471857 |
| Tarihsel | Temel | Sabit kural | 0,451487 | 0,279493 | 1,650562 |
| Tarihsel | Temel | XGBoost | 0,528839 | 0,549714 | 2,240628 |
| Tarihsel | Category_v2 | XGBoost | 0,514203 | 0,493639 | 1,457668 |

## Ana ve operasyonel XGBoost kapsam kıyasları

A farklı doğal kapsamları kullanır. B aynı 356.918 çift ve aynı etiketlerle eğitim ve doğrulama kapsamı değişiminin etkisini inceler. C aynı ana model ve eşikle skorlama kapsamını 356.918'den 361.950 çifte çıkarır. A ve C doğal paydaları, B 8.781 ortak kişi-gününü kullanır. Tüm skorlar kayıtlı dış test skorlarıdır.

| Kıyas | Hedef | Δ F1 | Δ AP | Δ FP/gün |
| --- | --- | --- | --- | --- |
| A | Temel | +0,001680 | −0,001113 | +0,109179 |
| A | Category_v2 | +0,000461 | +0,000159 | +0,211563 |
| B | Temel | +0,000307 | −0,000455 | +0,043285 |
| B | Category_v2 | −0,001049 | +0,000717 | +0,147455 |
| C | Temel | +0,001252 | −0,000854 | +0,065266 |
| C | Category_v2 | +0,000897 | −0,000551 | +0,061469 |

Ek 5.032 çiftte 1.636 temel ve 1.326 Category_v2 operasyonel pozitif vardı. Bu satırların sınıf dağılımı kapsamın tamamındakinden farklıdır. Gün paydasındaki artış, ek çiftlerin değerlendirilmeyen yeni yerel günler ekleyebilmesinden kaynaklanır. [Üç kıyasın tam kayıtları](../reports/paper_experiments/mpu_causal_v1_operational_v1/scope_differences.csv) · [Ek çiftler](../reports/paper_experiments/mpu_causal_v1_operational_v1/added_windows.csv)

## Katılımcı güven aralıkları

12 fark × 3 metrik için her dış katta kişileri yerine koyarak örnekleyen eşlenik bootstrap, 10.000 tekrar ve tohum 42 kullanıldı. Her çekimde kişinin bütün pencereleri, yanlış pozitifleri ve kişi-gün katkısı birlikte taşındı. Kat içi AP, skor eşiklerinde ağırlıklı precision–recall basamaklarından hesaplandı. Farklar üç eşit ağırlıklı kat değerinden elde edildi. 36 aralığın hiçbirinde tanımsız tekrar yoktu. [Tam hassasiyetli farklar](../reports/paper_experiments/prediction_delivery_final_v1/participant_bootstrap_intervals.csv) · [Protokol](mpu_final_bootstrap_protocol.md)

| Kapsam | Fark yönü | Koşul | Δ F1 [%95 GA] | Δ AP [%95 GA] | Δ FP/gün [%95 GA] |
| --- | --- | --- | --- | --- | --- |
| Ana | XGBoost − sabit kural | Temel | +0,079889 [+0,070288; +0,089075] | +0,271770 [+0,254519; +0,285862] | +0,548077 [+0,457178; +0,639841] |
| Ana | XGBoost − sabit kural | Category_v2 | +0,087221 [+0,074540; +0,097576] | +0,257948 [+0,232396; +0,277783] | −0,562792 [−0,709076; −0,426621] |
| Ana | Category_v2 − temel | XGBoost | −0,017902 [−0,036009; −0,004218] | −0,056330 [−0,080922; −0,037775] | −0,723930 [−0,809993; −0,631310] |
| Ana | Category_v2 − temel | Sabit kural | −0,025234 [−0,037880; −0,015022] | −0,042508 [−0,053529; −0,032585] | +0,386939 [+0,313019; +0,471236] |
| Duyarlılık | XGBoost − sabit kural | Temel | +0,080214 [+0,071048; +0,088968] | +0,268061 [+0,250373; +0,282969] | +0,609134 [+0,517348; +0,702968] |
| Duyarlılık | XGBoost − sabit kural | Category_v2 | +0,085246 [+0,073261; +0,095332] | +0,255242 [+0,230243; +0,275312] | −0,406712 [−0,553398; −0,268861] |
| Duyarlılık | Category_v2 − temel | XGBoost | −0,019120 [−0,036111; −0,006188] | −0,055057 [−0,078547; −0,037600] | −0,621546 [−0,705724; −0,527377] |
| Duyarlılık | Category_v2 − temel | Sabit kural | −0,024152 [−0,036451; −0,014165] | −0,042238 [−0,053068; −0,032489] | +0,394301 [+0,319464; +0,480057] |
| Ortak ana | Duyarlılık − ana XGBoost | Temel | +0,000307 [−0,000700; +0,001361] | −0,000455 [−0,001235; +0,000539] | +0,043285 [+0,034064; +0,052451] |
| Ortak yeni hedef | Nihai − tarihsel XGBoost | Temel | +0,001569 [+0,000371; +0,002751] | +0,000610 [−0,000890; +0,002104] | −0,044841 [−0,058848; −0,031560] |
| Ortak ana | Duyarlılık − ana XGBoost | Category_v2 | −0,001049 [−0,002973; +0,001040] | +0,000717 [−0,000311; +0,001759] | +0,147455 [+0,127714; +0,168341] |
| Ortak yeni hedef | Nihai − tarihsel XGBoost | Category_v2 | −0,001697 [−0,003477; +0,000258] | +0,000355 [−0,001835; +0,002632] | +0,014189 [+0,001104; +0,026984] |

## Kişiselleştirme

Nihai ortak kapsam 122 kişi, 37.132 fiziksel pencere ve 854 gün. AP, F1 ve FP/gün eşit kişi ortalamalarıdır. Tarihsel doğal ortak kapsam 124 kişi, 38.300 pencere ve 868 gün. Aşağıdaki iki sütun kendi doğal kohortlarını kullanır. [Kişiselleştirme metrikleri](../reports/paper_experiments/mpu_causal_v1_personalization_v1/metrics.csv) · [Tarihsel kıyas](../reports/paper_experiments/mpu_causal_v1_personalization_v1/historical_natural_comparison.csv)

| Geçmiş (gün) | Kol | Tarihsel AP / F1 / FP-gün | Nihai AP / F1 / FP-gün |
| --- | --- | --- | --- |
| 1 | General | 0,428690 / 0,403074 / 3,819124 | 0,419373 / 0,395157 / 3,731850 |
| 1 | Personal-only | 0,136182 / 0,195915 / 29,262673 | 0,134343 / 0,199797 / 28,891101 |
| 1 | Weighted | 0,429540 / 0,407076 / 3,779954 | 0,418222 / 0,399004 / 3,974239 |
| 3 | General | 0,428690 / 0,403074 / 3,819124 | 0,419373 / 0,395157 / 3,731850 |
| 3 | Personal-only | 0,235093 / 0,230533 / 25,618664 | 0,237799 / 0,226552 / 25,074941 |
| 3 | Weighted | 0,429605 / 0,403619 / 3,797235 | 0,418939 / 0,398652 / 3,944965 |
| 7 | General | 0,428690 / 0,403074 / 3,819124 | 0,419373 / 0,395157 / 3,731850 |
| 7 | Personal-only | 0,301334 / 0,276627 / 16,123272 | 0,307119 / 0,275656 / 16,366511 |
| 7 | Weighted | 0,431923 / 0,404707 / 3,800691 | 0,421215 / 0,397771 / 3,994145 |
| 14 | General | 0,428690 / 0,403074 / 3,819124 | 0,419373 / 0,395157 / 3,731850 |
| 14 | Personal-only | 0,347126 / 0,300460 / 15,129032 | 0,352215 / 0,300926 / 14,956674 |
| 14 | Weighted | 0,431671 / 0,406271 / 3,830645 | 0,421973 / 0,397907 / 4,014052 |

| Geçmiş (gün) | General | Personal-only | Weighted | İzinli kişisel geçmiş satırı |
| --- | --- | --- | --- | --- |
| 1 | 162 | 122 | 159 | 5.786 |
| 3 | 162 | 156 | 162 | 19.980 |
| 7 | 162 | 161 | 162 | 48.677 |
| 14 | 162 | 162 | 162 | 99.447 |

Birincil 14 günlük Weighted − General AP farkı **+0,0026005312** ve %95 GA **[−0,0010725681, +0,0071040666]**. 122 eşli farkın tamamı tanımlıydı. Kat başına farklar 39, 42 ve 41 kişi için sırasıyla +0,001301, +0,000362, +0,006131. Tarihsel 124 kişilik ana fark +0,0029811156, %95 GA [−0,0001559661, +0,0070215350]. Daha geniş 14 günlük ikili nihai kapsamda 162 kişinin 159'unda AP farkı tanımlıydı, fark +0,0052119838 ve %95 GA [−0,0000607236, +0,0123337519]. Birincil aralık sıfırı içeriyor. Weighted üstünlüğü gösterilemedi ve eşdeğerlik sınanmadı. [Tüm süre ve kol farkları](../reports/paper_experiments/mpu_causal_v1_personalization_v1/comparisons.csv) · [Sabit ikili kohort](../reports/paper_experiments/mpu_causal_v1_personalization_v1/fixed_general_weighted_curve.csv)

Zaman-uygun eski ve yeni kohortların kesişimi 161 kişi ve 48.767 fiziksel pencere. Dört süre ve üç kolun ortak kohortları 121 kişi ve 36.901 fiziksel pencerede eşleşti. Bunların 36.887'sinde etiket aynıydı. 121 kişinin 120'sinde test bandı sınırlarının ikisi de aynı, yalnız 12'sinde uygun test anahtarlarının tamamı aynıydı. 14 gündeki ortak fiziksel betimleyici yeni − tarihsel AP farkları General +0,003033, Personal-only +0,004852 ve Weighted +0,001432. Her koşul kendi etiketini kullanır. Koşulların geçmiş satırları da değişebildiğinden kıyas doğal kohort farkını tek başına açıklamaz. [Fiziksel kişiselleştirme kıyasları](../reports/paper_experiments/mpu_causal_v1_personalization_v1/historical_physical_comparison.csv)

## Makale özeti

**Türkçe.** XGBoost iki vekil hedef ve iki deney kapsamında sabit kurala göre daha yüksek F1 ve AP elde etti. Category_v2 etiketine geçiş XGBoost F1 ve AP'sini düşürdü. XGBoost FP/gün değeri ana kapsamda 2,196'dan 1,472'ye, duyarlılıkta 2,305'ten 1,683'e indi. Sabit kuralda Category_v2 ile FP/gün arttı. Nedensel hazırlama ve kural bazlı hedef duyarlılığı bu yönleri değiştirmedi. Duyarlılık ve ana model ortak etikette kıyaslandığında F1 ve AP fark aralıkları sıfırı içerdi, FP/gün arttı. Aynı yeni etiketlerle tarihsel–nihai AP farkı her iki hedefte küçüktü ve aralıklar sıfırı içerdi. Weighted kişisel geçmişin 14 günlük AP katkısı +0,00260 ve %95 GA [−0,00107, +0,00710] idi. Personal-only geçmiş arttıkça iyileşti ve dört sürede de General'in gerisinde kaldı.

**English.** XGBoost achieved higher F1 and AP than the fixed rule for both proxy targets in the main and operational sensitivity datasets. The Category_v2 definition reduced XGBoost F1, AP and false-positive windows per participant-day. The fixed rule produced more false-positive windows per participant-day under Category_v2. These directions persisted after causal preprocessing and inclusion of uncertain operational labels. On the same evaluation windows and labels, sensitivity versus main XGBoost F1 and AP intervals included zero, while false-positive windows increased. Historical and final XGBoost AP differences were small under the same new labels, with intervals including zero. The primary 14-day Weighted–General participant-mean AP difference was +0.00260 (95% CI −0.00107 to +0.00710). Personal-only improved with longer history and remained below General in all four settings. These proxy outcomes do not establish clinical status or intervention effectiveness. Source clock and event arrival times were not independently verified.

## Teslim doğrulaması

Diskten yeniden okunan üç temel tahmin dosyasının 1.286.921 kaydı, ek XGBoost ve sabit kural kayıtlarıyla birlikte gerçek dış kat, etiket, fiziksel aralık ve kaynak skoruna göre doğrulandı. Genel doğal ve genişletilmiş kat metrikleri ve kişiselleştirme kişi ortalamaları bağımsız hesaplandı. Tarihsel kişiselleştirme birincil aralığı ve iki fiziksel kesişim tekrar üretildi. Teslim öncesi ve sonrası 15.245 korunan dosyanın SHA-256 değerleri aynıydı. Paket 34 içerik dosyası için SHA-256 listesi içerir. Testlerde 148 başarılı, iki ONNX mobil testi mevcut bağımlılık nedeniyle atlandı. Bu aşamada yeni araştırma fiti yoktur.

## Yöntem kararlarının tarihçesi

| Karar | Gerekçe ve nicel dayanak |
| --- | --- |
| Bağımsız Astra denetimi | Tarihsel üreticide açık kalan son oturum, 12 kişinin 19 girdisinde ileri kayda bağımlılık oluşturdu. 33.437 sayılmış App geçişinde en az bir uç eksikti ve 9.123 uygun pencere etkilendi. Eski sabit saat dönüşümüyle kaynak `ts` arasında 73 kişide 41.813 Screen/App olayında en az beş dakika fark vardı. |
| 8 Aralık mentör geri bildirimi | Mentör geri bildiriminde bilinen paketlerin karşılaştırılması, saat farkının kişi düzeyinde incelenip kararın belgelenmesi, kapanmayan oturumların Off, yeni ekran açılışı veya uzun gözlem boşluğuyla ele alınması ve etiket penceresi veri sonunu aşan çiftlerin çıkarılması istendi. Düzeltmelerden sonra aynı katlarla yeniden değerlendirme istendi. Uygulama ayrıntıları ve aşağıdaki ek kapsam kararları araştırma ekibine aittir. |
| App sayacı | Ardı ardına gelen bilinen ön plan paketleri karşılaştırılır. Boş, eksik, literal `null` ve sistem önekli işaretler atlanır. Fark ikinci olaya atanır. Aynı milisaniyedeki çelişkili paketler atlanır. Ekran ve oturum sınırlarında sıfırlama kaldırıldı. İlk oturum sınırlı sürüm 734.514 tarihsel geçişi 459.635'e düşürmüş ve tekrarlı Unlocked nedeniyle aynı oturumdaki 1.927 farklı paket çiftini atlamıştı. Nihai sayaç ortak 361.950 çiftte 708.024. Category_v2 süre atfı ayrı tutulduğu için bilinmeyen süre eskisi gibi bilinmiyor kalır. |
| Tek fiziksel zaman ekseni | Tarihsel `timezone + 1` yaz saati düzeltmesi başlangıç varsayımı olarak korundu. 330 kişinin 326'sında baskın fark +2 saatti, 319 kişide Screen/App uyumu en az %99'du ve yedi kişide birden fazla gün süren fark rejimleri görüldü. Saniye çözünürlüklü `ts` için 38.779 çelişkili ekran kümesi, milisaniyeli `ts_raw` için 11 küme bulundu. Mentörün Esm örneğindeki `ts` anket gönderimini, `ts_raw` yanıtı gösteriyordu. Fiziksel süre, sıra ve yarı açık 30 dakikalık pencere ızgarası için `ts_raw` kullanıldı. |
| Nedensel yerel saat kalibrasyonu | Metadata başlangıç varsayımıdır. Yalnız çelişkisiz güvenilir Screen/App olayları, en yakın tam saate ±2 saniye ile uyduklarında oy verir. Ayrı milisaniyelerde en az 20 ardışık oy ve ilk-son arasında en az 60 saniye aranır. 30 dakikalık gözlem boşluğu diziyi keser. Onay ileriye uygulanır, fiziksel ızgara sabittir. Kaynak gerçek yerel saatinin bağımsız doğrulaması bulunmuyor. |
| Off, On ve timeout | Unlocked başlatır, tekrarı yeni başlangıç oluşturmaz. Off normal, son Unlocked üzerinden bir saniyeyi aşan güvenilir On çıkarımsal kapanıştır. Geniş güvenilir sensör akışında 30 dakikalık boşluk timeout oluşturur. 7.806 uzun normal Off oturumunda geniş akışta 372, Screen/App akışında 3.763 uzun boşluk vardı. Esm ve Photo farklı olay anlarını temsil edebildiğinden timeout'u sıfırlamaz. Timeout'un tahmini bitişi son güvenilir olay, kararın erişimi 30 dakika sonradır. Kayıt sonunda yapay Off eklenmez. Arka plan sensörü, gözlemin sürmesine kanıt sağlar ve ekran durumunu kesinleştiremez. |
| Üç saat ve yedi özellik | Girdi örtüşmesi ve önceki oturum süresi üç saatle sınırlı kaldı. Üç saati aşan kapanışlar hedefin temiz süre hesabına girmez, gözlenen uygun başlangıç sayılabilir. Yedi model girdisinin sırası ve birimleri tarihsel karşılaştırma için korundu. Tanı sütunları model girdisi değildir. Hedef, sonraki yarım saatte tam süresi en az 20 dakika olan geçerli uzun oturum teması, gece 00.00–05.00'te en az 300 saniye veya en az altı başlangıcın VEYA'sıdır. |
| 305 veri sonu çifti ve 5.032 ek çift | 362.255 tarihsel çiftten hedef penceresi veri sonunu aşan 305'i her iki yeni kapsamda çıkarıldı. Ortak ana kapsam için her iki vekil etiketin de tanımlı belirsizlik kuralları altında sabit olması istendi. İlave 5.032 dışlama araştırma ekibinin kararıdır. Duyarlılık deneyinde bu satırlar kural bazlı hedefleriyle geri alındı. Ek satırlarda temel pozitif oranı 1.636/5.032, toplam operasyonel kapsamda 42.061/361.950. Category_v2 için bu oranlar 1.326/5.032 ve 30.016/361.950. |
| Kişiselleştirme takvimi | Önceki 82.881 işaretli fiziksel pencerenin 128'inde karşıt saat farkı adayı vardı. Son doğrulanmış fark gözlem boşluğunda ya da aynı fark yeniden doğrulanırken taşınabilir. Farklı aktif aday ve doğrulanmamış metadata gün sınırını onaylamaz. Yaş ve kalite kaydedilir. Uzun boşlukta gözlenmemiş fark değişikliği mümkündür. Bu takvim kararı ana hedefin belirsizlik kontrolünü gevşetmedi. |
| Donmuş katlar ve ana model seçimi | Her katta 176 eğitim, 44 iç doğrulama ve 110 dış test üyesi korundu. Ana temel hedef için aynı üç XGBoost adayı yeniden değerlendirildi. Dış test seçime katılmadı. Üç katta kazanan 5 derinlik ve 150 ağaçtı. Category_v2 aynı model ayarlarıyla, duyarlılık da katın ana konfigürasyonuyla eğitildi. Her hedef kendi iç doğrulama F1'iyle eşik seçti. Eski modeller ve raporlar tarihsel kapsam ve yöntemlerin izlenebilirliği için korundu. |
| Kişiselleştirme seçimleri | General arşivi kişi ayrımıyla korundu. 1/3/7/14 gün ve ortak ileri test haftası sabit tutuldu. İç doğrulama, tarihsel 0,01/0,05/0,20 adaylarından Weighted oranını kişi-sonra-süre AP ile, kol eşiklerini F1 ile seçti. Ana deneyin temel hedef ağaç ayarları kullanıldı. Dış test haftasının kanıt zamanı sabit kesime bağlandı. |

Belirsizlik kontrolünden geçmiş hedef, tanımlanan saat ve oturum belirsizliği kuralları altında değeri değişmeyen vekil etikettir. Kullanıcı davranışına ilişkin bağımsız doğrulama yoktur. Category_v2, doğrulanmış mesajlaşma, harita/navigasyon/ulaşım ve müzik/podcast paketlerinin katkısını kendi süre atfı kurallarıyla ele alır. İlk güvenilir paket için 10 saniye kuralı korundu. [Bağımsız ilk denetim](paper_experiments_audit.md) · [Veri yöntemi ve nicel doğrulamalar](mpu_causal_v1.md) · [Ana deney protokolü](mpu_causal_v1_main_experiment.md) · [Duyarlılık protokolü](mpu_causal_v1_operational_sensitivity.md) · [Kişiselleştirme protokolü](mpu_causal_v1_personalization.md)

## Makale için çıktı envanteri

| Grafik veya tablo | Kapsam ve toplulaştırma |
| --- | --- |
| [Ana deney karşılaştırması](../reports/paper_experiments/mpu_causal_v1_main_v1/final_main.png) | İki hedef × sabit kural ve XGBoost. F1, AP, FP/gün, eşit dış kat ortalaması. |
| [Tarihsel ve nihai doğal kapsamlar](../reports/paper_experiments/mpu_causal_v1_main_v1/natural_comparison.png) | Özgün 362.255 ve nihai 356.918 fiziksel çift. Doğal hedefler ve günler, eşit kat ortalaması. |
| [Ortak fiziksel pencereler, koşulun kendi hedefi](../reports/paper_experiments/mpu_causal_v1_main_v1/common_own_label.png) · [Aynı yeni hedef](../reports/paper_experiments/mpu_causal_v1_main_v1/common_new_label.png) | 356.918 aralıkta üç katın F1, AP ve FP/gün ortalaması. İkinci grafik ortak yeni vekil etiketi kullanır. |
| [Ana değişim grafiği](../reports/paper_experiments/mpu_causal_v1_main_v1/metric_differences.png) · [Ana karıştırma matrisleri](../reports/paper_experiments/mpu_causal_v1_main_v1/confusion_matrices.png) | F1, AP ve FP/gün farkları eşit kat ortalamasından, matrisler pencere sayımlarından gelir. |
| [Duyarlılık kapsam kıyasları](../reports/paper_experiments/mpu_causal_v1_operational_v1/scope_comparisons.png) · [Duyarlılık karıştırma matrisleri](../reports/paper_experiments/mpu_causal_v1_operational_v1/confusion_matrices.png) | Ana ve kural bazlı kapsam, ortak fiziksel pencereler ve sabit ana modellerin genişletilmiş değerlendirmesi. Metrik farkları eşit kat ortalaması, matrisler toplam pencere sayımı. |
| [Kişiselleştirme performans eğrileri](../reports/paper_experiments/mpu_causal_v1_personalization_v1/performance.png) | 122 kişilik ortak kohortta AP, F1, FP/gün. Eşit kişi ortalaması ve katmanlı %95 aralıklar. |
| [Kişiselleştirme uygunluğu](../reports/paper_experiments/mpu_causal_v1_personalization_v1/coverage.png) · Yerel `participant_differences.png` | Süreye ve kola göre kişi sayısı. Ortak kohortta General'e karşı kişi bazlı AP ve FP/gün farklarının dağılımı. |
| [Bootstrap farkları ve birincil kişiselleştirme aralığı](../reports/paper_experiments/prediction_delivery_final_v1/participant_intervals.pdf) | Genel karşılaştırmalarda üç eşit kat ortalaması. Birincil kişiselleştirmede 122 eşit ağırlıklı kişinin AP farkı. 10.000 eşlenik tabakalı çekim. |

## Yorum sınırları

Yoğun kullanım vekil hedefleri klinik bağımlılık teşhisi, istenmeyen kullanım veya müdahale başarısı ölçümü değildir. AP sınıf yaygınlığına duyarlıdır. FP/gün yanlış pozitif pencere oranıdır ve cihaz bildirim sayısı ölçülmedi. Aynı katlar yeniden kullanıldığı için yeni sonuçlar bağımsız dış replikasyon olarak yorumlanamaz. Cihaz saati ile gerçek olay varış zamanları bağımsız doğrulanmamıştır. Kişiselleştirme hazır geliştirme arşivi varsayımına dayanır. Güven aralıkları dondurulmuş modeller ve seçimlerdeki katılımcı değişkenliğini kapsar. Model yeniden eğitiminin değişkenliği ayrıca ölçülmedi. Ek karşılaştırmalar keşifseldir ve çoklu karşılaştırma düzeltmesi uygulanmadı.

## Nihai denetim sonrası yöntem açıklamaları

Ekran çelişkisinin sonraki pencereye taşınmasına ilişkin sentetik karşı örnek ve gerçek 11 gruptaki 22 tekil çözüm kaydedildi. Uygulanan kişiselleştirme kesimi, yaklaşık 21,8 günlük en yüksek taşınan saat onayı yaşı ve tahmin eşiğinin sayısal hassasiyeti yöntem ve teslim belgelerinde açıklanıyor. Category_v2 sözlüğünde 103 paket, 88 kayıtlı doğrulama ve 44 dışlama adayı var. [Veri yöntemi](mpu_causal_v1.md) · [Kişiselleştirme](mpu_causal_v1_personalization.md) · [Teslim sözleşmesi](mpu_final_delivery_readme.md)

Yerel teknik teslim hazır. Satır düzeyi dış aktarım yetkisi açık bir bekleyen konudur. Tarihsel PDF’deki kaynak katılımcı kodlarının görünürlüğü ayrıca değerlendirilmeli. [Sürüm ve paylaşım kaydı](mpu_final_reproduction.md)

## Yeniden üretim ve denetim

Satır düzeyi paket Git dışında `data/processed/paper_experiments/prediction_delivery_final_v1/` dizinindedir. Üç ana CSV kök dizinde, duyarlılık ve sabit ana skorları ayrı alt dizinlerdedir. README sütun, kapsam, payda, eşik ve eşleme sözleşmesini içerir. Önceki 330 katılımcının takma kimliği korunmuştur. Yeni opak pencere kimlikleri nihai koşullarda ortak kullanılır. Tahmin metni kaynak ondalık biçimini korur. Takma kimlik tek başına tam anonimliği garanti etmez. [Teslim sözleşmesi](mpu_final_delivery_readme.md) · [Dondurulmuş bootstrap protokolü](mpu_final_bootstrap_protocol.md) · [Teslim ve doğrulama üreticisi](../src/models/final_prediction_delivery.py)
