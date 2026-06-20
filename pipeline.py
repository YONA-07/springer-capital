import pandas as pd
import pytz
import os
from datetime import datetime

# ─────────────────────────────────────────────
# STEP 1: LOAD DATA
# ─────────────────────────────────────────────

print("Loading data...")

lead_logs          = pd.read_csv("data/lead_logs.csv")
paid_transactions  = pd.read_csv("data/paid_transactions.csv")
referral_rewards   = pd.read_csv("data/referral_rewards.csv")
user_logs          = pd.read_csv("data/user_logs.csv")
user_referral_logs = pd.read_csv("data/user_referral_logs.csv")
user_referral_statuses = pd.read_csv("data/user_referral_statuses.csv")
user_referrals     = pd.read_csv("data/user_referrals.csv")

print("Data loaded successfully!")

# ─────────────────────────────────────────────
# STEP 2: DATA CLEANING
# ─────────────────────────────────────────────

print("\nCleaning data...")

# Convert all timestamp columns to datetime (UTC)
def parse_timestamps(df, cols):
    for col in cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], utc=True, errors='coerce')
    return df

user_referrals     = parse_timestamps(user_referrals,     ["referral_at", "updated_at"])
user_referral_logs = parse_timestamps(user_referral_logs, ["created_at"])
user_logs          = parse_timestamps(user_logs,          ["membership_expired_date"])
paid_transactions  = parse_timestamps(paid_transactions,  ["transaction_at"])
lead_logs          = parse_timestamps(lead_logs,          ["created_at"])

# Apply Title Case to string columns (except club names)
def initcap_strings(df, exclude_cols=[]):
    for col in df.select_dtypes(include='object').columns:
        if col not in exclude_cols:
            df[col] = df[col].astype(str).str.strip().str.title()
    return df

user_logs      = initcap_strings(user_logs,     exclude_cols=["homeclub", "timezone_homeclub"])
user_referrals = initcap_strings(user_referrals, exclude_cols=["referral_id", "referrer_id", 
                                                                "referee_id", "transaction_id"])

print("Data cleaned!")

# ─────────────────────────────────────────────
# STEP 3: DATA PROCESSING
# ─────────────────────────────────────────────

print("\n Processing data...")

# Convert UTC timestamps to local time using timezone column
def convert_to_local(df, timestamp_col, timezone_col):
    def apply_tz(row):
        if pd.isnull(row[timestamp_col]) or pd.isnull(row[timezone_col]):
            return row[timestamp_col]
        try:
            tz = pytz.timezone(str(row[timezone_col]))
            return row[timestamp_col].astimezone(tz).replace(tzinfo=None)
        except Exception:
            return row[timestamp_col]
    df[timestamp_col] = df.apply(apply_tz, axis=1)
    return df

# Convert transaction timestamps to local time
paid_transactions = convert_to_local(paid_transactions, "transaction_at", "timezone_transaction")

# Convert lead timestamps to local time
lead_logs = convert_to_local(lead_logs, "created_at", "timezone_location")

# user_referrals has no timezone — join with user_logs to get it
user_referrals = user_referrals.merge(
    user_logs[["user_id", "timezone_homeclub"]],
    left_on="referrer_id", right_on="user_id", how="left"
).drop(columns=["user_id"])

user_referrals = convert_to_local(user_referrals, "referral_at", "timezone_homeclub")
user_referrals = convert_to_local(user_referrals, "updated_at",  "timezone_homeclub")
user_referrals = user_referrals.drop(columns=["timezone_homeclub"])

# Determine referral_source_category
def get_source_category(row):
    source = str(row.get("referral_source", ""))
    if "User Sign Up" in source:
        return "Online"
    elif "Draft Transaction" in source:
        return "Offline"
    elif "Lead" in source:
        match = lead_logs[lead_logs["lead_id"] == row["referee_id"]]
        if not match.empty:
            return match.iloc[0]["source_category"]
    return None

user_referrals["referral_source_category"] = user_referrals.apply(get_source_category, axis=1)

print("Data processed!")

# ─────────────────────────────────────────────
# STEP 4: JOIN ALL TABLES
# ─────────────────────────────────────────────

print("\n Joining tables...")

# Start with user_referrals as base
df = user_referrals.copy()

# Add referral status description
df = df.merge(
    user_referral_statuses[["id", "description"]].rename(
        columns={"id": "user_referral_status_id", "description": "referral_status"}),
    on="user_referral_status_id", how="left"
)

# Add reward info
df = df.merge(
    referral_rewards[["id", "reward_value"]].rename(
        columns={"id": "referral_reward_id"}),
    on="referral_reward_id", how="left"
)

# Add referrer info from user_logs
df = df.merge(
    user_logs[["user_id", "name", "phone_number", "homeclub",
               "membership_expired_date", "is_deleted"]].rename(
        columns={
            "user_id": "referrer_id",
            "name": "referrer_name",
            "phone_number": "referrer_phone_number",
            "homeclub": "referrer_homeclub"
        }),
    on="referrer_id", how="left"
)

# Add referral log info (reward granted timestamp)
user_referral_logs_clean = user_referral_logs.sort_values("created_at").drop_duplicates(
    subset=["user_referral_id"], keep="last"
)
df = df.merge(
    user_referral_logs_clean[["user_referral_id", "created_at", "is_reward_granted"]].rename(
        columns={"user_referral_id": "referral_id", "created_at": "reward_granted_at"}),
    on="referral_id", how="left"
)

# Add transaction info
df = df.merge(
    paid_transactions[["transaction_id", "transaction_status",
                       "transaction_at", "transaction_location", "transaction_type"]],
    on="transaction_id", how="left"
)

# Remove duplicates
df = df.drop_duplicates(subset=["referral_id"])

print(f"Tables joined! Total rows: {len(df)}")

# ─────────────────────────────────────────────
# STEP 5: FRAUD DETECTION
# ─────────────────────────────────────────────

print("\n Running fraud detection...")

def is_valid(row):
    status         = str(row.get("referral_status", ""))
    reward_value   = row.get("reward_value", None)
    txn_id         = row.get("transaction_id", None)
    txn_status     = str(row.get("transaction_status", ""))
    txn_type       = str(row.get("transaction_type", ""))
    txn_at         = row.get("transaction_at", None)
    referral_at    = row.get("referral_at", None)
    membership_exp = row.get("membership_expired_date", None)
    is_deleted     = row.get("is_deleted", True)
    reward_granted = row.get("is_reward_granted", False)

    has_reward = pd.notna(reward_value) and str(reward_value) not in ["nan", "None", "0"]
    has_txn    = pd.notna(txn_id) and str(txn_id) not in ["nan", "None"]

    # Convert membership_expired_date for comparison
    now = pd.Timestamp.now(tz=None)
    if pd.notna(membership_exp):
        membership_exp = pd.Timestamp(membership_exp).replace(tzinfo=None)

    # Convert timestamps for comparison
    if pd.notna(txn_at):
        txn_at = pd.Timestamp(txn_at).replace(tzinfo=None)
    if pd.notna(referral_at):
        referral_at = pd.Timestamp(referral_at).replace(tzinfo=None)

    # ── VALID Condition 1 ─────────────────────────────────────
    if (has_reward
        and "Berhasil" in status
        and has_txn
        and txn_status.upper() == "PAID"
        and txn_type.upper() == "NEW"
        and pd.notna(txn_at) and pd.notna(referral_at)
        and txn_at > referral_at
        and txn_at.month == referral_at.month
        and txn_at.year  == referral_at.year
        and (pd.isnull(membership_exp) or membership_exp > now)
        and str(is_deleted).lower() == "false"
        and str(reward_granted).lower() == "true"):
        return True

    # ── VALID Condition 2 ─────────────────────────────────────
    if status in ["Menunggu", "Tidak Berhasil"] and not has_reward:
        return True

    # ── INVALID Condition 1 ───────────────────────────────────
    if has_reward and "Berhasil" not in status:
        return False

    # ── INVALID Condition 2 ───────────────────────────────────
    if has_reward and not has_txn:
        return False

    # ── INVALID Condition 3 ───────────────────────────────────
    if (not has_reward and has_txn
        and txn_status.upper() == "PAID"
        and pd.notna(txn_at) and pd.notna(referral_at)
        and txn_at > referral_at):
        return False

    # ── INVALID Condition 4 ───────────────────────────────────
    if "Berhasil" in status and not has_reward:
        return False

    # ── INVALID Condition 5 ───────────────────────────────────
    if (pd.notna(txn_at) and pd.notna(referral_at)
        and txn_at < referral_at):
        return False

    return False

df["is_business_logic_valid"] = df.apply(is_valid, axis=1)

print(f" Fraud detection done!")
print(f" Valid rows:   {df['is_business_logic_valid'].sum()}")
print(f" Invalid rows: {(~df['is_business_logic_valid']).sum()}")

# ─────────────────────────────────────────────
# STEP 6: OUTPUT
# ─────────────────────────────────────────────

print("\n Saving report...")

df = df.reset_index(drop=True)
df.insert(0, "referral_details_id", range(101, 101 + len(df)))

output_cols = [
    "referral_details_id", "referral_id", "referral_source",
    "referral_source_category", "referral_at", "referrer_id",
    "referrer_name", "referrer_phone_number", "referrer_homeclub",
    "referee_id", "referee_name", "referee_phone", "referral_status",
    "reward_value", "transaction_id", "transaction_status",
    "transaction_at", "transaction_location", "transaction_type",
    "updated_at", "reward_granted_at", "is_business_logic_valid"
]

os.makedirs("output", exist_ok=True)
final = df[[col for col in output_cols if col in df.columns]]
final.to_csv("output/referral_report.csv", index=False)

print(f" Report saved! Total rows: {len(final)}")
print(f"\n Pipeline complete! Check output/referral_report.csv")