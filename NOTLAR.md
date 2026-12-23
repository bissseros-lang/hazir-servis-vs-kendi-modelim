# NOTLAR: Ne denedim, ne yanlış gitti, nasıl düzelttim

Projeyi hazırlarken yapay zekâ aracından yardım aldım. Aşağıdakiler kodu kendi bilgisayarımda çalıştırırken yaşadıklarım.

## 23 Aralık 2026

**1. Terminal yanlış klasördeydi.** `pip install -r requirements.txt` komutu "No such file or directory" hatası verdi. PowerShell kullanıcı klasörümde açılmıştı, proje dosyaları ise başka yerdeydi. İlk denemede İndirilenler klasörüne geçtim ama yine olmadı, çünkü orada `proje.py` dosyasının tek başına duran bir kopyası vardı. Zip'ten çıkan asıl proje klasörüne geçince sorun çözüldü.

**2. Kütüphaneler kurulu değildi.** `python proje.py` komutu "No module named 'matplotlib'" hatası verdi. Doğru klasörde `requirements.txt` ile kurulum yapınca düzeldi.

**3. Önce anahtarsız çalıştırdım.** Yalnızca kendi modelim çalıştı ve %80 doğruluk verdi. Kod, Gemini anahtarı bulamadığını söyleyip o kısmı atladı. Böylece kurulumun doğru olduğunu gördüm.

**4. Gemini modeli 404 hatası verdi.** Kodda `gemini-2.5-flash-lite` yazıyordu. Hata mesajı bu modelin yeni kullanıcılara kapalı olduğunu söylüyordu ve `gemini-3.5-flash-lite` modelini öneriyordu. Model adını değiştirdim. Maliyet yanlış çıkmasın diye fiyatı da güncelledim (1 milyon token için girdi 0,30 $, çıktı 2,50 $). Bu hata, hazır servis kullanınca kodun servis sağlayıcının kararlarına bağlı kaldığını gösterdi.

**5. Sonuçlar.** Gemini %92, kendi modelim %80, hibrit %90 doğruluk verdi. Gemini'nin 5 isteği aynı sayıda yorum içerdiği hâlde 1,22 ile 4,13 saniye arasında sürdü. Yani gecikme sabit değil.

**6. Anahtarı repoya koymamak.** API anahtarım `.env` dosyasında. Yüklemeden önce `git ls-files` ile listeye baktım, `.env` listede yoktu.
