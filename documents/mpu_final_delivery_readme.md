# Nihai dış test tahminleri — prediction_delivery_final_v1

Yerel araştırma teslimi. Dosyalar UTF-8 CSV biçimindedir. Olasılık metni kayıtlı dış test kaynağından aynen aktarılmıştır. Temel üç dosya kök dizindedir.

| Ana dosya | Tahmin satırı | Katılımcı | Benzersiz fiziksel pencere | Hedef |
| --- | ---: | ---: | ---: | --- |
| `xgboost_final_base_test_predictions.csv` | 356.918 | 330 | 356.918 | Temel yoğun kullanım vekil hedefi |
| `xgboost_final_category_v2_test_predictions.csv` | 356.918 | 330 | 356.918 | Category_v2 alternatif vekil hedefi |
| `xgboost_final_personalization_test_predictions.csv` | 573.085 | 162 | 48.998 | Temel yoğun kullanım vekil hedefi, ileri test haftası |

İlk iki CSV sırasıyla `participant_id,fold,probability,y_true` sütunlarını içerir. İki hedefte de belirsizlik kontrolünden geçmiş aynı girdi–hedef aralıkları kullanılmıştır. Dosyalar aynı zaman dışı sıraya sahiptir. Dosyalardan biri bağımsız sıralanır veya filtrelenirse satır numarası eşliği kaybolur. `complementary/main_window_index.csv` ile özgün teslim sırasında fiziksel eşliği bağlayabilirsiniz. Ana model karar eşikleri `complementary/selected_settings.csv` dosyasında `scope=main`, hedef ve kat ile belirlenir.

Kişiselleştirme CSV'sinin sütunları `participant_id,fold,window_id,model,history_days,probability,y_true,threshold,common_cohort` şeklindedir. `model` General, Personal-only veya Weighted, geçmiş 1, 3, 7 veya 14 gündür. Eşik kat ve model koluna göre iç doğrulamadan gelir. Tarihsel eğitim erişimi kuralları yeni veri sözleşmesiyle uygulanmıştır. Her uygun kol aynı kişinin ileri test haftasını kullanır. General skorları dört sürede aynıdır. Toplam 573.085 kayıt, 48.998 fiziksel pencerenin farklı kol ve sürelerdeki tahminleridir. Eğitilemeyen koşullara satır eklenmez. `common_cohort=1`, dört sürede üç kolu da mevcut 122 kişiyi gösterir. Bu alt kapsam 37.132 pencere ve 854 kişi-gündür. Üç ana dosyada toplam 1.286.921 tahmin kaydı bulunur.

## Duyarlılık ve tamamlayıcı dosyalar

| Dosya | Satır / kişi / fiziksel pencere | Şema ve kapsam |
| --- | --- | --- |
| `operational/xgboost_operational_base_test_predictions.csv` | 361.950 / 330 / 361.950 | `participant_id,fold,window_id,probability,y_true,threshold,prediction,primary`. Kural bazlı hesaplanan temel hedef. |
| `operational/xgboost_operational_category_v2_test_predictions.csv` | 361.950 / 330 / 361.950 | Aynı şema, kural bazlı hesaplanan Category_v2 hedefi. |
| `fixed_main/xgboost_fixed_main_base_test_predictions.csv` | 361.950 / 330 / 361.950 | Aynı şema, sabit ana temel modelinin genişletilmiş kapsam skorları. |
| `fixed_main/xgboost_fixed_main_category_v2_test_predictions.csv` | 361.950 / 330 / 361.950 | Aynı şema, sabit ana Category_v2 modelinin genişletilmiş kapsam skorları. |
| `complementary/historical_xgboost_paired.csv.gz` | 713.836 / 330 / 356.918 | `participant_id,fold,window_id,target,probability,threshold,prediction,y_true_historical,y_true_new`. Tarihsel XGBoost dış test skorları ana kapsamla fiziksel olarak eşlenmiştir. Her pencere için her iki tarihsel hedefin skoru vardır. Sabit tarihsel kararlar korunur. |
| `complementary/main_window_index.csv` | 356.918 / 330 / 356.918 | `row_number,participant_id,fold,window_id`. Her iki ana CSV için 1 tabanlı veri satırı. |
| `complementary/main_rule_based.csv` | 713.836 / 330 / 356.918 | `participant_id,fold,window_id,target,rule_score,prediction,y_true`. Ana kapsamda pencere başına iki hedef kaydı. |
| `complementary/operational_rule_based.csv` | 723.900 / 330 / 361.950 | Aynı şema, kural bazlı kapsamda pencere başına iki hedef kaydı. Sabit ana genişletilmiş koşulda da bu kararlar kullanılır. |
| `complementary/person_day_counts.csv` | 822 kayıt / 330 kişi | `scope,participant_id,fold,n_participant_days`. Kişi ve kapsam başına yerel tahmin günü. Ana 8.781, operasyonel ve sabit ana genişletilmiş 8.807, kişiselleştirme 1.134 kişi-gün. |
| `complementary/personalization_eligibility.csv` | 648 kayıt / 162 kişi / 48.998 pencere | `participant_id,fold,history_days,general_available,personal_only_available,weighted_available,common_cohort,n_test_windows,n_personal_training_rows,personal_only_unavailable_reason,weighted_unavailable_reason`. Kişi ve süreye göre uygunluk ve haftalık paydalar. |
| `complementary/personalization_participant_metrics.csv` | 1.894 kayıt / 162 kişi / 48.998 pencere | `participant_id,fold,history_days,model,common_cohort,f1,tp,tn,fp,fn,ap,fp_per_participant_day,windows,participant_days`. Kol ve süreye göre kişi metrikleri. Boş AP veya F1, tanımsız değerdir. |
| `complementary/selected_settings.csv` | 21 ayar kaydı | `scope,target,model,fold,threshold,ratio,objective,eval_metric,tree_method,n_estimators,max_depth,learning_rate,min_child_weight,subsample,colsample_bytree,reg_lambda,scale_pos_weight,random_state,n_jobs`. Kat bazında kayıtlı XGBoost ayarları. `ratio` Weighted kişisel/genel toplam ağırlık oranıdır. |

`primary=True`, operasyonel satırın ortak ana kapsama da ait olduğunu gösterir. Operasyonel dosyaların eşikleri aynı kapsamın iç doğrulamasındaki seçimlerden gelir. Sabit ana dosyalar ana deneyin eşiklerini ve önceden eğitilmiş modellerini taşır. Ana, operasyonel ve sabit ana tahmin üreticileri, XGBoost’un `float32` skorunu `float64` biçimine genişletip kat eşiğiyle `>=` karşılaştırması yapar. Genel dış testte `float32` ve `float64` karşılaştırma yorumları arasında sıfır karar farkı bulundu. Kişiselleştirme üreticisi de skoru `float64` biçimine genişletir ve pandas `score.ge(threshold)` ile satırın donmuş kol eşiğini uygular. Nihai paketin özgün doğrulayıcısı bazı yeniden hesaplamalarda skorları `float32` biçimine çevirir. Bu iki karşılaştırma kişiselleştirmenin 573.085 kayıtlı dış test skorunda da aynı kararı verdi. CSV olasılık metinleri ve kayıtlı kararlar korunur. Sabit kuralda sağlanan üç koşuldan en az biri kararı 1 yapar. Koşullar girdi penceresinde en az 1.200 saniye kesintisiz kullanım, en az altı başlangıç veya yerel 00.00–05.00'te en az 300 saniye ekran kullanımıdır. `rule_score` sağlanan koşulların oranıdır. AP için kullanılır ve kalibre edilmiş olasılığı temsil etmez.

## Toplu sonuçlar ve yeniden hesaplama

| Dosya | Şema ve anlam |
| --- | --- |
| `results/natural_scope_metrics.csv` | `scope,target,model,f1,ap,fp_per_participant_day,participants,windows,participant_days,positive,negative`. 11 doğal koşul. Üç eşit kat ortalaması ve kapsam toplamları. |
| `results/fold_metrics.csv` | `scope,fold,target,model,participants,positive,negative,f1,tp,tn,fp,fn,ap,fp_per_participant_day,windows,participant_days`. Ana, operasyonel, sabit ana genişletilmiş ve tarihsel kat sonuçları. |
| `results/participant_bootstrap_intervals.csv` | `scope,contrast,condition,metric,difference,ci_low,ci_high,undefined_draws,participants,windows`. 12 eşlenik karşılaştırma × 3 metrik. |
| `results/bootstrap_draws.csv.gz` | 10.000 toplu tekrar. Genel sütunlar `scope|contrast|condition|metric` biçiminde. Son sütun 14 günlük birincil kişiselleştirme AP farkı. Satırlar herhangi bir katılımcıyı temsil etmez. |
| `results/historical_physical_comparisons.csv` | `scope,version,target,model` ve kaynak metrik/kapsam sütunları. Kendi ve ortak yeni etiketleriyle eski-yeni fiziksel kıyas. |
| `results/historical_label_transitions.csv` | `comparison,component,jointly_observed,unresolved,old_positive,new_positive,zero_to_zero,zero_to_one,one_to_zero,one_to_one`. Fiziksel eşikte etiket geçişleri. |
| `results/operational_scope_metrics.csv` | `scope,version,target,model` ve kaynak metrik/kapsam sütunları. Doğal, ortak, genişletilmiş ve eklenen pencere sonuçları ayrı değerlerdir. |
| `results/operational_scope_differences.csv` | `comparison,target,model,delta_f1,delta_ap,delta_fp_per_participant_day`. Önceki protokolün A/B/C kıyasları. |
| `results/operational_category_transitions.csv` | `component,jointly_observed,unresolved,old_positive,new_positive,zero_to_zero,zero_to_one,one_to_zero,one_to_one`. Temel → Category_v2 geçişleri. |
| `results/operational_added_windows.csv` | `version,target,model`, metrik/kapsam, pozitif/negatif ve skor dağılımı sütunları. Eklenen 5.032 pencere. |
| `results/operational_exclusion_reasons.csv` | `reason,rows,people,base_positive,category_positive`. Eklenen satırların neden ve etiket dağılımı. |
| `results/personalization_metrics.csv` | `scope,days,arm,aggregation,fold`, metrik, tanımlı kişi sayıları ve kapsam sütunları. Katılımcı, eşit kat ve havuzlanmış özetler ayrıdır. |
| `results/personalization_contrasts.csv` | `scope,contrast,difference,paired_participants,paired_by_fold,ci95,undefined_draws`. Kaydedilmiş eşli kişiselleştirme farkları. |
| `results/personalization_historical_natural.csv` | `edition,days,arm,participants,ap,f1,false_alarms_per_day,precision,recall`. Ayrı doğal tarihsel ve nihai kohortlar. |
| `results/personalization_historical_physical.csv` | `days,arm,people,physical_windows,identical_targets`, tanımlı kişi sayıları ve `new_minus_old_*` metrikleri. 121 kişi üzerindeki fiziksel eşlik. |
| `results/personalization_general_weighted_curve.csv` | Kişiselleştirme metrik tablosuyla aynı şema. Dört geçmiş süresinde de General ve Weighted bulunan ortak kohort. |
| `bootstrap_protocol.md` | Örnekleme, kapsam, metrik ve tanımsız değer kuralları. |
| `verification.json` ve `SHA256SUMS` | Kaynak ve teslim bütünlük kayıtları. `verification.json` özgün denetim makbuzudur. `documentation_integrity.json` sonraki README güncellemesinin ayrı bütünlük kaydıdır. Güncel `SHA256SUMS`, kendi karması hariç tüm teslim dosyalarını içerir. `shasum -a 256 -c SHA256SUMS` ile doğrulanabilir. |

Toplu metrik tablolarındaki F1, AP, precision, recall ve FP/gün değerleri belirtilen toplulaştırmayı takip eder. Kaynak `mean_metrics.csv` kopyalarında metriklerle birlikte görülen sayı sütunları kat ortalamasıdır. Toplam kapsam için `natural_scope_metrics.csv` veya kat toplamlarını kullanın. F1 = 2TP/(2TP+FP+FN). AP'yi bağlı skorları birlikte alan ağırlıklı precision–recall basamaklarıyla hesaplayın. Her dış katın tüm pencereleriyle metrikleri ayrı hesaplayıp üç değerin aritmetik ortalamasını alın. Kat FP sayısını ilgili kapsamın kişi-gün toplamına bölün. Bu gün tahmin anının nedensel yerel tarihidir ve en az bir değerlendirilen pencere gerektirir. Tarihsel doğal özet tarihsel gün hesabını kullanır. Eski-yeni ortak tablolarda ortak nedensel payda kullanılmıştır.

Tarihsel–nihai XGBoost bootstrap kıyası için eşlenik tarihsel dosyayı ana tahminle `window_id`, hedef, kişi ve kat üzerinden bağlayın. İki tarafa da `y_true_new` ve ana kişi-gün paydasını uygulayın. Kendi etiket kıyası için tarihsel koşulun `y_true_historical` sütununu kullanın.

Kişiselleştirmede önce kişi bazında hesaplayıp kişileri eşit ağırlıkla ortalayın. Pozitif hedefi olmayan kişinin AP ve recall değeri boş kalır. Precision için pozitif karar, F1 için sıfırdan büyük formül paydası gereklidir. Bu kişiler diğer hesaplanabilen metriklere ve kapsam sayımlarına dahildir. Dört sürede üç kol için `common_cohort=1` kullanın. N'ye özgü üç kol veya General–Weighted ikilisi için uygunluk bayraklarını kullanın. Bootstrap'te bir kişinin bütün pencereleri, gün katkısı ve eşlenik koşulları birlikte örneklenir. Genel metrikler önce kat içinde, kişiselleştirme birincil AP farkı önce kişi içinde hesaplanır. Tohum, çekim sırası, 10.000 tekrar ve yüzdelik hesapları için `bootstrap_protocol.md` dosyasına bakın.

### Toplu CSV şemaları

Bu tablolardaki satırlar toplulaştırılmış sonuç, fark veya kategori sayımıdır. Tahmin CSV'lerine yeni satır eklemezler. Pencere, kişi veya gün sütunları varsa ilgili satırın paydasını gösterir.

| Sonuç dosyası | Özet satırı | CSV sütunları |
| --- | ---: | --- |
| `fold_metrics.csv` | 45 | `scope`, `fold`, `target`, `model`, `participants`, `positive`, `negative`, `f1`, `tp`, `tn`, `fp`, `fn`, `ap`, `fp_per_participant_day`, `windows`, `participant_days` |
| `historical_label_transitions.csv` | 12 | `comparison`, `component`, `jointly_observed`, `unresolved`, `old_positive`, `new_positive`, `zero_to_zero`, `zero_to_one`, `one_to_zero`, `one_to_one` |
| `historical_physical_comparisons.csv` | 12 | `scope`, `version`, `target`, `model`, `f1`, `ap`, `precision`, `recall`, `accuracy`, `tp`, `tn`, `fp`, `fn`, `positive_rate`, `predicted_positive_rate`, `participants`, `windows`, `participant_days`, `fp_per_participant_day` |
| `natural_scope_metrics.csv` | 11 | `scope`, `target`, `model`, `f1`, `ap`, `fp_per_participant_day`, `participants`, `windows`, `participant_days`, `positive`, `negative` |
| `operational_added_windows.csv` | 8 | `version`, `target`, `model`, `f1`, `ap`, `precision`, `recall`, `accuracy`, `tp`, `tn`, `fp`, `fn`, `positive_rate`, `predicted_positive_rate`, `participants`, `windows`, `participant_days`, `fp_per_participant_day`, `positive_labels`, `negative_labels`, `score_mean`, `score_p10`, `score_median`, `score_p90` |
| `operational_category_transitions.csv` | 4 | `component`, `jointly_observed`, `unresolved`, `old_positive`, `new_positive`, `zero_to_zero`, `zero_to_one`, `one_to_zero`, `one_to_one` |
| `operational_exclusion_reasons.csv` | 3 | `reason`, `rows`, `people`, `base_positive`, `category_positive` |
| `operational_scope_differences.csv` | 16 | `comparison`, `target`, `model`, `delta_f1`, `delta_ap`, `delta_fp_per_participant_day` |
| `operational_scope_metrics.csv` | 28 | `scope`, `version`, `target`, `model`, `f1`, `ap`, `precision`, `recall`, `accuracy`, `tp`, `tn`, `fp`, `fn`, `positive_rate`, `predicted_positive_rate`, `participants`, `windows`, `participant_days`, `fp_per_participant_day` |
| `participant_bootstrap_intervals.csv` | 36 | `scope`, `contrast`, `condition`, `metric`, `difference`, `ci_low`, `ci_high`, `undefined_draws`, `participants`, `windows` |
| `personalization_contrasts.csv` | 217 | `scope`, `contrast`, `difference`, `paired_participants`, `paired_by_fold`, `ci95`, `undefined_draws` |
| `personalization_general_weighted_curve.csv` | 72 | `scope`, `days`, `arm`, `aggregation`, `fold`, `participants`, `ap`, `f1`, `precision`, `recall`, `false_alarms_per_day`, `defined_ap`, `defined_f1`, `defined_precision`, `defined_recall`, `defined_false_alarms_per_day`, `rows`, `participant_days`, `positive_rows`, `tn`, `fp`, `fn`, `tp`, `single_class_test` |
| `personalization_historical_natural.csv` | 24 | `edition`, `days`, `arm`, `participants`, `ap`, `f1`, `false_alarms_per_day`, `precision`, `recall` |
| `personalization_historical_physical.csv` | 12 | `days`, `arm`, `people`, `physical_windows`, `identical_targets`, `defined_ap`, `defined_f1`, `defined_precision`, `defined_recall`, `defined_false_alarms_per_day`, `new_minus_old_ap`, `new_minus_old_f1`, `new_minus_old_precision`, `new_minus_old_recall`, `new_minus_old_false_alarms_per_day` |
| `personalization_metrics.csv` | 396 | `scope`, `days`, `arm`, `aggregation`, `fold`, `participants`, `ap`, `f1`, `precision`, `recall`, `false_alarms_per_day`, `defined_ap`, `defined_f1`, `defined_precision`, `defined_recall`, `defined_false_alarms_per_day`, `rows`, `participant_days`, `positive_rows`, `tn`, `fp`, `fn`, `tp`, `single_class_test` |

## Kimlikler ve sınırlılıklar

Yerel teknik doğrulama tamamlandı. Satır düzeyi dış paylaşım yetkisi mevcut belgelerle doğrulanmadı. Tarihsel bir rapordaki kaynak katılımcı kodlarının görünürlüğü ayrıca değerlendirme bekliyor.

Katılımcı takma kimlikleri önceki yerel teslimle aynı anahtar ve HMAC alanıyla türetilmiştir. Nihai pencere kimlikleri ayrı HMAC alanında kişi ile fiziksel girdi–hedef aralığını eşler. Tarihsel teslimin pencere kimlikleri farklıdır. Nihai dosyalar arasında kişi ve fiziksel aralık değişmediğinde opak pencere kimliği aynıdır. Pencere sırası kronolojik değildir. Takma kimlik kullanımı tek başına tam anonimliği garanti etmez. Özgün kimlik, zaman damgası, özellik vektörü ve anahtar paket kapsamı dışındadır.

Belirsizlik kontrolünden geçmiş etiket, tanımlı kurallar altında değeri değişmeyen bir davranış vekilidir. Kural bazlı operasyonel hedefler gözlenen saat veya kapanış belirsizliği taşıyabilir. AP sınıf yaygınlığından etkilenir. Yanlış pozitif pencereler cihaz bildirimi veya müdahale başarısı ölçümü değildir. Katlar tekrar kullanılmıştır. Cihaz saati ve gerçek olay varış zamanları bağımsız doğrulanmamıştır.
