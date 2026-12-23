| Yaklaşım | Doğruluk | Doğru / 50 | Toplam süre - 50 örnek (sn) | Örnek başına ort. (ms) | API isteği | Tahmini maliyet - 50 örnek ($) | Tahmini maliyet - 1 milyon yorum ($) | Not |
|---|---|---|---|---|---|---|---|---|
| Kendi modelim (TF-IDF + LR) | 80% | 40 | 0.007 | 0.1 | 0 | 0.000000 | 0.00 | Ayrıca eğitim: 0.45 sn / 2000 örnek. Yerel CPU, API ücreti yok. |
| Hazır servis (gemini-3.5-flash-lite) | 92% | 46 | 13.924 | 278.5 | 5 | 0.003858 | 77.17 | 5 istek x 10 yorum, 2395+1256 token. Ücretsiz kademede 0 $; tutar ücretli kademe fiyatıyla hesaplandı. |
| Hibrit (bonus, tahmini) | 90% | 45 | 5.577 | 111.5 | ~20 yorum | 0.001543 | 30.87 | LR güveni < 0.6 olan 20 yorum Gemini'ye soruldu; süre/maliyet ölçeklenerek hesaplandı. |
