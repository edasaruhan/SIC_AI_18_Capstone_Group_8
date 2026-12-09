# MPU nedensel veri hazırlama v1

Bu belge, özgün V1'den ilk nedensel üretime ve nihai üretime uzanan yöntem kararlarını kaydeder. `mpu_causal_v1` bir veri hazırlama sürümüdür. Category_v2, aynı girdilerle karşılaştırılan alternatif hedef tanımıdır. Tarihsel veri, modeller, skorlar, katlar, tahmin teslimleri, Astra denetimi ve ilk nedensel paket saklanır. Böylece eski sonuçların kapsamı ve yöntemleri tekrar izlenebilir. [Bağımsız denetim](paper_experiments_audit.md) · [Kişiselleştirme protokolü](personalization_protocol.md)

## Karar kaydı

### Fiziksel zaman ve yerel takvim

Özgün V1, milisaniyeyi saniyeye çevirip `timezone + 1` saat ekliyordu. İsmail'in teslim betiği bu biçimiyle `46d7bba` ile depoya girdi. Kod yorumu ve veri hazırlama raporu artı bir saati yaz saati düzeltmesi olarak belgeliyor. Olayların ham damgayla sıralanması ve yerel saate açıkça çevrilmesi erken geliştirme notlarında da yer alıyor. Katılımcıların gerçek yerel saat dilimi geçmişi bağımsız olarak doğrulanmadı. [Eski yükleyici](../src/data/mpu_pipeline.py#L63) · [Geliştirme notları](development_notes.md) · [Veri hazırlama raporu](data_preparation_model_exploration.pdf)

Ham taramada sabit 330 kişinin 326'sında baskın `ts − ts_raw` farkı +2 saatti. 319 kişinin Screen/App olaylarının en az %99'u kendi baskın farkıyla uyuştu. Yedi kişide birden fazla gün süren farklı saat rejimleri görüldü. Saniyeye yuvarlanan `ts` ile 38.779, ham milisaniyeyle 11 çelişkili eşzamanlı ekran kümesi vardı. Mentörün işaret ettiği anket örneğinde `ts` gönderimi (16.13.53), `ts_raw` yanıtı (16.16.12) temsil ediyordu. Photo kayıtları da farklı olay anları içerebiliyor. Bu nedenle yalnız `ts` kullanımı fiziksel sıra ve süre için seçilmedi. Sabit fark, çoğunlukta işe yarayan bir başlangıç varsayımı olarak kaldı. Katılımcının bütün arşivinden öğrenilen baskın farkı geçmişe uygulamak tahmin anı erişim kuralını ihlal ederdi.

Nihai yöntem süre, sıra ve yarı açık 30 dakikalık UTC ızgarası için tek `ts_raw` eksenini koruyor. T anındaki olay bir sonraki pencereye girer. Sabit kaynak kabul filtresi, V1 katılımcı tarih aralığını iki günlük toleransla UTC'ye geri çevirir. Bu tarihsel arşiv filtresi canlı bir kalibrasyon kuralı değildir. Ham sıra geri sıçramaları tanı olarak saklanır.

Saat dilimsiz `ts` takvim bileşenleri ile ham damga farkı, yalnız güvenilir Screen/App gözlemlerinden hesaplanır. En yakın tam saate ±2 sn içinde uyan tekil milisaniyeler oy verir. Çelişkili paket, ekran veya takvim kaydı oy üretmez. Yeni fark en az 20 ardışık oy ve ilk–son arasında en az 60 sn ile onaylanır. İki saniye kaynak çözünürlüğünü kapsar, 20 oy önceki günlük rejim tanısına dayanır, 60 sn kısa kayıt kümelerinin rejim değiştirmesini sınırlar. Bunlar model performansından bağımsız araştırma parametreleridir. 30 dk gözlem boşluğu oy dizisini keser. Onay yalnız ileri uygulanır ve fiziksel ızgarayı değiştirmez. Girdi saati ve haftanın günü pencere başındaki, FP/katılımcı-gün için yerel tarih tahmin anındaki saat durumundan gelir. [Nedensel üretici](../src/data/mpu_causal_v1.py)

### Oturum ve üç saat politikası

Eski V1 kapanmayan son oturumun katkısını atlıyordu. Denetim 12 kişide 19 ortak girdi satırının sonradan gelen kapanış bilgisine duyarlı olduğunu gösterdi. Nihai üretimde `Unlocked` oturumu açar, tekrarı yeni başlangıç üretmez. `Off` normal kapanıştır. Son `Unlocked` üzerinden bir saniyeyi aşan tekil `On` çıkarımsal kapanıştır. Önceki taramada bir saniye içinde 19 yakın kayıt saptandı. Yakın `On` ve aynı milisaniyedeki çelişkili ekran değerleri kalite bilgisi olarak kalır.

Geniş güvenilir akışta 30 dk olay boşluğunda timeout oluşur. Tam son tarihte gözlem varsa timeout önlenir. Esm ve Photo bu saati sıfırlamaz. Karar, son güvenilir olay + 30 dk'da erişilebilir, tahmini bitiş son güvenilir olaydır. Sağdan sansürlü oturumda yapay Off kaydı yoktur. Yeni kapanış geçmiş tahmin girdisini değiştirmez. 7.806 uzun, normal Off ile kapanmış oturumun 372'sinde geniş akışta, 3.763'ünde yalnız Screen/App akışında 30 dk'yı aşan boşluk bulundu. Geniş akış gözlem kaybıyla uygulama hareketinin olmamasını ayırmaya yardımcı olur. Arka plan sensörleri ekranın açık olduğunu kesinleştiremez.

Üç saat sınırı uzun süre kuyruğuna uygulanan tarihsel kalite kuralı olarak korundu. Girdi örtüşmesi ve önceki oturum süresi üç saatle sınırlanır. Hedef tarafında üç saati aşan kapanışların temiz süre katkısı yoktur. Gözlenen başlangıç, geçerli bir sayım olarak kalabilir. İlk nedensel üretimde 330 kişinin 366.307 kapanışının 487'si üç saati aşıyordu. Bu ölçüm süre sınırının kaldırılması için bir gerekçe sağlamadı.

### App geçişi ve yedi girdi

Özgün V1'in oturumlar üstü karşılaştırması bazı eksik paket işaretlerini uygulama gibi sayıyordu. Mentör, eksik kayıtların atlanmasını doğrudan kabul etti. İlk nedensel sürüm ayrıca ekran ve oturum sınırlarında durumu sıfırladı. Bu seçenek eski sayaçtan yaklaşık %37,42 daha az geçiş üretti ve aynı oturum içindeki 1.927 farklı bilinen paket çifti tekrarlı `Unlocked` nedeniyle karşılaştırılmadı. Ana özellik için seçilen çözüm, V1 ölçüm anlamını ve önceki modellerle yorumlanabilirliği koruyarak **ardışık bilinen ön plan uygulaması kayıtları arasındaki değişimi** sayar. Bu ölçüm kesintisiz tek ekran oturumu içinde gerçekleşen gerçek geçişi doğrulamaz.

Boş/eksik/literal `null` ve `+`, `=`, `-` önekli sistem kayıtları atlanır. Aynı milisaniyedeki tek bilinen paket bir kez gözlenmiş sayılır. Birden çok farklı bilinen paket varsa sıra uydurmamak için o milisaniyeye oy verilmez ve önceki bilinen paket korunur. Değişim ikinci bilinen kaydın penceresine yazılır. Pencere, ekran, oturum ve gözlem boşluğu sınırlarında önceki bilinen paket taşınır. Yeni katılımcının sayaç durumu boştur. Eski oturum sınırlı sayaç `app_session_limited` alanında saklanır. `app_skip_only` ilk üretimdeki ham kaynak sırası tanısına karşılıktır. Category_v2 süre atfı ayrı işler. Boş veya çelişkili paketin süresi bilinmiyor kalır, mevcut dışlama sözlüğü ve ilk güvenilir paket için 10 sn kuralı korunur.

| Sıra | Girdi | Birim |
|---|---|---|
| 1 | `screen_s` | saniye |
| 2 | `sessions_started` | sayı |
| 3 | `longest_run_s` | saniye |
| 4 | `app_switches` | sayı |
| 5 | `prev_session_s` | saniye |
| 6 | `hour` | 0–23 yerel saat |
| 7 | `dow` | 0–6, Pazartesi 0 |

Yedi girdinin sırasını korumak, yeni tanı sütunlarının farklı bir model kapsamı oluşturmasını önler. Eksik App sayısı, kapanış nedeni, saat kanıtı ve kalite alanları model girdileri arasında yer almaz.

### Hedefler ve iki deney kapsamı

Hedef bir sonraki bitişik 30 dk penceredir. Geçerli uzun oturum, hedef pencereye temas eden ve **tam süresi** en az 20 dk olan oturumdur. Gece ölçütü yerel 00.00–05.00 ve en az 300 sn temiz örtüşmedir. Sık başlangıç en az altı gözlenen kabul edilmiş başlangıçtır. Birleşik hedef üç bileşenin VEYA'sıdır. Bir kesin pozitif birleşimi belirleyebilir, birleşik negatif için bütün bileşenlerin çözülmesi gerekir.

| Terim | İngilizce | Teknik alan veya seçenek |
|---|---|---|
| Belirsizlik kontrolünden geçmiş hedef | Uncertainty-screened label | `cert_*`, `y_cert_*`, `policy="certified"` |
| Belirsiz hedef | Uncertain label | `uncertain_*`, `y_uncertain_*`, ilgili kontrol sonucu boş |
| Kural bazlı hesaplanan hedef | Operational label | `lab_*`, `y_next_*`, `policy="operational"` |
| Belirsizlik kontrolünden geçmiş ortak veri seti | Uncertainty-screened common dataset | İki hedefin de `y_cert_any` değeri bulunan ortak fiziksel pencereler |

Kontrolden geçmiş bir değer tanımlanan yerel saat ve kapanış belirsizliği kuralları altında değişmiyor demektir. Kullanıcı davranışının bağımsız doğrulaması değildir. Normal Off kapanışı alt sınıra katkı sağlayabilir. On olası bitiş üst sınırıdır. Timeout ve sağdan sansür için üst zarf başlangıçtan üç saate kadardır. Bileşenlerin kanıt zamanları pencere sonundan ayrı saklanır.

Ana kapsam, temel ve Category_v2 hedeflerinin ikisi de belirsizlik kontrolünden geçen ortak veri setidir. Duyarlılık kapsamı, iki bitişik geçerli heartbeat penceresi ve hedef bitişinin son güvenilir gözlemi aşmaması koşullarını karşılayan bütün kural bazlı hedeflerdir. Mentörün doğrudan istediği eksik paket düzeltmesi ve kayıt sonunu aşan hedeflerin çıkarılmasıdır. Ortak ana kapsamda 5.032 ilave satırın çıkarılması ek araştırma kararıdır. Önceki 4.835 belirsiz temel hedefin %29,76'sı kural bazlı pozitifti, bütün duyarlılık kapsamındaki oran %11,62 idi. Dolayısıyla iki deney farklı seçilim ve sınıf oranlarını açıkça raporlar. Nihai takvim taşıma kararı hedef hesabının belirsizlik kontrolünü gevşetmez.

Nihai sözlük dosyası 103 paket içerir. 88 paket kaynakla doğrulanmış olarak işaretli, 15 paket inceleme durumundadır. 44 doğrulanmış dışlama adayının 12’si mesajlaşma, 18’i navigasyon/ulaşım, 14’ü müzik/podcast. [Kayıtlı sözlük](../reports/paper_experiments/target_definition/app_categories_v2.csv)

### Kişiselleştirme ve bölmeler

Gece yarısında yalnız o anda erişilebilir saat durumu kullanılır. Eski katı tanı yalnız doğrulanmış durumu, ilk taşıma tanısı buna ek olarak boşlukta henüz yeni oy bulunmayan durumu kabul ediyordu. 429.513 pencerenin 82.881'inde saat kalite işareti vardı, 128'inde kullanılan farka karşı aktif aday görüldü. Katı koşul 98, ilk taşıma 131 kişiye ulaştı. Önceki 163 kişiden kalan 32'sine yönelik kısmi taramada, aynı farkı yeniden doğrulayan oyların taşınmasına izin vermek 30 kişiyi geri kazandırdı. Bu kısmi tanı nihai kohort hesabı olarak kullanılmadı.

Nihai kişiselleştirme takvimi `confirmed`, `carried` ve `same_candidate` durumlarını kabul eder. `different_candidate` ve `unconfirmed` gece yarısını onaylamaz. Farkın yaşı, son tam doğrulamadan fiziksel sınır anına kadar geçen milisaniyedir. Uzun boşlukta gözlenmemiş değişiklik olabilir. Aynı yerel gece yarısı sonradan tekrarlanırsa önceden belirlenmiş ilk uygun sınır korunur. Takvim durumuna bakmak, ilk metadata farkını doğrulanmış fark saymaz. [Takvim adaptörü](../src/models/causal_dataset_v1.py)

Kişiselleştirme yalnız temel yoğun kullanım hedefinin belirsizlik kontrolünden geçmiş değerlerini kullanır. 1/3/7/14 günlük iç içe geçmiş ve ortak ileri yedi gün korunur. Günde en az 24 geçerli yarım saat, bandın başında Off, ardından gözlenen kapanış ve bilinen bir App işareti aranır. Geçmiş etiketi eğitim kesiminden önce erişilebilir olmalıdır, arşiv geliştirme verisinde son kayıt anına eşit kanıt kabul edilir. General katın eğitim üyelerinin arşivine, Personal-only kişinin en az 12 örnekli ve iki sınıflı geçmişine, Weighted genel havuz ve kişinin en az 12 örnekli geçmişine dayanır. Ortak üretici açık oturum girdisini zaten içerir. Eski yama yeniden uygulanmaz.

Dondurulmuş kat ve iç rol listeleri doğrudan kullanılır. Her katta 176 eğitim, 44 iç doğrulama, 110 dış test üyesi vardır. Aynı tohumla yeniden bölmek kişiler ve pencereler değiştiğinde tarihsel kıyası bozabilir. Tarihsel doğal kapsam, nihai doğal kapsam ve eski/yeni fiziksel kesişim ayrı raporlanır. Fiziksel eşlik, hedefler değişebildiği için aynı gerçek etiketle model karşılaştırıldığını garanti etmez.

Mevcut kural skoru, **girdi** penceresinde 20 dk en uzun parça, altı başlangıç ve gece 300 sn kurallarından sağlananların oranıdır. Pozitif karar için skor sıfırın üstünde olmalıdır. Tarihsel V1 XGBoost üç adaydan konfigürasyon ve eşik seçimini yalnız iç doğrulama F1'iyle yaptı, eşit konfigürasyonda ilk adayı ve eşit F1'li eşiklerde yüksek eşiği seçti. Eşik ızgarası 0,05–0,95, adım 0,05. Seçilen derinlik/ağaç/eşik kat sırasıyla 5/150/0,25, 3/300/0,25, 5/150/0,30 idi. Category_v2 kontrolünde katın ağaç ayarları sabitlendi. Yalnız iç doğrulamada tekrar seçilen eşikler kat sırasıyla 0,30 / 0,30 / 0,25 idi. Nihai eğitimde yeniden konfigürasyon seçimi ve ayarları sabitleyen kontrollü kıyas ayrı protokollerdir. Dış test seçimde kullanılmaz. Tarihsel kişiselleştirme protokolünde aynı katın ağaç ayarları kullanıldı. Weighted için aday oranlar 0,01 / 0,05 / 0,20, seçim ölçüsü iç doğrulama ortalama AP idi. Kollara ait karar eşikleri iç doğrulama F1'iyle seçildi. [Özgün V1 seçim kodu](../src/models/refinement_exploration.py) · [Category_v2 seçim kodu](../src/models/category_target_experiment.py)

## Paket ve yeniden üretim

İlk nedensel paket `data/processed/mpu_causal_v1/`, nihai paket `data/processed/mpu_causal_v1_final/` altında. Nihai manifest sürüm ailesini `mpu_causal_v1`, yayını `final` olarak gösterir. Paket Git kapsamı dışındadır. `windows.csv.gz`, `sessions.csv.gz` ve `category_v2_labels.csv.gz` ortak fiziksel anahtarlara bağlıdır. `experiment_scopes.json` seçicileri, sabit özellik sırasını, rol ve sınıf sayılarını tanımlar. `personalization_rows.csv.gz` geliştirme arşivi, dört geçmiş bandı ve test için seçilen fiziksel anahtarları ve kanıt kesimlerini taşır. Aynı pencere iç içe bantlarda bulunabilir. Ön işleme ve eğitim sırasında yalnız verilen role ait anahtarlar birleştirilir. `initial_source.reverse.patch`, bu yayımdaki üretici ve test dosyalarından ilk nedensel kaynakları, ayrı kopyada geri kurmak için saklanır. İlk paket ve manifestin karmaları nihai manifestte yer alır.

```bash
.venv/bin/python -B -m src.data.build_mpu_causal_v1 --snapshot /tmp/mpu-before.json
.venv/bin/python -B -m src.data.build_mpu_causal_v1 --integrity-before /tmp/mpu-before.json
```

Üretici mevcut çıktı dizininin üzerine yazmaz. Başka bir çıktı yolu için `--output` kullanılabilir. Kişi düzeyi artefaktlar yereldir. [Üretim komutu](../src/data/build_mpu_causal_v1.py) · [Sentetik testler](../tests/test_mpu_causal_v1.py)

## Doğrulanmış nicel sonuçlar

| Ölçüm | Özgün V1, sabit 330 | İlk nedensel, sabit 330 | Nihai, sabit 330 |
|---|---:|---:|---:|
| Ham olay | 31.310.001 | 31.310.001 | 31.310.001 |
| Fiziksel pencere | 429.613 | 429.513 | 429.513 |
| Geçerli heartbeat | 367.982 | 367.982 | 367.982 |
| Kural bazlı hedefli çift | 362.255 | 361.950 | 361.950 |
| Belirsizlik kontrolünden geçmiş temel çift | — | 357.115 | 357.115 |
| Belirsizlik kontrolünden geçmiş ortak çift | — | 356.918 | 356.918 |
| App geçişi, ortak 361.950 çift | 734.514 | 459.635 | 708.024 |

Tüm 342 kişide 31.562.291 ham olay, 31.558.952 temizleme sonrası arşiv olayı, 443.636 fiziksel pencere, 372.349 geçerli pencere ve 366.048 kural bazlı çift var. Özgün V1'in 342 kişilik fiziksel ızgarası 443.781, hedef çifti sayısı 366.362 idi. Nihai 330 kişinin fiziksel ızgarasının tamamı V1 ile eşleşti, 100 tarihsel pencere yalnız V1 ızgarasında kaldı. 361.950 çiftin hem girdi hem hedef aralığı ortak. Kayıt sonunda 305 eski hedef çifti çıkarıldı. Yeni uygunluk hesabında hiçbir kişi eklenmedi veya çıkarılmadı.

Sabit 330 kişide 364.050 Off, 782 çıkarımsal On, 1.475 timeout ve 74 açık son var. İlk üç kapanışın medyan süreleri 63,3 / 878,1 / 112,8 saniye. Tüm arşivde kapanış sayıları 367.104 / 786 / 1.553 / 80. İlk nedensel paketle oturum tablosu ve Category_v2 tablosu eşleşti. App dışındaki altı girdi, temel hedef bileşenleri ve zaman/kalite alanları da ilk paketle eşleşti. Boş Category_v2 dışlama sözlüğü 342 kişinin 443.636 penceresindeki her iki temel hedef biçimini yeniden üretti.

330 kişinin ortak çiftlerinde nihai–özgün V1 girdi farkı, özellik sırasıyla 1.821 / 1.007 / 1.544 / 8.721 / 6.761 / 3.734 / 539 pencere. Nihai App sayacı ilk nedensel ana sayaçtan 113.592 pencere ve 248.389 geçiş farklı. Eski sıralı tanının 708.025 geçişiyle bir fark kaldı. Önceki tanı aynı damgadaki farklı paketleri kaynak satır sırasıyla okuyordu. Nihai yöntem o grubu saymıyor. 8.720 eski tanı penceresiyle 8.721 nihai pencere farkı bu tek pencereye karşılık geliyor. Ham arşivde 4.670 boş hücre ve 13.019 literal `null` vardı.

| V1 → nihai, ortak 361.950 çift | 0→1 | 1→0 |
|---|---:|---:|
| Uzun oturum | 582 | 524 |
| Gece | 327 | 188 |
| Sık başlangıç | 20 | 0 |
| Birleşik | 674 | 553 |

Yalnız takvim etkisi birleşik hedefte 19 / 65, yalnız oturum etkisi 654 / 488 yönlü değişim. Bu etkiler örtüşebilir. İlk nedensel paketten nihai pakete hedef geçişi yoktur. Sabit kohortta 3.665 uzun, 3.770 gece, 0 sık başlangıç ve 4.835 birleşik belirsiz hedef kaldı.

| Sabit 330, dış test pencerelerinin birleşimi | Satır | Temel pozitif / negatif | Category_v2 pozitif / negatif | Kişi-gün |
|---|---:|---:|---:|---:|
| Ana ortak deney | 356.918 | 40.425 / 316.493 | 28.690 / 328.228 | 8.781 |
| Kural bazlı duyarlılık | 361.950 | 42.061 / 319.889 | 30.016 / 331.934 | 8.807 |

Kat başına eğitim, iç doğrulama ve dış test satırı ile iki hedefin pozitif/negatif sayıları `experiment_scopes.json` dosyasında. Ana deneyde kat sırasıyla 188.954 / 48.977 / 118.987, 191.742 / 46.153 / 119.023, 188.066 / 49.944 / 118.908 satır var. Duyarlılıkta karşılıkları 191.505 / 49.781 / 120.664, 194.356 / 46.969 / 120.625 ve 190.607 / 50.682 / 120.661.

Fiziksel pencere başında sabit kohortun 350.511'i doğrulanmış, 61.622'si taşınmış, 13.673'ü aynı adayla yeniden doğrulanıyor, 73'ü farklı aday bekliyor, 3.634'ü henüz doğrulanmamış. Bunlar başlangıç anı sayılarıdır. Önceki 128 farklı aday bulgusu pencerenin herhangi bir anını kapsıyordu. Ana etiketlerin 82.881 saat belirsizliği işareti ve 30 fark değişimi aynı kaldı. Son tam doğrulamaya göre yaş, yaşı bilinen fiziksel başlangıçlarda medyan 49,3 saat ve P95 496,2 saat. Bu ölçü ilk veya son sensör olayıyla aradaki süre değildir.

### Kişiselleştirme kapsamı

Nihai taşıma kuralında iki hedef politikası da 162 zaman-uygun kişi buldu. Belirsizlik kontrolü burada test kapsamını 49.446'dan 48.998 pencereye indirdi. Sadece takvim etkisi değerlendirildiğinde, belirsizlik kontrolünden geçmiş hedeflerde 98 / 131 / 162 kişi ve 30.686 / 40.126 / 48.998 test penceresi elde edildi. 162 kişi tarihsel 163 kişiyle 161 kişide kesişiyor. Bir kişi yalnız yeni, iki kişi yalnız eski kapsamda. Nihai test 1.134 kişi-gün ve 5.538 pozitif pencere içeriyor. Geri kalan 168 kişide 95 eksik açık gün sınırı, 66 yetersiz günlük gözlem ve 7 yetersiz test günü vardı.

| Geçmiş | Eğitim geçmişi satırı | General kişi / test pencere / kişi-gün | Personal-only kişi / test pencere / kişi-gün | Weighted kişi / test pencere / kişi-gün |
|---|---:|---:|---:|---:|
| 1 gün | 5.786 | 162 / 48.998 / 1.134 | 122 / 37.132 / 854 | 159 / 48.071 / 1.113 |
| 3 gün | 19.980 | 162 / 48.998 / 1.134 | 156 / 47.219 / 1.092 | 162 / 48.998 / 1.134 |
| 7 gün | 48.677 | 162 / 48.998 / 1.134 | 161 / 48.679 / 1.127 | 162 / 48.998 / 1.134 |
| 14 gün | 99.447 | 162 / 48.998 / 1.134 | 162 / 48.998 / 1.134 | 162 / 48.998 / 1.134 |

Dört geçmiş süresinde ve üç kolda ortak test 122 kişi, 37.132 pencere ve 854 kişi-gün. Dış testte katlara göre 54 / 59 / 49 zaman-uygun kişi, 39 / 42 / 41 ortak kişi var. İç doğrulamada zaman-uygun sayıları 24 / 22 / 26. General arşivine sabit 176 eğitim üyesinden katlara göre 170 / 168 / 168 kişi satır sağlıyor. Arşiv sınırı, kanıt zamanı ve durum senkronizasyonu nedeniyle satırı olmayan üyeler kat listesinde kalıyor. Kat başına General arşivi 177.576 / 175.736 / 175.600 etiketli satır. Bunlar eğitim yapılmadan ölçülen veri uygunluk sonuçlarıdır.

### Doğrulama ve kalan sınırlar

**Ekran çelişkisinin pencere sınırını aşması.** Açık oturum yokken pencere sonuna yakın aynı milisaniyede gelen `Off` ve `Unlocked` için mevcut durum makinesi olası yeni oturumu sonraki pencereye taşımaz. Denetimdeki sentetik örnekte grup `Unlocked` olarak çözüldüğünde 25 dakika sonra gelen `Off`, sonraki pencerede uzun oturum ve birleşik hedefi 0’dan 1’e çevirdi. Arşivdeki 11 gerçek çelişki grubunun 22 tekil çözümü ana deneyin temel ve Category_v2 birleşik etiketlerini değiştirmedi. Bu tarama grupların tüm ortak çözüm kombinasyonlarını kapsamaz. Olası oturum durumlarının kapanışa kadar sonraki pencerelere taşınması gelecekteki yöntem geliştirmesidir. [Nihai denetim](paper_experiments_final_audit.md#14-bulunan-yeni-sorunlar-ve-önem-dereceleri)

- Sabit 330 kişinin 429.513 fiziksel penceresinde yedi girdi, arşiv hesabı ve ayrı tahmin-anı ön ek hesabında eşleşti. Saat taşıma durumu ve son doğrulama zamanı iki pencere sınırında karşılaştırıldı. Diskten tekrar okunan pakette iki hedefin ortak anahtarları, iki sınıfı ve rol sayılarına eşliği doğrulandı.
- 143 test geçti. Yöntem paketindeki 22 test zaman, oturum, App, hedef kanıtı ve takvim kurallarını içeriyor. ONNX bulunmadığı için iki mevcut mobil dışa aktarma testi atlandı. Gerçek araştırma modeli sonucu üretilmedi.
- İşlem öncesi ve sonrası 8.016 korunan dosyanın SHA-256 değeri eşleşti. İlk nedensel üreticinin üç kaynak dosyası ilk manifestle eşleşti. Ters yama ayrı bir geçici kopyada ilk kaynaklar ve test dosyasını byte düzeyinde geri üretti.
- Kanıt kaynağı arşivdeki olay zamanı. Canlı cihaz teslim gecikmeleri, bağımsız yerel saat doğruluğu ve kullanıcının gerçek yoğun kullanım deneyimi ayrıca doğrulanmadı. Satır ve hedef seçimi etkileri bu veri hazırlama doğrulamasının parçasıdır. Model karşılaştırmaları henüz yapılmadı.
