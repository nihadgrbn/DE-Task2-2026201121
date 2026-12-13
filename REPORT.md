# Həftə 2 — Çirkli datanın təmizlənməsi hesabatı

Tələbə: Nihad Qurbanlı · Tələbə ID: M2026201121 (`2026201121`) · Qrup: M656a

## 1. İlkin tanıma və 3 şübhəli məqam
- `orders_2026201121.csv`: 61,489 sətir, 5 sütun
- `customers_2026201121.jsonl`: 2,146 sətir, 4 sütun

İlk baxışda görünən 3 problem:
1. `status` sütununda eyni status iki yazılışdadır (`Completed`: 15,338 və `completed`: 15,324), `city` sütununda isə 4 şəhər 11 müxtəlif formada saxlanılıb (boşluqlar, böyük/kiçik hərf və ingiliscə yazılış).
2. `orders.amount` sütununda `184` ədəd `N/A`, mənfi məbləğlər və `116,215.00`-ə çatan anomal dəyərlər var.
3. `customers` faylında maksimum `customer_id = 2121` olduğu halda `orders` faylında `2151`-ə qədər ID-lər mövcuddur.

## 2. Başlanğıc / son sətir sayı və 6 keyfiyyət ölçüsü
- `customers`: `2,146 → 2,121` (-25 sətir)
- `orders` (birləşdirmə daxil): `61,489 → 59,524` (-1,965 sətir, `-3.20%`)

Altı data keyfiyyəti ölçüsü üzrə tapılanlar (`cleaning_log.csv`):
- Tamlıq (Completeness): `orders.amount` boş (`183` sətir silindi; xam halda 184); `customers.email` boş (`70` sətir saxlanıldı; xam halda 72).
- Unikallıq (Uniqueness): `orders` tam dublikat (`368` sətir silindi); `customers` dublikat `customer_id` (`25` sətir silindi).
- Düzgünlük (Validity): mənfi məbləğ (`344` sətir silindi; xam halda 348); `customers`-də olmayan `customer_id` (`838` sətir silindi; xam halda 848).
- Ardıcıllıq (Consistency): `city` (`1,278` sətir standartlaşdırıldı), `phone` (`1,417` sətir `+994 XX XXXXXXX` formatına salındı), `status` (`15,251` sətir kiçik hərfə çevrildi).
- Vaxtında olma (Timeliness): gələcək tarix `15.03.2027` (`102` sətir silindi; xam halda 106).
- Dəqiqlik (Accuracy): 500x xətalı ekstremal outlier-lər (`130` sətir, `1,475.00–116,215.00` aralığı silindi).

## 3. Outlier qərarının əsası
Normal sifarişlərin maksimumu `933.06`-dır, xətalı sətirlər isə `1,475.00`-dən başlayır. Bu 130 sətri saxlamaq şəhər və ay üzrə gəliri kəskin təhrif etdiyi üçün `amount <= 1000` şərti ilə silindi (ətraflı: `DECISIONS.md`).

## 4. Birləşdirmə və analitik nəticələr
`customers` cədvəlində 25 dublikat əvvəlcədən silindi ki, `merge(..., validate="many_to_one", indicator=True)` xətasız işləsin. `_merge == "left_only"` ilə 838 orphan sifariş tapılıb silindi.

- Tamamlanmış (`completed`) sifarişlər: `29,704` sətir, ümumi gəlir `1,353,755.17`.
- 4(a) Şəhər × Ay gəlir pivot cədvəli (`completed`):
  - Bakı: ən yüksək 5-ci ay (`32,417.06`), cəmi `342,611.11`
  - Gəncə: ən yüksək 11-ci ay (`30,290.91`), cəmi `337,380.18`
  - Lənkəran: ən yüksək 1-ci ay (`27,774.92`), cəmi `315,170.76`
  - Sumqayıt: ən yüksək 12-ci ay (`32,255.15`), cəmi `358,593.12`
- 4(b) 1-ci və 2-ci sifariş arasındakı günlərin medianası: bütün təmiz sifarişlər üzrə 8.0 gün (yalnız `completed` sifarişlər üzrə 17.0 gün).
- 4(c) Ən yüksək gəlir:
  - Ən gəlirli ay: 5-ci ay (May) — `119,387.85`
  - Ən gəlirli şəhər: Sumqayıt — `358,593.12`
  - Ən yüksək tək (şəhər, ay) xanası: Bakı, 5-ci ay — `32,417.06`

## 5. pandas vs Polars (Lazy API)
Hər iki pipeline eyni pivot cədvəlini verir (maksimum fərq = 0.0).

- pandas (3 ölçmənin ortası): `<PANDAS_MS>` ms
- Polars Lazy API (3 ölçmənin ortası): `<POLARS_MS>` ms
- Sürət fərqi: Polars `<SÜRƏT_FƏRQİ>x` daha sürətlidir.

Polars optimallaşdırılmış sorğu planı (`lf.explain(optimized=True)`):

```text
SORT BY [col("city"), col("month")]
  AGGREGATE[maintain_order: false]
    [col("amount").sum().round().alias("revenue")] BY [col("city"), col("month")]
    FROM
    simple π 3/3 ["city", "month", "amount"]
      INNER JOIN:
      LEFT PLAN ON: [col("customer_id")]
        simple π 3/3 ["amount", "month", ... 1 other column]
           WITH_COLUMNS:
           [col("order_date").dt.month().alias("month")]
            simple π 3/3 ["customer_id", "order_date", ... 1 other column]
              FILTER ((((col("amount") > 0.0) & (col("amount") <= 1000.0)) & (col("order_date") <= 2026-12-31)) & (col("status") == "completed"))
              FROM
                simple π 4/4 ["customer_id", "order_date", ... 2 other columns]
                   WITH_COLUMNS:
                   [col("status").str.strip_chars([null]).str.to_lowercase(), col("amount").cast(Float64), col("order_date").str.strptime(["raise"])]
                    simple π 4/4 ["customer_id", "order_date", ... 2 other columns]
                      UNIQUE[maintain_order: false, keep_strategy: First] BY None
                        Csv SCAN [orders_2026201121.csv]
                        PROJECT */5 COLUMNS
      RIGHT PLAN ON: [col("customer_id")]
         WITH_COLUMNS:
         [col("city").str.strip_chars([null]).str.to_lowercase().replace_strict(...)]
          UNIQUE[maintain_order: false, keep_strategy: First] BY Some(["customer_id"])
            NDJson SCAN [customers_2026201121.jsonl]
            PROJECT 2/4 COLUMNS
      END INNER JOIN
```