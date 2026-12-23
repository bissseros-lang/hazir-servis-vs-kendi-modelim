"""
veri_hazirla.py
---------------
Açık veri setinden (Turkish Product Reviews, CC BY-SA 4.0) eğitim ve test dosyalarını üretir.

Kaynak: https://github.com/fthbrmnby/turkish-text-data
  - reviews.pos : olumlu yorumlar (her satır bir yorum)
  - reviews.neg : olumsuz yorumlar

Çıktılar:
  data/test_50.csv  -> 50 etiketli test yorumu (25 olumlu + 25 olumsuz)
  data/egitim.csv   -> kendi modelimizi eğitmek için 2000 yorum (1000 + 1000)

Not: Bu dosyalar repoda zaten var. Bu betiği yalnızca veriyi baştan
üretmek isterseniz çalıştırın (internet gerekir, ~13 MB indirir).
"""

import io
import random
import tarfile
import urllib.request
from pathlib import Path

import pandas as pd

VERI_URL = "https://github.com/fthbrmnby/turkish-text-data/raw/master/reviews.tar.gz"
TOHUM = 42              # rastgelelik sabiti: herkes aynı örnekleri alsın
TEST_SINIF_BASI = 25    # 25 olumlu + 25 olumsuz = 50 test örneği
EGITIM_SINIF_BASI = 1000
MIN_UZUNLUK, MAX_UZUNLUK = 20, 300   # çok kısa/çok uzun yorumları ele

klasor = Path("data")
klasor.mkdir(exist_ok=True)

# 1) Arşivi al: klasörde reviews.tar.gz varsa onu kullan, yoksa indir
yerel_arsiv = Path("reviews.tar.gz")
if yerel_arsiv.exists():
    print("Yerel reviews.tar.gz kullanılıyor...")
    arsiv_bayt = yerel_arsiv.read_bytes()
else:
    print("Veri indiriliyor...")
    with urllib.request.urlopen(VERI_URL) as yanit:
        arsiv_bayt = yanit.read()

with tarfile.open(fileobj=io.BytesIO(arsiv_bayt), mode="r:gz") as arsiv:
    olumlu = arsiv.extractfile("reviews.pos").read().decode("utf-8").splitlines()
    olumsuz = arsiv.extractfile("reviews.neg").read().decode("utf-8").splitlines()


def temizle(satirlar):
    """Boşlukları kırp, uzunluğa göre süz, tekrar edenleri at (sıra korunur)."""
    sonuc = []
    gorulen = set()
    for s in satirlar:
        s = s.strip()
        if MIN_UZUNLUK <= len(s) <= MAX_UZUNLUK and s not in gorulen:
            gorulen.add(s)
            sonuc.append(s)
    return sonuc


olumlu, olumsuz = temizle(olumlu), temizle(olumsuz)
# Aynı metin hem olumlu hem olumsuz listede varsa çelişkili etikettir -> ikisinden de at
ortak = set(olumlu) & set(olumsuz)
olumlu = [s for s in olumlu if s not in ortak]
olumsuz = [s for s in olumsuz if s not in ortak]
print(f"Temizlik sonrası: {len(olumlu)} olumlu, {len(olumsuz)} olumsuz")

# 2) Karıştır ve ayır: önce test, kalanından eğitim (test ile eğitim ÇAKIŞMAZ)
rnd = random.Random(TOHUM)
rnd.shuffle(olumlu)
rnd.shuffle(olumsuz)

test = [(m, 1) for m in olumlu[:TEST_SINIF_BASI]] + [(m, 0) for m in olumsuz[:TEST_SINIF_BASI]]
egitim = (
    [(m, 1) for m in olumlu[TEST_SINIF_BASI:TEST_SINIF_BASI + EGITIM_SINIF_BASI]]
    + [(m, 0) for m in olumsuz[TEST_SINIF_BASI:TEST_SINIF_BASI + EGITIM_SINIF_BASI]]
)
rnd.shuffle(test)
rnd.shuffle(egitim)

# 3) CSV olarak kaydet (etiket: 1 = olumlu, 0 = olumsuz)
test_df = pd.DataFrame(test, columns=["metin", "etiket"])
test_df.insert(0, "id", range(1, len(test_df) + 1))
egitim_df = pd.DataFrame(egitim, columns=["metin", "etiket"])

test_df.to_csv(klasor / "test_50.csv", index=False, encoding="utf-8")
egitim_df.to_csv(klasor / "egitim.csv", index=False, encoding="utf-8")
print(f"Kaydedildi: data/test_50.csv ({len(test_df)} satır), data/egitim.csv ({len(egitim_df)} satır)")
