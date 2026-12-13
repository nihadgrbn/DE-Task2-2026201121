import pandas as pd

SID = 2026201121
orders = pd.read_csv(f"orders_{SID}.csv")
customers = pd.read_json(f"customers_{SID}.jsonl", lines=True)

print("=== ORDERS ===")
print("Shape:", orders.shape)
print(orders.info())
print("\nisna().sum():\n", orders.isna().sum())
print("\nstatus value_counts():\n", orders["status"].value_counts(dropna=False))
print("\nTəsadüfi 15 sətir (sample):\n", orders.sample(15, random_state=1))
print("\ndescribe(include='all'):\n", orders.describe(include="all"))

print("\n=== CUSTOMERS ===")
print("Shape:", customers.shape)
print(customers.info())
print("\nisna().sum():\n", customers.isna().sum())
print("\ncity value_counts():\n", customers["city"].value_counts(dropna=False))
print("\nTəsadüfi 15 sətir (sample):\n", customers.sample(15, random_state=1))