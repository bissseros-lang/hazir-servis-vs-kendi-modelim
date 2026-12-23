# Hazır Servis mi, Kendi Modelim mi?

**BGP 215 Bulut Bilişim ve Yapay Zeka — Dönem Sonu Bireysel Projesi**
Öğrenci: Buğra Boztaş · Öğrenci No: 250408081

## 1. Problem

Bir e-ticaret sitesindeki ürün yorumlarının **olumlu** mu **olumsuz** mu olduğunu otomatik bulmak istiyoruz. İki yol var:

| | Yaklaşım | Nasıl çalışır? |
|---|---|---|
| **A** | **Kendi modelim**: TF-IDF + Logistic Regression | 2000 etiketli yorumla bilgisayarımda eğitiyorum, sonra yerelde tahmin ediyorum. |
| **B** | **Hazır YZ servisi**: Gemini API (ücretsiz anahtar) | Hiç eğitim yok; yorumları bir talimatla (prompt) Google'ın sunucusuna gönderiyorum. |

Aynı **50 etiketli test yorumu** üzerinde ikisini **doğruluk**, **50 örnek için toplam süre (gecikme)** ve **tahmini maliyet** açısından karşılaştırıyorum. Bonus olarak ikisini birlikte kullanan **hibrit** bir senaryo da hesaplanıyor.

## 2. Veri kaynağı

- **Turkish Product Reviews** — 235.165 Türkçe ürün yorumu (220.284 olumlu, 14.881 olumsuz)
- Bağlantı: <https://github.com/fthbrmnby/turkish-text-data> (Hugging Face kopyası: <https://huggingface.co/datasets/fthbrmnby/turkish_product_reviews>)
- Lisans: **CC BY-SA 4.0**. `data/` klasöründeki dosyalar bu veri setinden türetilmiştir ve aynı lisansla paylaşılır.
- Yorumlar anonimdir; gerçek kişi bilgisi içermez.

`veri_hazirla.py` ile üretilen dosyalar (rastgelelik sabiti = 42, herkes aynı örnekleri alır):

| Dosya | İçerik |
|---|---|
| `data/test_50.csv` | 50 test yorumu (25 olumlu + 25 olumsuz) — iki yaklaşım da **yalnızca** bunlarla ölçülür |
| `data/egitim.csv` | 2000 eğitim yorumu (1000 + 1000) — yalnızca kendi modelim kullanır |

Uzunluğu 20–300 karakter arası olan yorumlar alındı, tekrar edenler atıldı; test ve eğitim kümeleri çakışmaz.

## 3. Proje yapısı

```
├── proje.py                 # ana kod: iki yaklaşım + hibrit + tablo + grafik
├── veri_hazirla.py          # veriyi indirip test/eğitim CSV'lerini üretir (isteğe bağlı)
├── data/                    # test_50.csv, egitim.csv
├── outputs/                 # kodun ürettiği tüm çıktılar
├── akis_semasi.png          # akış şeması (kaynağı: akis_semasi.dot)
├── requirements.txt
├── .env.ornek               # API anahtarı şablonu (.env repoya KONMAZ)
├── NOTLAR.md                # ne denedim, ne yanlış gitti, nasıl düzelttim
└── README.md
```

## 4. Çalıştırma

### Kendi bilgisayarımda

```bash
git clone https://github.com/bissseros-lang/hazir-servis-vs-kendi-modelim.git
cd hazir-servis-vs-kendi-modelim
pip install -r requirements.txt
# .env.ornek dosyasını .env olarak kopyalayıp anahtarı yazın
#   anahtar: https://aistudio.google.com/apikey (ücretsiz, kredi kartı gerekmez)
python proje.py
```

### Google Colab'da

```python
!git clone https://github.com/bissseros-lang/hazir-servis-vs-kendi-modelim.git
%cd hazir-servis-vs-kendi-modelim
!pip install -q -r requirements.txt

# Sol menü > anahtar simgesi (Secrets) > GEMINI_API_KEY adıyla anahtarı ekleyin
import os
from google.colab import userdata
os.environ["GEMINI_API_KEY"] = userdata.get("GEMINI_API_KEY")

!python proje.py
```

**Önemli:** İlk çalıştırmada Gemini cevapları `outputs/gemini_yanitlari.json` dosyasına kaydedilir. Sonraki çalıştırmalarda (model ve grup boyutu aynıysa) API'ye tekrar gidilmez. Böylece ücretsiz kota harcanmaz ve internet olmasa da sonuçlar yeniden üretilebilir. Gemini'yi baştan çağırmak için bu dosyayı silin ya da `ONBELLEK_KULLAN = False` yapın.

API anahtarı yoksa ve önbellek de yoksa kod yalnızca kendi modelimi çalıştırır, uyarı verir.

### Ayarlar (`proje.py` başı)

| Ayar | Varsayılan | Ne işe yarar |
|---|---|---|
| `EGITIM_BOYUTU` | 2000 | Kendi modelin kaç örnekle eğitileceği |
| `NGRAM_ARALIGI` | (1, 2) | Tek kelime + ikili kelime grupları |
| `GEMINI_MODEL` | gemini-3.5-flash-lite | Kullanılan Gemini modeli |
| `GRUP_BOYUTU` | 10 | Tek istekte Gemini'ye giden yorum sayısı |
| `GUVEN_ESIGI` | 0.60 | Hibritte LR'nin güveni bunun altındaysa Gemini'ye sorulur |

## 5. Yöntem (kısaca)

**A) TF-IDF + Logistic Regression**
1. Metinler Türkçe'ye uygun şekilde küçük harfe çevrilir (`İ → i`, `I → ı`).
2. **TF-IDF**, her yorumu bir sayı vektörüne çevirir. Bir kelime o yorumda sık, tüm yorumlarda nadir geçiyorsa ağırlığı yüksek olur.
3. **Logistic Regression**, her kelimeye bir ağırlık öğrenir. Pozitif ağırlık yorumu "olumlu"ya, negatif ağırlık "olumsuz"a iter. Çıktı bir olasılıktır, bunu "güven" olarak kullanıyorum.

**B) Gemini**
1. 50 yorum, 10'arlı 5 gruba bölünür. Her grup numaralandırılıp tek bir talimatla gönderilir.
2. Cevap JSON olarak istenir (`response_mime_type="application/json"`, `temperature=0`).
3. Her isteğin süresi ve token sayısı ölçülür. **Maliyet = girdi token × girdi fiyatı + çıktı token × çıktı fiyatı.**
4. Ücretsiz kademede gerçek ücret 0 $'dır. Tablodaki maliyet, aynı işin **ücretli kademede** ne tutacağının tahminidir. Fiyatlar <https://ai.google.dev/gemini-api/docs/pricing> sayfasından alındı (Aralık 2026).

**Gecikme nasıl ölçüldü?** Kendi modelim için 50 yorumun vektörleştirilip tahmin edilmesi; Gemini için 5 isteğin süreleri toplamı. Ücretsiz kota için istekler arasına konulan 6 sn bekleme **dahil değildir**.

**Bonus — Hibrit:** Önce kendi model tahmin eder. Güveni `GUVEN_ESIGI` değerinin altında kalan yorumlarda Gemini'nin cevabı kullanılır. Süre ve maliyet, Gemini'nin örnek başına ortalamasıyla ölçeklenerek **tahmin** edilir.

Akış şeması: [`akis_semasi.png`](akis_semasi.png)

## 6. Sonuçlar

| Yaklaşım | Doğruluk | Doğru / 50 | Toplam süre - 50 örnek (sn) | Tahmini maliyet - 50 örnek ($) | Tahmini maliyet - 1 milyon yorum ($) |
|---|---|---|---|---|---|
| Kendi modelim (TF-IDF + LR) | %80 | 40 | 0.007 | 0 | 0 |
| Hazır servis (gemini-3.5-flash-lite) | **%92** | 46 | 13.924 | 0.003858 | 77.17 |
| Hibrit (bonus, tahmini) | %90 | 45 | 5.577 | 0.001543 | 30.87 |

Gemini 6 yorum daha fazla doğru bildi, ama yaklaşık 2000 kat daha uzun sürdü. Hibrit, yorumların yalnızca 20'sini Gemini'ye sorarak onun doğruluğuna yaklaştı ve tahmini maliyeti %60 düşürdü.

![Karşılaştırma grafiği](outputs/grafik.png)

- Tüm tahminler: [`outputs/tahminler.csv`](outputs/tahminler.csv)
- Hata örnekleri: [`outputs/hata_ornekleri.md`](outputs/hata_ornekleri.md)
- Kendi modelimin en etkili kelimeleri: [`outputs/lr_en_etkili_kelimeler.csv`](outputs/lr_en_etkili_kelimeler.csv)
- Ayarlar ve karışıklık matrisleri: [`outputs/ozet.json`](outputs/ozet.json)

### Hata örneklerinden gözlemler

Kendi modelim 10, Gemini 4 yorumda yanıldı. Gemini'nin yanıldığı 4 yorumun hepsinde kendi modelim de yanıldı; yalnızca Gemini'nin yanıldığı bir yorum yok.

- **Kendi modelim cümleye değil kelimelere bakıyor.** #28'de "**hiç** düşünmeden alın" ve "**hiç** sıkıntı yok" övgü, ama "hiç" kelimesi modelde olumsuz ağırlıklı ve yorum olumsuz sanıldı. #34'te ("... zor oldu. **ama** ürün güzel") "ama" kelimesi de olumsuz ağırlıklı. Gemini ikisini de doğru bildi.
- **Duygu kelimesi yoksa kendi modelim zorlanıyor.** #46 "oğlumu kaşındırdığı için 2 adet kullanabildim" açık bir şikâyet, ama "kötü" gibi bir kelime geçmiyor. Kendi modelim olumlu, Gemini olumsuz dedi.
- **Bazı "hatalar" etiketten kaynaklanıyor olabilir.** #35 "herkese tavsiye ederim" diye bitiyor ama etiketi olumsuz; iki yaklaşım da olumlu dedi. #39'u yazan kişi ürünü henüz kullanmamış bile.

## 7. Karar özeti: hangi durumda hangisini seçerim?

1. **Elimde etiketli veri yoksa ya da hızlı bir prototip lazımsa → Hazır servis.** Gemini hiç eğitim verisi olmadan, sadece bir talimatla çalıştı. Kendi modelim için önce yüzlerce etiketli örnek toplamam gerekir.
2. **Hacim çok büyükse ve hız kritikse → Kendi modelim.** Kendi modelim 50 yorumu 0.007 saniyede sınıflandırdı, Gemini 13.9 saniye sürdü. Milyonlarca yorumda API maliyeti (1 milyon yorum için tahmini 77 $) ve kota sınırları da devreye giriyor.
3. **Veri dışarı çıkamıyorsa (gizlilik/KVKK) → Kendi modelim.** Yerel model veriyi bilgisayardan çıkarmaz. Gemini'nin ücretsiz kademesinde gönderilen veriler Google'ın ürün geliştirmesinde kullanılabilir.
4. **Dil karmaşıksa (ironi, "ama" ile yön değiştiren cümleler, yazım hataları) ve doğruluk her şeyden önemliyse → Hazır servis.** TF-IDF kelimeleri tek tek sayar, cümlenin bütününü anlamaz; büyük dil modeli bağlamı daha iyi yakalar. Testte #28, #34 ve #46'yı yalnızca Gemini doğru bildi.
5. **Açıklanabilirlik, tekrarlanabilirlik ve bağımsızlık gerekiyorsa → Kendi modelim.** Hangi kelimenin kararı ne kadar etkilediğini görebilirim (`lr_en_etkili_kelimeler.csv`). Aynı girdi her zaman aynı çıktıyı verir. İnternet kesintisi, kota bitmesi ya da servisin model sürümünü değiştirmesi beni etkilemez.

### Bonus: İki yaklaşımı birlikte kullanma senaryosu

**"Önce ucuz model, emin değilse büyük model" (kademeli/cascade yapı).** Bir e-ticaret sitesi her gün yüz binlerce yorum alıyor:

1. Tüm yorumlar önce yerel TF-IDF + LR modelinden geçer (ücretsiz, milisaniyeler).
2. Model emin ise (güven ≥ 0.60) cevabı doğrudan kullanılır.
3. Emin değilse (karışık duygulu, kısa, imla hatalı yorumlar) yorum Gemini'ye gönderilir.
4. Gemini'nin verdiği etiketler biriktirilir ve kendi modeli düzenli olarak yeniden eğitmek için **yeni eğitim verisi** olarak kullanılır. Zamanla Gemini'ye giden yorum oranı azalır.

Bu projede eşik 0.60 iken 50 yorumdan 20'si Gemini'ye gitti ve hibrit doğruluk %90 oldu (tabloya bakın). Eşik yükseldikçe doğruluk Gemini'ye, maliyet de Gemini'ninkine yaklaşır.

## 8. Sınırlılıklar

1. **Test kümesi küçük (50 örnek).** Tek bir yorum doğruluğu 2 puan değiştirir. İki yaklaşım arasındaki küçük farklar şans eseri olabilir.
2. **Etiketler gürültülü.** Veri setinin sayfasında etiketlerin nasıl doğrulandığı açıklanmıyor. Örneğin test kümesindeki #35 numaralı yorum "herkese tavsiye ederim" diye bitmesine rağmen *olumsuz* etiketli. Bu tür örneklerde "hata" aslında etiketin hatası olabilir.
3. **Gerçek dağılım farklı.** Orijinal veride yorumların ~%94'ü olumlu. Ben dengeli (yarı yarıya) örnek aldım. Gerçek hayatta sınıf dengesizliği sonuçları değiştirir.
4. **Gecikme tek ölçüm.** Gemini süresi internet hızına ve sunucu yoğunluğuna bağlıdır; farklı saatlerde farklı çıkabilir. Kota beklemeleri ölçüme dahil edilmedi.
5. **Maliyet bir tahmin.** Liste fiyatlarına dayanıyor; fiyatlar ve modeller sık değişiyor. Ücretsiz kademede gerçek harcama 0 $.
6. **TF-IDF Türkçe'nin ek yapısını bilmez.** "beğendim", "beğenmedim", "beğenmedik" ayrı kelimeler sayılır. Kök bulma (stemming) yapılmadı.
7. **Hibrit eşiği (0.60) ayrı bir doğrulama kümesiyle seçilmedi.** Test yorumlarındaki güven değerlerinin dağılımına bakılarak belirlendi; başka veride en uygun eşik farklı olabilir.

## 9. Kaynaklar

- Veri: Turkish Product Reviews, <https://github.com/fthbrmnby/turkish-text-data> (CC BY-SA 4.0)
- Gemini API fiyatları: <https://ai.google.dev/gemini-api/docs/pricing>
- Google Gen AI Python SDK: <https://github.com/googleapis/python-genai>
- scikit-learn: `TfidfVectorizer`, `LogisticRegression` belgeleri — <https://scikit-learn.org>
