# Hata örnekleri

Güven: LR modelinin seçtiği sınıfa verdiği olasılık (0.5 = kararsız, 1.0 = çok emin).

## İkisi de yanıldı (4 örnek)

- **#9** "daha önce japon pazarından lightning kablosu ile birlikte 19 tl'ye aldığım cihaz ile aynı performansta. metal olması ve aydınlatmaya sahip olması güzel"
  - Gerçek: **olumsuz** | LR: olumlu (güven 0.602) | Gemini: olumlu
- **#35** "ürünü aldıgımda çok ses yaptıgını gördüm.bence fiyatı uygun biraz gürültüsüz olsa daha da iyi olacak.günlük kullanı için oldukça iyi.herkese tavsiye ederim."
  - Gerçek: **olumsuz** | LR: olumlu (güven 0.863) | Gemini: olumlu
- **#39** "bende sipariş verdm umarım iyi çıkar.ve erkenden gelir.memenun kalırsam önericem ama mutlaka yağını almayı unutmayın derim.ben hemen sipariş verdim birlikte.."
  - Gerçek: **olumsuz** | LR: olumlu (güven 0.519) | Gemini: olumlu
- **#49** "herşey güzel iphone 4 ün kulaklıklarına göre baya bi ses kalitesi artmıs bass 4e göre artmıs kablosu biraz kötü duruyor ama suan sorun değil bildiginiz gibi cok fazlaa ses geldiği için dışarıya ses veriyor bide sorunu plastikleri kulağı  acıtıyor"
  - Gerçek: **olumlu** | LR: olumsuz (güven 0.718) | Gemini: olumsuz

## Sadece kendi modelim (LR) yanıldı (6 örnek)

- **#26** "ergonomik yapısı ile kıvrımlarda başarılı bir iş çıkarıyor."
  - Gerçek: **olumlu** | LR: olumsuz (güven 0.551) | Gemini: olumlu
- **#27** "malzeme, işçilik kalitesi oldukca iyi. uc tutucu mekanizması metal ve bir nevi suspansiyonlu; kırılmaları onlemek icin yapılmış olsa gerek, biraz kuvvet uyguladiginizda ucu kirmiyor iceri girecek sekilde yaylandırıyor."
  - Gerçek: **olumlu** | LR: olumsuz (güven 0.514) | Gemini: olumlu
- **#28** "eğer kablosuz bir mausa ihtiyacınız varsa hiç düşünmeden alın derim,ürünü granit tezgahın üzerinde bile kullanıyorum, hiç sıkıntı yok, malzeme kalitesi güzel.kullanmadığınız zamanlarda mausun altındaki on/of düğmesinden de kapatabiliyorsunuz piliniz boşa gitmiyor."
  - Gerçek: **olumlu** | LR: olumsuz (güven 0.545) | Gemini: olumlu
- **#33** "metal, şık, küçük, sağlam kısaca böyle bide bazıları ısınıyor demiş ama ısınınca daha hızla transfer yapıyor, bazen flasyan pc ye 100mb/sn ye ye kadar cıkıyor ama flasha atarken sabit 16mb/sn"
  - Gerçek: **olumlu** | LR: olumsuz (güven 0.627) | Gemini: olumlu
- **#34** "xxl sipariş verdim yorumlarda küçük dediler diye, gerçekten küçük xxl zor oldu. ama ürün güzel"
  - Gerçek: **olumlu** | LR: olumsuz (güven 0.539) | Gemini: olumlu
- **#46** "oğlumu kaşındırdığı için 2 adet kullanabildim.."
  - Gerçek: **olumsuz** | LR: olumlu (güven 0.57) | Gemini: olumsuz

## Sadece Gemini yanıldı (0 örnek)

_Bu grupta örnek yok._
