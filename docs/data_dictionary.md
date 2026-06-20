# Data Dictionary — Referral Report
### For Business Users (Non-Technical)

| Column Name | What It Means | Example |
|---|---|---|
| referral_details_id | Unique row number for this report | 101 |
| referral_id | Unique ID for each referral event | 9331c8f1... |
| referral_source | How the referral was made | User Sign Up |
| referral_source_category | Online or Offline referral | Online |
| referral_at | Date and time referral was created | 2024-05-01 12:00:00 |
| referrer_id | Unique ID of the person who referred | 2c71c5d6... |
| referrer_name | Full name of the person who referred | John Doe |
| referrer_phone_number | Phone number of the referrer | 081234567890 |
| referrer_homeclub | Home club of the referrer | PERMATA HIJAU |
| referee_id | Unique ID of the new user referred | f1234abc... |
| referee_name | Full name of the new user | Jane Doe |
| referee_phone | Phone number of the new user | 089876543210 |
| referral_status | Whether referral succeeded or not | Berhasil |
| reward_value | Reward given for the referral | 30 days |
| transaction_id | Unique ID of the payment transaction | 1d1eb8a9... |
| transaction_status | Whether payment was made | PAID |
| transaction_at | Date and time of the transaction | 2024-05-15 10:00:00 |
| transaction_location | Where the transaction happened | BENHIL |
| transaction_type | Type of transaction | NEW |
| updated_at | Last time this referral was updated | 2024-05-20 12:00:00 |
| reward_granted_at | When the reward was given to referee | 2024-05-25 14:00:00 |
| is_business_logic_valid | TRUE = legitimate, FALSE = potential fraud | TRUE |