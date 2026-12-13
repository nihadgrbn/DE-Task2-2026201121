import unicodedata
import pandas as pd

SID = 2026201121
ORDERS_FILE = f"orders_{SID}.csv"
CUSTOMERS_FILE = f"customers_{SID}.jsonl"

CITY_MAP = {
    "bakı": "Bakı", "baku": "Bakı", "baki": "Bakı",
    "gəncə": "Gəncə", "gence": "Gəncə", "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt", "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran", "lankaran": "Lənkəran",
}

def clean_customers(customers: pd.DataFrame, log: list) -> pd.DataFrame:
    # 1. Dublikat müştərilərin silinməsi
    before = len(customers)
    customers = customers.drop_duplicates(subset=["customer_id"], keep="first").copy()
    log.append((
        "customers: dublikatların silinməsi",
        before, len(customers), before - len(customers),
        "Unikallıq: eyni customer_id təkrarları"
    ))

    # 2. Şəhər adlarının standartlaşdırılması (NFC + strip + lower + map)
    orig_city = customers["city"].copy()
    customers["city"] = (
        customers["city"]
        .map(lambda s: unicodedata.normalize("NFC", str(s)))
        .str.strip()
        .str.lower()
        .map(CITY_MAP)
    )
    log.append((
        "customers: şəhər standartlaşdırılması",
        len(customers), len(customers), int((orig_city != customers["city"]).sum()),
        "Ardıcıllıq: 11 variant -> 4 vahid şəhər adı"
    ))

    # 3. Telefon formatının standartlaşdırılması (+994 XX XXXXXXX)
    orig_phone = customers["phone"].copy()
    digits = (
        customers["phone"]
        .str.replace(r"\D", "", regex=True)
        .str.replace(r"^(994|0)", "", regex=True)
    )
    customers["phone"] = "+994 " + digits.str[:2] + " " + digits.str[2:]
    log.append((
        "customers: telefon standartlaşdırılması",
        len(customers), len(customers), int((orig_phone != customers["phone"]).sum()),
        "Ardıcıllıq: vahid +994 XX XXXXXXX formatı"
    ))

    # 4. Boş email yoxlanışı (sətirlər saxlanılır)
    missing_email = int(customers["email"].isna().sum())
    log.append((
        "customers: boş email saxlanıldı",
        len(customers), len(customers), missing_email,
        "Tamlıq: email gəlir analizinə təsir etmir"
    ))

    return customers
def clean_orders_basic(orders: pd.DataFrame, log: list) -> pd.DataFrame:
    # 1. Tam dublikat sifarişlərin silinməsi
    before = len(orders)
    orders = orders.drop_duplicates(keep="first").copy()
    log.append((
        "orders: dublikatların silinməsi",
        before, len(orders), before - len(orders),
        "Unikallıq: tam dublikat sətirlər"
    ))

    # 2. Status standartlaşdırılması ('Completed' -> 'completed')
    orig_status = orders["status"].copy()
    orders["status"] = orders["status"].str.strip().str.lower()
    log.append((
        "orders: status standartlaşdırılması",
        len(orders), len(orders), int((orig_status != orders["status"]).sum()),
        "Ardıcıllıq: 'Completed' -> 'completed'"
    ))

    return orders
def clean_orders_values(orders: pd.DataFrame, log: list) -> pd.DataFrame:
    # 1. Boş (N/A) məbləğlərin silinməsi
    before = len(orders)
    orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
    orders = orders.dropna(subset=["amount"]).copy()
    log.append((
        "orders: boş (N/A) məbləğlərin silinməsi",
        before, len(orders), before - len(orders),
        "Tamlıq: məbləği olmayan sifariş gəlir hesabına qatıla bilməz"
    ))

    # 2. Mənfi məbləğlərin silinməsi
    before = len(orders)
    orders = orders[orders["amount"] > 0].copy()
    log.append((
        "orders: mənfi məbləğlərin silinməsi",
        before, len(orders), before - len(orders),
        "Düzgünlük: sifariş məbləği <= 0 ola bilməz"
    ))

    # 3. Ekstremal outlier-lərin silinməsi (> 1000)
    before = len(orders)
    orders = orders[orders["amount"] <= 1000].copy()
    log.append((
        "orders: ekstremal outlier-lərin silinməsi (>1000)",
        before, len(orders), before - len(orders),
        "Dəqiqlik: 500x xətalı məbləğlər (1475-116215 aralığı)"
    ))

    # 4. Gələcək tarixlərin silinməsi (> 2026-12-31)
    before = len(orders)
    orders["order_date"] = pd.to_datetime(orders["order_date"], format="%d.%m.%Y", errors="coerce")
    orders = orders[orders["order_date"] <= "2026-12-31"].copy()
    log.append((
        "orders: gələcək tarixlərin silinməsi (>2026)",
        before, len(orders), before - len(orders),
        "Vaxtında olma: 15.03.2027 gələcək tarix xətası"
    ))

    return orders
def merge_data(orders: pd.DataFrame, customers: pd.DataFrame, log: list) -> pd.DataFrame:
    before = len(orders)
    merged = pd.merge(
        orders,
        customers,
        on="customer_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )
    print("\nMerge indicator paylanması:\n", merged["_merge"].value_counts())

    orphan_cnt = int((merged["_merge"] == "left_only").sum())
    df = merged[merged["_merge"] == "both"].drop(columns=["_merge"]).copy()
    log.append((
        "merge: müştərisi tapılmayan sifarişlərin silinməsi",
        before, len(df), orphan_cnt,
        "Düzgünlük: customers cədvəlində olmayan customer_id (2122-2151)"
    ))
    return df

def check_duplicate_customer_impact(orders: pd.DataFrame, customers_raw: pd.DataFrame, clean_df: pd.DataFrame):
    comp_clean = clean_df[clean_df["status"] == "completed"]
    comp_orders = orders[orders["status"] == "completed"]
    merged_dup = pd.merge(comp_orders, customers_raw, on="customer_id", how="inner")

    rev_clean = comp_clean["amount"].sum()
    rev_dup = merged_dup["amount"].sum()
    diff = rev_dup - rev_clean
    print(f"\n[Maraqlı sual] Dublikat müştərilərin gəlirə təsiri:")
    print(f"  Təmiz cəmi gəlir: {rev_clean:.2f} ({len(comp_clean)} sətir)")
    print(f"  Dublikatlarla gəlir: {rev_dup:.2f} ({len(merged_dup)} sətir)")
    print(f"  Süni artım: +{diff:.2f} (+{diff / rev_clean * 100:.2f}%)")


def run_analytics(df: pd.DataFrame):
    completed = df[df["status"] == "completed"].copy()
    completed["month"] = completed["order_date"].dt.month

    # 4(a) Şəhər x Ay gəlir pivot cədvəli
    pivot = completed.pivot_table(
        index="city", columns="month", values="amount", aggfunc="sum"
    ).round(2)
    print("\n=== 4(a) ŞƏHƏR x AY GƏLİR PİVOT CƏDVƏLİ (COMPLETED) ===")
    print(pivot.to_string())

    # 4(b) Müştərinin 1-ci və 2-ci sifarişi arasındakı günlərin medianası
    ordered = df.sort_values(["customer_id", "order_date", "order_id"])
    ordered["rank"] = ordered.groupby("customer_id").cumcount() + 1
    first_two = ordered[ordered["rank"].isin([1, 2])].pivot(
        index="customer_id", columns="rank", values="order_date"
    ).dropna()
    median_all = (first_two[2] - first_two[1]).dt.days.median()

    comp_ord = completed.sort_values(["customer_id", "order_date", "order_id"])
    comp_ord["rank"] = comp_ord.groupby("customer_id").cumcount() + 1
    first_two_comp = comp_ord[comp_ord["rank"].isin([1, 2])].pivot(
        index="customer_id", columns="rank", values="order_date"
    ).dropna()
    median_comp = (first_two_comp[2] - first_two_comp[1]).dt.days.median()

    print(f"\n=== 4(b) 1-Cİ VƏ 2-Cİ SİFARİŞ ARASI MEDİAN GÜN ===")
    print(f"  Bütün təmizlənmiş sifarişlər üzrə: {median_all:.1f} gün")
    print(f"  Yalnız completed sifarişlər üzrə:  {median_comp:.1f} gün")

    # 4(c) Gəlirin ən çox olduğu ay və şəhər
    rev_month = completed.groupby("month")["amount"].sum().round(2)
    rev_city = completed.groupby("city")["amount"].sum().round(2)
    top_cell = pivot.stack().idxmax()

    print(f"\n=== 4(c) ƏN ÇOX GƏLİR ===")
    print(f"  Ən çox gəlirli ay:    {rev_month.idxmax()}-ci ay ({rev_month.max():.2f})")
    print(f"  Ən çox gəlirli şəhər: {rev_city.idxmax()} ({rev_city.max():.2f})")
    print(f"  Ən yüksək xana:       {top_cell} ({pivot.stack().max():.2f})")

def main():
    log = []
    customers_raw = pd.read_json(CUSTOMERS_FILE, lines=True)
    orders_raw = pd.read_csv(ORDERS_FILE)

    customers = clean_customers(customers_raw, log)
    orders = clean_orders_basic(orders_raw, log)
    orders = clean_orders_values(orders, log)
    df = merge_data(orders, customers, log)

    check_duplicate_customer_impact(orders, customers_raw, df)
    run_analytics(df)

    log_df = pd.DataFrame(log, columns=["addım", "əvvəl_sətir", "sonra_sətir", "təsir_edən_sətir", "səbəb"])
    log_df.to_csv("cleaning_log.csv", index=False)

if __name__ == "__main__":
    main()