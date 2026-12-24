# NOTLAR: Ne denedim, ne yanlış gitti, nasıl düzelttim

Projeyi hazırlarken yapay zekâ aracından yardım aldım. Aşağıdakiler kodu kendi bilgisayarımda çalıştırırken yaşadıklarım.

## 23 Aralık 2026

**1. Terminal yanlış klasördeydi.** `pip install -r requirements.txt` komutu "No such file or directory" hatası verdi. PowerShell kullanıcı klasörümde açılmıştı, proje dosyaları ise başka yerdeydi. İlk denemede İndirilenler klasörüne geçtim ama yine olmadı, çünkü orada `proje.py` dosyasının tek başına duran bir kopyası vardı. Zip'ten çıkan asıl proje klasörüne geçince sorun çözüldü.

**2. Kütüphaneler kurulu değildi.** `python proje.py` komutu "No module named 'matplotlib'" hatası verdi. Doğru klasörde `requirements.txt` ile kurulum yapınca düzeldi.

**3. Önce anahtarsız çalıştırdım.** Yalnızca kendi modelim çalıştı ve %80 doğruluk verdi. Kod, Gemini anahtarı bulamadığını söyleyip o kısmı atladı. Böylece kurulumun doğru olduğunu gördüm.

**4. Gemini modeli 404 hatası verdi.** Kodda `gemini-2.5-flash-lite` yazıyordu. Hata mesajı bu modelin yeni kullanıcılara kapalı olduğunu söylüyordu ve `gemini-3.5-flash-lite` modelini öneriyordu. Model adını değiştirdim. Maliyet yanlış çıkmasın diye fiyatı da güncelledim (1 milyon token için girdi 0,30 $, çıktı 2,50 $). Bu hata, hazır servis kullanınca kodun servis sağlayıcının kararlarına bağlı kaldığını gösterdi.

**5. Sonuçlar.** Gemini %92, kendi modelim %80, hibrit %90 doğruluk verdi. Gemini'nin 5 isteği aynı sayıda yorum içerdiği hâlde 1,22 ile 4,13 saniye arasında sürdü. Yani gecikme sabit değil.

**6. Anahtarı repoya koymamak.** API anahtarım `.env` dosyasında. Yüklemeden önce `git ls-files` ile listeye baktım, `.env` listede yoktu.

## 24 Aralık 2026

**7. Daha az eğitim verisiyle denedim.** `EGITIM_BOYUTU` değerini 2000'den 200'e düşürüp kodu tekrar çalıştırdım.

| | 2000 eğitim yorumu | 200 eğitim yorumu |
|---|---|---|
| Kendi modelimin doğruluğu | %80 | %78 |
| Gemini'nin doğruluğu | %92 | %92 |
| Hibritte Gemini'ye giden yorum | 20 | 40 |
| Hibritin doğruluğu | %90 | %92 |
| Hibritin 1 milyon yorum maliyeti (tahmini) | 30,87 $ | 61,74 $ |

- Kendi modelimin doğruluğu yalnızca bir yorum düştü. Test 50 yorum olduğu için bu fark tek başına bir şey kanıtlamaz.
- Asıl değişiklik güvende oldu. Az veriyle eğitilen model daha kararsız kaldı ve Gemini'ye giden yorum sayısı iki katına çıktı. Hibritin maliyeti de iki katına çıktı.
- Gemini'nin sonucu değişmedi, çünkü Gemini benim eğitim verimi kullanmıyor. Cevapları da önbellekten okundu.

Denemeden sonra değeri 2000'e geri aldım. README, rapor ve `outputs/` klasöründeki sonuçlar 2000 yorumla alınan sonuçlardır.
