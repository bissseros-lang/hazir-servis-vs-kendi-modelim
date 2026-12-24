"""
proje.py — Hazır Servis mi, Kendi Modelim mi?
=============================================
50 etiketli Türkçe ürün yorumu üzerinde iki yaklaşımı karşılaştırır:
  A) Kendi modelimiz : TF-IDF + Logistic Regression (scikit-learn, yerelde eğitilir)
  B) Hazır YZ servisi: Gemini API (ücretsiz anahtar, eğitim yok, sadece talimat/prompt)
  Bonus) Hibrit      : Önce kendi model; emin olmadığı yorumları Gemini'ye sor.

Ölçülenler: doğruluk, 50 örnek için toplam süre (gecikme), tahmini maliyet.

Çalıştırma:
  1) pip install -r requirements.txt
  2) .env dosyasına GEMINI_API_KEY=... yazın (bkz. .env.ornek)
  3) python proje.py
Tüm çıktılar outputs/ klasörüne yazılır.
"""

import json
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # ekran olmadan (Colab/sunucu) grafik dosyası kaydedebilmek için
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix

# =====================================================================
# AYARLAR — sunumda değiştirilebilecek parametreler burada
# =====================================================================
EGITIM_BOYUTU = 2000          # kendi modelin kaç örnekle eğitilsin (en fazla 2000)
NGRAM_ARALIGI = (1, 2)        # (1,1) = tek kelimeler, (1,2) = tek kelimeler + ikili kelime grupları
GEMINI_MODEL = "gemini-3.5-flash-lite"
GRUP_BOYUTU = 10              # Gemini'ye tek istekte kaç yorum gönderilsin (1 = her yorum ayrı istek)
ISTEKLER_ARASI_BEKLEME_SN = 6 # ücretsiz kotada dakikadaki istek sınırına takılmamak için
GUVEN_ESIGI = 0.60            # hibrit: LR'nin güveni bunun altındaysa yorumu Gemini'ye sor
ONBELLEK_KULLAN = True        # True: daha önce alınan Gemini yanıtlarını tekrar kullan (kota harcamaz)

# Ücretli kademe fiyatları ($ / 1 milyon token), standart metin girdi/çıktı.
# Kaynak: https://ai.google.dev/gemini-api/docs/pricing (Aralık 2026'da kontrol edildi)
FIYATLAR = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-3-flash-preview": (0.50, 3.00),
}

ETIKET_ADI = {1: "olumlu", 0: "olumsuz", -1: "geçersiz"}
CIKTI = Path("outputs")
CIKTI.mkdir(exist_ok=True)
ONBELLEK_DOSYASI = CIKTI / "gemini_yanitlari.json"

load_dotenv()  # .env dosyasındaki GEMINI_API_KEY'i ortam değişkenine yükler


# =====================================================================
# 1) VERİYİ YÜKLE
# =====================================================================
test = pd.read_csv("data/test_50.csv")      # sütunlar: id, metin, etiket (1 olumlu, 0 olumsuz)
egitim_tum = pd.read_csv("data/egitim.csv")  # sütunlar: metin, etiket
# Her sınıftan eşit sayıda örnek al (ör. 2000 -> 1000 olumlu + 1000 olumsuz)
egitim = egitim_tum.groupby("etiket").head(EGITIM_BOYUTU // 2)
y_gercek = test["etiket"].to_numpy()
print(f"Eğitim: {len(egitim)} örnek | Test: {len(test)} örnek")


def normalize(metin):
    """Türkçe'ye uygun küçük harf dönüşümü.
    Python'un lower() fonksiyonu 'İ' harfini 'i̇' (i + ayrı bir nokta işareti) yapar;
    bu yüzden 'İ' ve 'I' harflerini elle çeviriyoruz ve fazladan noktayı (U+0307) siliyoruz.
    """
    metin = metin.replace("İ", "i").replace("I", "ı").lower()
    return metin.replace("\u0307", "")


# =====================================================================
# 2) YAKLAŞIM A — KENDİ MODELİM: TF-IDF + LOGISTIC REGRESSION
# =====================================================================
print("\n[A] TF-IDF + Logistic Regression eğitiliyor...")
t0 = time.perf_counter()
vektorlestirici = TfidfVectorizer(preprocessor=normalize, ngram_range=NGRAM_ARALIGI)
# fit_transform: kelime listesini ve kelime puanlarını eğitim yorumlarından ÖĞRENİR, sonra sayıya çevirir.
X_egitim = vektorlestirici.fit_transform(egitim["metin"])  # metinleri sayısal vektöre çevir
model = LogisticRegression(max_iter=1000)
model.fit(X_egitim, egitim["etiket"])                       # modeli eğit
egitim_suresi = time.perf_counter() - t0

t0 = time.perf_counter()
# Burada sadece transform var: testten hiçbir şey öğrenilmez.
# Öğrenseydi sınavdan önce soruları görmüş gibi olurdu ve doğruluk olduğundan yüksek çıkabilirdi.
X_test = vektorlestirici.transform(test["metin"])  # test metinlerini AYNI sözlükle vektöre çevir
lr_tahmin = model.predict(X_test)
lr_olasilik = model.predict_proba(X_test)           # her satır: [P(olumsuz), P(olumlu)]
lr_sure = time.perf_counter() - t0
# İki olasılığın toplamı 1'dir ve model büyük olanı seçer. Bu yüzden güven 0.5'in altına düşmez.
lr_guven = lr_olasilik.max(axis=1)                  # modelin seçtiği sınıfa verdiği olasılık

lr_dogruluk = accuracy_score(y_gercek, lr_tahmin)
print(f"    Doğruluk: {lr_dogruluk:.0%} | eğitim {egitim_suresi:.2f} sn | 50 tahmin {lr_sure*1000:.1f} ms")


# =====================================================================
# 3) YAKLAŞIM B — HAZIR SERVİS: GEMINI API
# =====================================================================
def prompt_olustur(grup):
    """Bir grup yorumu numaralandırıp tek bir talimat metnine (prompt) dönüştürür."""
    satirlar = [f"{satir.id}) {satir.metin}" for satir in grup.itertuples()]
    return (
        "Aşağıdaki Türkçe ürün yorumlarının her birini duygusuna göre "
        '"olumlu" ya da "olumsuz" olarak etiketle.\n'
        'Yalnızca şu biçimde bir JSON listesi döndür: [{"id": 1, "etiket": "olumlu"}]\n\n'
        "Yorumlar:\n" + "\n".join(satirlar)
    )


def gemini_cagir(istemci, prompt):
    """Gemini'ye tek istek gönderir; süreyi ve token sayılarını ölçer.
    Kota hatası (429) gelirse 60 sn bekleyip en fazla 2 kez daha dener."""
    from google.genai import types

    for deneme in range(3):
        try:
            t0 = time.perf_counter()
            yanit = istemci.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0,                         # her seferinde aynı cevaba yakın sonuç
                    response_mime_type="application/json", # cevabı JSON olarak iste
                ),
            )
            sure = time.perf_counter() - t0
            kullanim = yanit.usage_metadata
            return {
                "sure_sn": sure,
                "girdi_token": kullanim.prompt_token_count or 0,
                # "düşünme" tokenları da çıktı fiyatından ücretlendirilir
                "cikti_token": (kullanim.candidates_token_count or 0) + (kullanim.thoughts_token_count or 0),
                "ham_yanit": yanit.text,
            }
        except Exception as hata:
            if getattr(hata, "code", None) == 429 and deneme < 2:
                print("    Kota sınırı (429). 60 sn bekleniyor...")
                time.sleep(60)
            else:
                raise


def gemini_calistir():
    """Önbellek varsa onu döndürür; yoksa 50 yorumu gruplar halinde Gemini'ye gönderir."""
    if ONBELLEK_KULLAN and ONBELLEK_DOSYASI.exists():
        kayit = json.loads(ONBELLEK_DOSYASI.read_text(encoding="utf-8"))
        if kayit["model"] == GEMINI_MODEL and kayit["grup_boyutu"] == GRUP_BOYUTU:
            print(f"    Önbellekten okundu ({kayit['tarih']} tarihli çalıştırma, API çağrısı yapılmadı).")
            kayit["onbellekten"] = True
            return kayit

    api_anahtari = os.getenv("GEMINI_API_KEY")
    if not api_anahtari:
        print("    UYARI: GEMINI_API_KEY bulunamadı ve uygun önbellek yok -> Gemini atlandı.")
        return None

    from google import genai
    istemci = genai.Client(api_key=api_anahtari)
    istekler = []
    for bas in range(0, len(test), GRUP_BOYUTU):
        grup = test.iloc[bas:bas + GRUP_BOYUTU]
        sonuc = gemini_cagir(istemci, prompt_olustur(grup))
        sonuc["idler"] = grup["id"].tolist()
        istekler.append(sonuc)
        print(f"    İstek {len(istekler)}: {len(grup)} yorum, {sonuc['sure_sn']:.2f} sn")
        if bas + GRUP_BOYUTU < len(test):
            time.sleep(ISTEKLER_ARASI_BEKLEME_SN)  # bekleme süresi gecikmeye DAHİL EDİLMEZ

    kayit = {
        "model": GEMINI_MODEL,
        "grup_boyutu": GRUP_BOYUTU,
        "tarih": time.strftime("%Y-%m-%d %H:%M"),
        "istekler": istekler,
    }
    ONBELLEK_DOSYASI.write_text(json.dumps(kayit, ensure_ascii=False, indent=2), encoding="utf-8")
    kayit["onbellekten"] = False
    return kayit


def yanitlari_coz(kayit):
    """Gemini'nin JSON cevaplarından her test id'si için 1/0 tahmini çıkarır.
    Cevapta olmayan ya da anlaşılmayan yorumlar -1 (geçersiz) olur ve yanlış sayılır."""
    tahminler = {}
    for istek in kayit["istekler"]:
        try:
            liste = json.loads(istek["ham_yanit"])
        except (json.JSONDecodeError, TypeError):
            liste = []
        for oge in liste if isinstance(liste, list) else []:
            if not isinstance(oge, dict) or "id" not in oge:
                continue
            etiket = str(oge.get("etiket", "")).strip().lower()
            tahminler[int(oge["id"])] = {"olumlu": 1, "olumsuz": 0}.get(etiket, -1)
    return np.array([tahminler.get(i, -1) for i in test["id"]])


print(f"\n[B] Gemini ({GEMINI_MODEL}) çalıştırılıyor...")
gemini_kayit = gemini_calistir()
gemini_var = gemini_kayit is not None

if gemini_var:
    gemini_tahmin = yanitlari_coz(gemini_kayit)
    gemini_dogruluk = accuracy_score(y_gercek, gemini_tahmin)
    gemini_sure = sum(i["sure_sn"] for i in gemini_kayit["istekler"])  # sadece istek süreleri
    girdi_token = sum(i["girdi_token"] for i in gemini_kayit["istekler"])
    cikti_token = sum(i["cikti_token"] for i in gemini_kayit["istekler"])
    istek_sayisi = len(gemini_kayit["istekler"])

    # Ücretsiz anahtarla 0 $ ödedim. Bu hesap, aynı işin ücretli kademede ne tutacağının tahminidir.
    fiyat = FIYATLAR.get(GEMINI_MODEL)
    if fiyat:
        gemini_maliyet = girdi_token / 1e6 * fiyat[0] + cikti_token / 1e6 * fiyat[1]
    else:
        print(f"    UYARI: {GEMINI_MODEL} için FIYATLAR sözlüğünde fiyat yok, maliyet hesaplanamadı.")
        gemini_maliyet = float("nan")
    print(f"    Doğruluk: {gemini_dogruluk:.0%} | {istek_sayisi} istek | toplam {gemini_sure:.2f} sn | "
          f"{girdi_token} girdi + {cikti_token} çıktı token")


# =====================================================================
# 4) BONUS — HİBRİT: kendi model emin değilse Gemini'ye sor
# =====================================================================
if gemini_var:
    emin_degil = lr_guven < GUVEN_ESIGI
    # Emin değilse Gemini'nin cevabını, eminse kendi modelimin cevabını al.
    # Eşik 0.5 olursa hiç yorum Gemini'ye gitmez, 1.0 olursa hepsi gider.
    hibrit_tahmin = np.where(emin_degil, gemini_tahmin, lr_tahmin)
    hibrit_dogruluk = accuracy_score(y_gercek, hibrit_tahmin)
    gonderilen = int(emin_degil.sum())
    # Tahmini değerler: Gemini'nin örnek başına ortalama süresi ve maliyeti ile ölçeklenir
    hibrit_sure = lr_sure + gemini_sure / len(test) * gonderilen
    hibrit_maliyet = gemini_maliyet / len(test) * gonderilen
    print(f"\n[Bonus] Hibrit: {gonderilen} yorum Gemini'ye gitti | doğruluk {hibrit_dogruluk:.0%}")


# =====================================================================
# 5) KARŞILAŞTIRMA TABLOSU
# =====================================================================
def satir(ad, dogruluk, tahmin, sure, istek, maliyet, not_):
    return {
        "Yaklaşım": ad,
        "Doğruluk": f"{dogruluk:.0%}",
        "Doğru / 50": int((tahmin == y_gercek).sum()),
        "Toplam süre - 50 örnek (sn)": round(sure, 3),
        "Örnek başına ort. (ms)": round(sure / len(test) * 1000, 1),
        "API isteği": istek,
        "Tahmini maliyet - 50 örnek ($)": f"{maliyet:.6f}",
        "Tahmini maliyet - 1 milyon yorum ($)": f"{maliyet / len(test) * 1_000_000:.2f}",
        "Not": not_,
    }


tablo = [satir(
    "Kendi modelim (TF-IDF + LR)", lr_dogruluk, lr_tahmin, lr_sure, 0, 0.0,
    f"Ayrıca eğitim: {egitim_suresi:.2f} sn / {len(egitim)} örnek. Yerel CPU, API ücreti yok.",
)]
if gemini_var:
    kaynak = " (önbellekteki ölçüm)" if gemini_kayit["onbellekten"] else ""
    tablo.append(satir(
        f"Hazır servis ({GEMINI_MODEL})", gemini_dogruluk, gemini_tahmin, gemini_sure, istek_sayisi,
        gemini_maliyet,
        f"{istek_sayisi} istek x {GRUP_BOYUTU} yorum, {girdi_token}+{cikti_token} token{kaynak}. "
        "Ücretsiz kademede 0 $; tutar ücretli kademe fiyatıyla hesaplandı.",
    ))
    tablo.append(satir(
        "Hibrit (bonus, tahmini)", hibrit_dogruluk, hibrit_tahmin, hibrit_sure, f"~{gonderilen} yorum",
        hibrit_maliyet,
        f"LR güveni < {GUVEN_ESIGI} olan {gonderilen} yorum Gemini'ye soruldu; süre/maliyet ölçeklenerek hesaplandı.",
    ))
tablo_df = pd.DataFrame(tablo)


def markdown_tablo(df):
    """DataFrame'i ek kütüphane gerektirmeden Markdown tablosuna çevirir."""
    basliklar = "| " + " | ".join(df.columns) + " |"
    ayirici = "|" + "---|" * len(df.columns)
    satirlar = ["| " + " | ".join(str(d) for d in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([basliklar, ayirici] + satirlar)


tablo_df.to_csv(CIKTI / "karsilastirma_tablosu.csv", index=False, encoding="utf-8-sig")
(CIKTI / "karsilastirma_tablosu.md").write_text(markdown_tablo(tablo_df) + "\n", encoding="utf-8")
print("\n" + markdown_tablo(tablo_df.drop(columns=["Not"])))


# =====================================================================
# 6) TAHMİNLER VE HATA ÖRNEKLERİ
# =====================================================================
tahminler = pd.DataFrame({
    "id": test["id"],
    "metin": test["metin"],
    "gercek": [ETIKET_ADI[e] for e in y_gercek],
    "lr_tahmin": [ETIKET_ADI[e] for e in lr_tahmin],
    "lr_guven": lr_guven.round(3),
})
if gemini_var:
    tahminler["gemini_tahmin"] = [ETIKET_ADI[e] for e in gemini_tahmin]
    tahminler["hibrit_tahmin"] = [ETIKET_ADI[e] for e in hibrit_tahmin]
tahminler.to_csv(CIKTI / "tahminler.csv", index=False, encoding="utf-8-sig")


def hata_bolumu(baslik, maske):
    """Maske ile seçilen satırları Markdown madde listesi olarak yazar."""
    secilen = tahminler[maske]
    metin = f"\n## {baslik} ({len(secilen)} örnek)\n\n"
    if secilen.empty:
        return metin + "_Bu grupta örnek yok._\n"
    for r in secilen.itertuples():
        metin += f'- **#{r.id}** "{r.metin}"\n  - Gerçek: **{r.gercek}** | LR: {r.lr_tahmin} (güven {r.lr_guven})'
        if gemini_var:
            metin += f" | Gemini: {r.gemini_tahmin}"
        metin += "\n"
    return metin


lr_yanlis = lr_tahmin != y_gercek
rapor = "# Hata örnekleri\n\nGüven: LR modelinin seçtiği sınıfa verdiği olasılık (0.5 = kararsız, 1.0 = çok emin).\n"
if gemini_var:
    gemini_yanlis = gemini_tahmin != y_gercek
    rapor += hata_bolumu("İkisi de yanıldı", lr_yanlis & gemini_yanlis)
    rapor += hata_bolumu("Sadece kendi modelim (LR) yanıldı", lr_yanlis & ~gemini_yanlis)
    rapor += hata_bolumu("Sadece Gemini yanıldı", ~lr_yanlis & gemini_yanlis)
else:
    rapor += hata_bolumu("Kendi modelim (LR) yanıldı", lr_yanlis)
(CIKTI / "hata_ornekleri.md").write_text(rapor, encoding="utf-8")

# Kendi modelimizin "neye baktığı": en büyük ağırlıklı kelimeler (açıklanabilirlik)
kelimeler = vektorlestirici.get_feature_names_out()
agirliklar = model.coef_[0]  # pozitif ağırlık -> olumlu yönüne iter, negatif -> olumsuz
sira = np.argsort(agirliklar)
pd.DataFrame({
    "en_olumsuz_kelimeler": kelimeler[sira[:15]],
    "agirlik_olumsuz": agirliklar[sira[:15]].round(2),
    "en_olumlu_kelimeler": kelimeler[sira[::-1][:15]],
    "agirlik_olumlu": agirliklar[sira[::-1][:15]].round(2),
}).to_csv(CIKTI / "lr_en_etkili_kelimeler.csv", index=False, encoding="utf-8-sig")


# =====================================================================
# 7) GRAFİK
# =====================================================================
adlar = ["Kendi modelim\n(TF-IDF+LR)"]
dogruluklar = [lr_dogruluk * 100]
sureler = [lr_sure]
maliyetler = [0.0]
if gemini_var:
    adlar += ["Gemini", "Hibrit\n(tahmini)"]
    dogruluklar += [gemini_dogruluk * 100, hibrit_dogruluk * 100]
    sureler += [gemini_sure, hibrit_sure]
    maliyetler += [gemini_maliyet / len(test) * 1e6, hibrit_maliyet / len(test) * 1e6]
renkler = ["#257de0", "#f47230", "#00b894"][:len(adlar)]

fig, eksenler = plt.subplots(1, 3, figsize=(13, 4.2))
paneller = [
    (dogruluklar, "Doğruluk (%)", "{:.0f}%"),
    (sureler, "50 örnek toplam süre (sn)", "{:.3f} sn"),
    (maliyetler, "1 milyon yorum tahmini maliyet ($)", "${:.2f}"),
]
for eksen, (degerler, baslik, bicim) in zip(eksenler, paneller):
    cubuklar = eksen.bar(adlar, degerler, color=renkler, width=0.6)
    eksen.set_title(baslik, fontsize=11, color="#191919")
    eksen.bar_label(cubuklar, labels=[bicim.format(d) for d in degerler], padding=3,
                    fontsize=9, color="#191919")
    eksen.spines[["top", "right"]].set_visible(False)
    eksen.spines[["left", "bottom"]].set_color("#c2c2c2")
    eksen.tick_params(colors="#666666", labelsize=9)
    eksen.set_ylim(0, max(max(degerler) * 1.18, 1e-9))
eksenler[0].set_ylim(0, 110)
fig.suptitle(f"Hazır servis mi, kendi modelim mi? (n = {len(test)} test yorumu)", fontsize=12)
fig.tight_layout()
fig.savefig(CIKTI / "grafik.png", dpi=150)

# =====================================================================
# 8) ÖZET (ayarlar + karışıklık matrisleri) — raporda kullanmak için
# =====================================================================
ozet = {
    "ayarlar": {
        "EGITIM_BOYUTU": len(egitim), "NGRAM_ARALIGI": list(NGRAM_ARALIGI), "GEMINI_MODEL": GEMINI_MODEL,
        "GRUP_BOYUTU": GRUP_BOYUTU, "GUVEN_ESIGI": GUVEN_ESIGI,
    },
    "lr": {"dogruluk": lr_dogruluk, "egitim_suresi_sn": egitim_suresi, "tahmin_suresi_sn": lr_sure,
           "karisiklik_matrisi_[[GN,YP],[YN,GP]]": confusion_matrix(y_gercek, lr_tahmin, labels=[0, 1]).tolist()},
}
if gemini_var:
    ozet["gemini"] = {"dogruluk": gemini_dogruluk, "toplam_sure_sn": gemini_sure, "istek_sayisi": istek_sayisi,
                      "girdi_token": girdi_token, "cikti_token": cikti_token, "maliyet_usd": gemini_maliyet,
                      "gecersiz_cevap": int((gemini_tahmin == -1).sum()),
                      "karisiklik_matrisi_[[GN,YP],[YN,GP]]":
                          confusion_matrix(y_gercek, gemini_tahmin, labels=[0, 1]).tolist()}
    ozet["hibrit"] = {"dogruluk": hibrit_dogruluk, "geminiye_giden": gonderilen,
                      "tahmini_sure_sn": hibrit_sure, "tahmini_maliyet_usd": hibrit_maliyet}
(CIKTI / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

print("\nÇıktılar outputs/ klasörüne yazıldı:", ", ".join(sorted(p.name for p in CIKTI.iterdir())))
