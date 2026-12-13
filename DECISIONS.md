# Qərar jurnalı (DECISIONS.md)

Tələbə: Nihad Qurbanlı · Tələbə ID: M2026201121 (generator ID: `2026201121`) · Qrup: M656a

### 1. Boş (`N/A`) məbləğli sifarişlər (183 sətir)
- Qərar: Silindi.
- Rədd edilən alternativ: Məbləği median və ya orta qiymətlə doldurmaq.
- Səbəb: Məbləğ əsas analitik göstəricidir (gəlir pivotu onun üzərindən hesablanır). Süni qiymət yazmaq şəhər və ay üzrə gəlir cəmini təhrif edərdi. 183 sətir ümumi datanın cəmi ~0.3%-i olduğu üçün silmək daha düzgündür.

### 2. Ekstremal outlier məbləğlər (`amount > 1000`, 130 sətir)
- Qərar: `amount > 1000` olan 130 sətir silindi.
- Rədd edilən alternativ: Standart `Q3 + 1.5 * IQR` (`113.41`) qaydası ilə filtrləmək və ya bütün dəyərləri saxlamaq.
- Səbəb: Sifariş məbləğləri sağa əyilmiş (lognormal) paylanmaya malikdir. `1.5 * IQR` qaydası real yüksək məbləğli sifarişləri (114–933 aralığı) səhvən silərdi. Paylanmada normal maksimum `933.06`-dır, növbəti ən kiçik dəyər isə `1,475.00`-dan başlayıb `116,215.00`-ə qədər gedir (500x sistem xətası). `1000` həddi normal datanı qoruyub yalnız xətalı sətirləri ayırır.

### 3. Müştərisi tapılmayan sifarişlər (838 sətir)
- Qərar: `merge` zamanı `_merge == "left_only"` çıxan 838 sətir silindi.
- Rədd edilən alternativ: `city` sütununa `"Naməlum"` yazıb saxlamaq.
- Səbəb: `customers` cədvəlində `customer_id` 1–2121 aralığındadır, bu sifarişlərdə isə 2122–2151 yazılıb. Mövcud olmayan müştərilərə aid qeydlər referential integrity pozuntusudur və şəhər üzrə gəlir cədvəlini pozur.

### 4. Boş `email` dəyərləri (70 müştəri)
- Qərar: Sətirlər saxlanıldı, `email` boş (`NaN`) qaldı.
- Rədd edilən alternativ: `email`-i olmayan müştəriləri silmək.
- Səbəb: `email` sütunu nə gəlir pivotunda, nə də sifariş aralığı hesablamasında istifadə olunur. Bu 70 müştərini silsəydik, onların yüzlərlə düzgün sifarişini itirəcəkdik.

### 5. Gələcək tarixli sifarişlər (`15.03.2027`, 102 sətir)
- Qərar: `order_date > 2026-12-31` olan 102 sətir silindi.
- Rədd edilən alternativ: İli `2026`-ya dəyişmək.
- Səbəb: Bu sətirlərin hansı aya aid olduğunu bilmək mümkün deyil. İli zorla 2026-ya çəksəydik, Mart 2026 gəlirini süni şəkildə artırardıq.