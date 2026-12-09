# Nihai araştırma sonuçları için katılımcı bootstrap protokolü

8 Aralık 2026. Bu protokol tamamlanmış deneylerin yeni güven aralıkları hesaplanmadan önce kaydedildi. Genel model aralıkları tamamlayıcı ve keşifseldir. Birincil kişiselleştirme karşılaştırması önceki protokolden aynen alındı.

## Karşılaştırmalar

| Kapsam | Fark yönü | Etiket |
| --- | --- | --- |
| Nihai ana, 356.918 ortak fiziksel çift | XGBoost − sabit kural, her iki hedef için | İlgili belirsizlik kontrolünden geçmiş hedef |
| Kural bazlı hedef duyarlılığı, 361.950 ortak fiziksel çift | XGBoost − sabit kural, her iki hedef için | İlgili kural bazlı hesaplanan hedef |
| Her iki doğal kapsam, ayrı ayrı | Category_v2 − temel, her iki model için | Her koşulun kendi hedefi |
| Ana fiziksel kapsam | Duyarlılık XGBoost − ana XGBoost, her iki hedef için | Kapsamda birebir eşleşen nihai hedef |
| Tarihsel–nihai fiziksel kesişim | Nihai XGBoost − tarihsel XGBoost, her iki hedef için | İki skorlama koşulunda aynı yeni hedef ve aynı nedensel gün paydası |

Her karşılaştırma F1, AP ve FP/katılımcı-gün farklarını kapsar. Kayıtlı dış test skorları, önceden dondurulmuş kararlar ve eşikler kullanılır. Doğal kapsam, ortak fiziksel kapsam ve ortak yeni etiket tabloları birbirinden ayrı raporlanır. Sabit ana modellerin genişletilmiş değerlendirmesi mevcut ayrı tanısal koşuldur.

## Örnekleme ve metrikler

Katları 1, 2, 3 sırasıyla, kişileri her katta teslimdeki takma kimliğe göre artan sırada al. NumPy `default_rng(42)` ile her katta kişi sayısı kadar yerine koyarak çekim yap. Her katta `rng.integers(n, size=(10000, n))` çağır. Her tekrarda kişinin tüm pencerelerini ve değerlendirilen yerel gün sayısını çekilme çokluğuyla ağırlıklandır. Eşlenik koşullarda aynı çekimleri kullan. Genel koşulların tamamı aynı dış kat üyelerini içerir.

Her tekrarda F1 ve AP'yi kat içindeki ağırlıklı pencerelerden, FP/gün'ü ağırlıklı FP toplamı ile ağırlıklı kişi-gün toplamından hesapla. Eşit skorlu satırlar AP'de tek eşik grubu oluşturur. Üç katın eşit ağırlıklı ortalamasını al, sonra koşulların farkını hesapla. F1 paydası sıfırsa F1 sıfırdır. Pozitif hedef hiç yoksa AP, gün yoksa FP/gün tanımsızdır. Üç katından biri tanımsızsa tekrar o metrikte eksik sayılır, iki uç hesaplanırken çıkarılır ve sayısı raporlanır. Nokta tahmini her kişiye bir ağırlık verilerek hesaplanır. İki uç, tanımlı eşlenik fark dağılımının %2,5 ve %97,5 yüzdelikleridir.

Kişiselleştirmede önceden belirlenmiş birincil 14 günlük Weighted − General, üç kollu dört süre ortak kohortundaki kişi AP farklarının ortalamasıdır. Aynı kişinin haftası ve bütün kolları birlikte örneklenir. Kat tabakaları ve deneydeki sabit kişi sırası korunur. Deneyin tohum, tekrar, yüzdelik ve tanımsız AP kuralları kullanılır. Yeniden üretilen toplu çekim farkları, kişi sırasının gizliliğini koruyarak yayımlanan aralığın uçlarını tekrar hesaplamaya yeterlidir. Takma kimlik sırasıyla yeniden çekim aralığın Monte Carlo uçlarını az miktarda değiştirebilir.

Aralıklar sabit eğitilmiş modeller, bölmeler ve seçimler altındaki katılımcı değişkenliğini ölçer. Yeniden eğitim ve model seçimi değişkenliğini kapsamaz. Ek karşılaştırmalara çoklu sınama düzeltmesi uygulanmaz. Bu aralıklarla yeni bir birincil hipotez belirlenmez. [Ana deney](mpu_causal_v1_main_experiment.md) · [Duyarlılık](mpu_causal_v1_operational_sensitivity.md) · [Kişiselleştirme](mpu_causal_v1_personalization.md)
