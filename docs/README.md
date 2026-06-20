# Springer Capital — Referral Program Data Pipeline
## Project Overview
This project processes referral program data to identify and flag
potentially fraudulent referral rewards using business logic validation.
## Project Structure
## Requirements
- Docker Desktop
- Python 3.10+
- pandas, pytz, openpyxl

## How to Run

### Option 1 — Run with Docker (Recommended)

#### Step 1: Build the Docker image
```bash
docker build -t springer-pipeline .
```

#### Step 2: Run the container
```bash
docker run -v $(pwd)/output:/app/output -v $(pwd)/data:/app/data springer-pipeline
```

#### Step 3: Find your report
The final report will be saved to:

### Option 2 — Run with Python directly

#### Step 1: Install dependencies
```bash
pip install -r requirements.txt
```

#### Step 2: Run profiling
```bash
python3 profiling.py
```

#### Step 3: Run pipeline
```bash
python3 pipeline.py
```

## What the Pipeline Does
1. Loads all 7 CSV files
2. Cleans and standardises the data
3. Converts UTC timestamps to local timezones
4. Joins all tables together
5. Detects potentially fraudulent referrals
6. Outputs a report with 46 rows

## Output Report
The final report is saved to `output/referral_report.csv`
It contains 46 rows with a column `is_business_logic_valid`
- TRUE = legitimate referral
- FALSE = potential fraud

## Notes
- Never put credentials in the script
- All timestamps are converted from UTC to local time
- Club names are kept in original format (not title cased)