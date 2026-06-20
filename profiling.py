import pandas as pd
import os

# All 7 table CSV files
files = {
    "lead_logs": "data/lead_logs.csv",
    "paid_transactions": "data/paid_transactions.csv",
    "referral_rewards": "data/referral_rewards.csv",
    "user_logs": "data/user_logs.csv",
    "user_referral_logs": "data/user_referral_logs.csv",
    "user_referral_statuses": "data/user_referral_statuses.csv",
    "user_referrals": "data/user_referrals.csv",
}

os.makedirs("profiling", exist_ok=True)

for table_name, path in files.items():
    df = pd.read_csv(path)

    profile = pd.DataFrame({
        "column_name": df.columns,
        "data_type": df.dtypes.values,
        "null_count": df.isnull().sum().values,
        "distinct_value_count": df.nunique().values,
        "total_rows": len(df),
        "percentage_populated": (
            (len(df) - df.isnull().sum()) / len(df) * 100
        ).values.round(2)
    })

    profile.to_csv(f"profiling/{table_name}_profile.csv", index=False)
    print(f" Profiled: {table_name} — {len(df)} rows, {len(df.columns)} columns")

print("\n All tables profiled! Check the /profiling folder.")