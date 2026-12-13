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
def main():
    log = []
    customers_raw = pd.read_json(CUSTOMERS_FILE, lines=True)
    orders_raw = pd.read_csv(ORDERS_FILE)

    customers = clean_customers(customers_raw, log)
    orders = clean_orders_basic(orders_raw, log)
    orders = clean_orders_values(orders, log)

    log_df = pd.DataFrame(log, columns=["addım", "əvvəl_sətir", "sonra_sətir", "təsir_edən_sətir", "səbəb"])
    log_df.to_csv("cleaning_log.csv", index=False)

    print("Orders shape (tam təmizlənmiş):", orders.shape)
    print("Amount min/max:", orders["amount"].min(), "/", orders["amount"].max())
    print("Date min/max:", orders["order_date"].min().date(), "/", orders["order_date"].max().date())
    print("\nCleaning log:\n", log_df.to_string(index=False))

if __name__ == "__main__":
    main()