# 0.4.0 inceleme notları

| Önceki sorun | Yapılan değişiklik |
| --- | --- |
| Tek satırlı JSON nesnesi değişken sanılabiliyordu | Maskeleme her değer için ayrı yapılır |
| UTF-8 BOM ve büyük harfler | Konum kayması hesaba katılır, tümü büyük yazım korunur |
| Yazma sırasında dosyanın kesilmesi veya güncel içeriğin ezilmesi | Aynı dizinde geçici dosya, yeniden okuma ve atomik değiştirme |
| Her düzeltmede metnin yeniden kopyalanması | Parçalar tek seferde birleştirilir |
| Örtüşen tarama yolları | Dosyalar tekilleştirilir |
| Bozuk YAML veya hatalı ayarlar | Kontrollü hata ve çıkış kodu 2 |
| Eksik Markdown değişkenleri, yinelenen bağlantılar ve veri türü farkları | Karşılaştırma kapsamı genişletildi |
| Python 3.13 ve ANTLR 4.8 uyumsuzluğu | Zemberek yüklenirken geçici uyumluluk desteği |
| AI önerisinin korunan alana uygulanması | Metin aralığı, yanıt biçimi ve kullanıcı onayı denetlenir |

## 0.5.0 değişiklikleri

- Tk masaüstü arayüzü arka planda tarar. Dosya değişiklikleri tek tek onaylanır.
- Soru ekleri, bağlaçlar ve sözcük tekrarları için sınırlı bağlam kuralları eklendi. Bunlar otomatik uygulanmaz. Örneğin “Geldinmi” için “Geldin mi” önerilir.
- Yapılandırılmış verilerde anahtarlar ve dizi konumları ayrı saklanır. YAML çapa adları korunur, çok belgeli dosyalar karşılaştırılır ve döngüsel başvurular karşılaştırmada reddedilir.
- GitHub yorumları isteğe bağlıdır. Gönderim hataları raporlanır.
- Windows Python 3.13.17 üzerinde 34 test geçti. Arayüz testi gizli bir pencerede tarama, seçim, onay ve yeniden denetimi kapsar.

## Ölçüm

GitHub reactjs/tr.react.dev, 18584643b6aa739ef26bdc4efa01971e7fb79eae sürümü, src/content altında 238 Markdown dosyası. Aynı sürümde python olcum/olc.py <src/content> komutuyla tekrarlanabilir. Seçim ve bozma tohumları 7 ve 1.

40 referans dosyasında boşlukla ayrılan 60.011 birime 80 yapay hata eklendi. Konum ve sözcük birlikte kontrol edildi. 70 hata bulundu (%87,5), 66 özgün sözcük doğru önerildi (%82,5). Eklenen hatalar dışında 44 bulgu var. Bunların tamamı yanlış alarm sayılamaz.

Ayrı bir özgün metin taramasında aynı belgeler tohum 7 ile karıştırıldı. En az 100 olası yazım bulgusuna ulaşılınca tamamlanan son dosya dahil havuzdan 50 kayıt seçildi. Bu tarama geliştirme sırasında yapıldı. 37 kayıt muhtemel hata, 13 kayıt teknik terim veya belirsiz olarak değerlendirildi. Etiketler olcum/ornek.csv içindedir. Değerlendirme yapay zekâya aittir. Hata olduğu düşünülen her kaydın önerisi doğru değildir. Örneğin “solt” için “salt” önerilmiş, bağlamda “sol” gerekiyor. Tek proje ve tekrarlı örnekler nedeniyle genelleme yapılamaz. Eski örneklerin kimlikleri sağlanmadığından eski oranlarla doğrudan kıyaslanamaz. Dil bilgisi doğruluğu bu ölçümün dışında kalır.

## Kalan riskler

- Otomatik değişim dosya başına yapılır. Toplu geri alma yoktur. Son okuma ve değiştirme arasında eşzamanlı yazma ihtimali tamamen ortadan kalkmaz.
- Temel kayıtları satır bağımsızdır. Aynı hatanın yeni örneklerini gizleyebilir.
- AI ve PR davranışı taklit yanıtlarla sınandı. Gerçek servis, GitHub izinleri ve iş akışı yayından önce ayrıca doğrulanmalı.
- ANTLR uyumluluğu geçici bir çözümdür. Zemberek bağımlılığının güncellenmesi izlenmeli.
- Kaynak MIT lisansı korundu. Telif satırında yalnızca yıl var. Yayından önce hak sahibinin adı ve dağıtım yetkisi doğrulanmalı.
## 0.6.0 • Windows ve dil denetimi

Windows 64 bit tek dosya paketi oluşturuldu. Paket içinden Tk arayüzü ve Zemberek yüklenerek bir sözcük ve bir soru eki düzeltmesi doğrulandı. Windows üzerinde 37 test geçti. Ayrı bir temiz makinede test yapılmadı.

Soru ekleri için son ünlüye göre çekim ve ayrı yazım, sayılardan sonra çoğul kullanımı, bağlaç ve kalıp denetimleri eklendi. Kapsam seçilmiş sözcükler ve kalıplarla sınırlıdır. E-posta ve yol maskelemesi genişletildi.

0.5.0 değerlendirmesinde kullanılan 50 bulgu sözcük düzeyinde tekrar tarandı. 37 olası hata yine işaretlendi. 13 teknik veya belirsiz bulgunun 10 tanesi artık işaretlenmedi. Bu örnekler filtrelerin hazırlanmasında kullanıldığı için sonuç bağımsız doğruluk ölçümü değildir. Sözcük istisnaları diğer alanlarda gerçek hataları gizleyebilir.

## 0.7.0

Windows üzerinde 42 yerel test geçti. Word paragrafları ve tabloları, metin tabanlı PDF, düzenleyici ve karışık klasör taraması denendi. Gemini için örnek yanıtlar ve yerel HTTP sunucusu kullanıldı. Canlı Gemini kalitesi bu ölçümlere dahil değildir. Windows çalıştırılabilir dosyası imzasızdır.
