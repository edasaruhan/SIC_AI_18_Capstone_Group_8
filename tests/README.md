# Testler

Repo kökünde `python -m pytest -q --tb=short` ile Python testleri çalıştırılabilir. Sentetik girdiler ve geçici dosyalar kullanılır. Testler özellik sırasını, olay ve oturum sınırlarını, nedensel önekleri, katılımcı ayrımını, model ön işlemesini, kişiselleştirmeyi ve bootstrap hesabını kapsar. ONNX dışa aktarım testleri ek [mobil dışa aktarım bağımlılıklarını](../requirements-mobile-export.txt) gerektirir.

Android birim testleri ve emülatör kontrollerinin komutları [Android belgelerinde](../android/README.md#kurulum-ve-derleme-adımları) yer alır. Gerçek arşiv üzerinde yapılan ayrı doğrulamalar [nihai denetimde](../documents/paper_experiments_final_audit.md) kayıtlıdır. `fixtures/` küçük ve paylaşılabilir sentetik örneklere ayrılmıştır.
