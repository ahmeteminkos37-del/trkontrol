# trkontrol

Türkçe metinlerde yazım hatalarını, çevirilerde eksik anahtarları ve değişen yer tutucuları bulun. Windows uygulaması yerel çalışır. Temel denetim için hesap veya API anahtarı gerekmez.

**[Windows için indir · v0.7.0](https://github.com/ahmeteminkos37-del/trkontrol/releases/download/v0.7.0/trkontrol-0.7.0.exe)**  ·  [Sürüm ve SHA-256](https://github.com/ahmeteminkos37-del/trkontrol/releases/tag/v0.7.0)  ·  [Test notları](INCELEME.md)  ·  [MIT](LICENSE)

| Amaç | Kullanım |
| --- | --- |
| Bir metni gözden geçirmek | Metin ve Gemini → Yerel denetle |
| Word, PDF veya TXT belgelerini taramak | Dosya veya Klasör |
| Markdown, JSON, YAML ve PO çevirilerini karşılaştırmak | `trkontrol en/ tr/ --karsilastir` |
| Bir GitHub projesinde değişiklikleri denetlemek | [Örnek iş akışı](ornek-workflow.yml) |

## Windows için hızlı başlangıç

1. trkontrol-0.7.0.exe dosyasını açın. Kurulum gerekmez.
2. Toplu ve çevrimdışı tarama için Klasör düğmesini kullanın. Tek dosya için Dosya düğmesini seçin. Derin yazım denetimi için Hızlı tarama seçimini kaldırıp Denetle düğmesine basın.
3. Metin ve Gemini penceresinde Türkçe metni alt kutuya yapıştırın veya Belge aç ile içeri aktarın. Yerel denetle hızlı kuralları çalıştırır.
4. Çevrimiçi inceleme isterseniz [Google AI Studio](https://aistudio.google.com/apikey) anahtarınızı yalnızca uygulamadaki maskeli alana girin. Tek model Gemini 3.8 Flash’tır. Anahtar uygulama tarafından dosyaya kaydedilmez.
5. Anlatım, Resmî yazışma, Akademik ya da Çeviri seçin. Çeviri modunda üst kutuya özgün metni de girin. Bir onay en fazla bir istek gönderir. İki kutunun toplam sınırı 12.000 karakterdir. Bir seferde en fazla 15 öneri işlenir. Otomatik tekrar yapılmaz. API projenize bağlı olarak ücret doğabilir. Ücretsiz katmanda veriler ürün geliştirmede kullanılabilir. Gizli verileri göndermeyin.
6. Önce ve Sonra sütunlarında öneriyi seçin. Renkli vurguyu inceleyip uygulayın. Geri al, Kopyala ve Farklı kaydet düğmeleriyle düzenlemeyi tamamlayın. Pencereyi kapatmadan önce metni kaydedin.

Masaüstü ayrıca .txt, .docx ve metin katmanı bulunan .pdf dosyalarını tarar. DOCX gövde paragrafları ve ana tablolar alınır. PDF'de sütun sırası değişebilir, görsel sayfalar okunmaz. OCR, eski .doc biçimi ve özgün sayfa düzenini yeniden üretme desteklenmez. Dışa aktarma yeni bir düz metin veya sade Word belgesi oluşturur. AI önerileri yalnızca hedefte tek kez bulunan ve korunmuş alanlarla kesişmeyen ifadeler için gösterilir.

## Kaynaktan kurulum

ZIP’i açın ve pyproject.toml bulunan klasörde PowerShell çalıştırın. Python 3.13 ile denenmiştir. Kurulum sırasında internet gerekir. Sanal ortamı tarayacağınız klasörün dışında tutun.

    python -m venv ../trkontrol-env
    ../trkontrol-env/Scripts/python -m pip install .
    ../trkontrol-env/Scripts/trkontrol --version
    ../trkontrol-env/Scripts/trkontrol README.md --hizli

Linux ve macOS üzerinde Scripts yerine bin kullanın. Aşağıdaki örneklerde trkontrol komutunun sanal ortamda çalıştırıldığı varsayılır.

## Masaüstü uygulaması

Kurulumdan sonra Windows PowerShell üzerinden başlatın.

    ../trkontrol-env/Scripts/trkontrol-gui.exe

Alternatif olarak Tk desteği olan kurulu Python ortamında `python -m trkontrol.gui` çalıştırın. Dosya veya klasör seçtiğinizde tarama başlar. Zemberek için hızlı taramayı kapatıp Denetle düğmesine basın. Bir bulguya tıklayarak kaynak satırı inceleyin. Yazım düzeltmeleri tek tek onaylanır. Karşılaştırma, Git ve isteğe bağlı dış servisler komut satırındadır.

## Denetim

    trkontrol docs/
    trkontrol docs/ --hizli
    trkontrol docs/ --duzelt
    trkontrol docs/ --temel-yaz temel.txt
    trkontrol docs/ --temel temel.txt --basarisiz hata
    trkontrol en/ tr/ --karsilastir
    trkontrol en/ tr/ --guncellik

Örneğin “Herşey orjinal” için “Her şey orijinal” önerilir. Önce salt okunur denetim yapın. --duzelt kural listesindeki eşleşmeleri doğrudan değiştirir. Öneri ve terimleri değiştirmez. Çıktı düzeltme öncesini gösterir. Değişiklikleri Git ile inceleyin ve denetimi tekrarlayın.

--hizli Zemberek analizini atlar. --temel aynı dosyada aynı sözcük ve kuralın yeni tekrarlarını da gizleyebilir. --temel-yaz için ayrı bir metin dosyası kullanın, mevcut içeriği değiştirir. --guncellik iki klasör ve tam Git geçmişi gerektirir. Tarih farkı çevirinin eskidiğini kesin olarak göstermez.

Ayarlar için trkontrol.toml.ornek dosyasını trkontrol.toml olarak kopyalayın. Yazım, olası yazım, dilbilgisi ve terim önem seviyeleri ayarlanabilir. Karşılaştırma kendi seviyelerini kullanır. Bir satırdaki trkontrol: yoksay ifadesi o satırı ve ardından gelen satırı susturur.

Çıkış kodu 0 normal tamamlanmayı, 1 belirtilen --basarisiz eşiğine ulaşılmasını, 2 kullanım veya okuma hatasını gösterir. Varsayılan olarak bulgular komutu başarısız kılmaz.

## İsteğe bağlı dış servisler

Komut satırında --ai, GEMINI_API_KEY ortam değişkenini kullanır. Dosyayı parçalar halinde Google’a gönderir. Birden çok istek yapabilir. Onay, düzeltme öncesinde sorulur. Gizli belgelerde kullanmayın.

--github işaretleme üretir. --pr uygun GitHub olayında satırları öneri yorumu olarak yayımlar. Örnek iş akışını .github/workflows/trkontrol.yml olarak kaydedin. Action yorumları varsayılan olarak kapalıdır. Etkinleştirmek için yorum girdisini "true" yapın ve pull-requests yazma izni verin. Yorum başarısız olsa da yerel bulgular gösterilebilir.

## Sınırlar ve testler

Zemberek taraması küçük harfle yazılmış 4–48 harfli adaylara odaklanır. Sık tekrarlanan hatalar kaçabilir. Karmaşık Markdown, YAML etiketleri ve özel şablonlarda yanlış eşleşme olabilir. PO kontrolü dosyanın kendi kaynak ve hedef alanlarını karşılaştırır. Aracı tam bir dil bilgisi veya biçim doğrulayıcısı olarak kullanmayın.

    python -m unittest -v

Ölçüm sonuçları ve sınırlar için INCELEME.md dosyasını okuyun. Ölçüm betiği olcum/olc.py içindedir.
## Windows için tek dosya

Hazır trkontrol-0.7.0.exe dosyasına çift tıklayın. Python veya API anahtarı gerekmez. İlk açılışta paket geçici dizine çıkarılır. Hızlı tarama varsayılandır. Zemberek için kutuyu kaldırıp Denetle düğmesine basın. Dosyayı değiştirmeden önce öneriyi inceleyin.

Kendi paketinizi üretmek için Windows üzerinde Python 3.13 sanal ortamını etkinleştirin. Kaynak dizininde aşağıdaki komutları çalıştırın.

    python -m pip install . pyinstaller
    .\windows.ps1

Paket dist klasörüne yazılır. Betik ayrıca yazılabilir çalışma dizininde oz-test.log oluşturur. Test arayüzü görünmeden açar ve örnek Türkçe metni tam taramadan geçirir. Dağıtım için kod imzası eklenmemiştir.
