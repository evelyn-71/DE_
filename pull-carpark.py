
from datetime import datetime, timedelta, timezone
import requests   
import io
import pandas as pd
import json
from pathlib import Path


# MARK: EXTRACT
 
# import api
URL = "https://api.data.gov.sg/v1/transport/carpark-availability"
SGT = timezone(timedelta(hours=8))

params = {"date_time": datetime.now(SGT).strftime("%Y-%m-%dT%H:%M:%S")}

response = requests.get(URL, params=params, timeout=10) # 'response' = HTTP response object
print(response.status_code) # check what is the response code.
 
# to put the response into an obj
data = response.json() # .json() converts JSON response to Python obj
print(type(data))

# to save a copy of the raw data
Path("data/raw").mkdir(parents=True, exist_ok=True)
stamp = datetime.now(SGT).strftime("%Y%m%d_%H%M%S")
with open(f"data/raw/carpark_{stamp}.json", "w") as f:json.dump(data, f)

#MARK: Inspect data
# inspect the structure of the data
print(json.dumps(data, indent=4)) 

print(data)
print(data.keys())
print(data["items"][0]) # the first item in the 'items' list


data["items"][0]["carpark_data"][0]["carpark_info"][0] # the first parking lot info of first carpark of the first item in 'items'
data["items"][0]["carpark_data"][2]["carpark_info"][0] # the third parking lot info of first carpark of the first item in 'items'


# MARK: TRANSFORM
# turn into Pandas dataframe

rows = []

for item in data["items"]:
    for carpark in item["carpark_data"]:
        for info in carpark["carpark_info"]:
            row = {
                "timestamp": item["timestamp"],
                "carpark_number": carpark["carpark_number"],
                "update_datetime": carpark["update_datetime"],
                "lot_type": info["lot_type"],
                "lots_available": info["lots_available"],
                "total_lots": info["total_lots"],
            }
            rows.append(row)

print(rows)

df = pd.DataFrame(rows)

print(df.shape)

# read in 'reference' file 
info = pd.read_csv("data/reference/HDBCarparkInformation.csv")

print(info.shape)      # (rows, columns)
print(info.columns)    # the column names
print(info.head())     # first 5 rows

print(info["car_park_no"].is_unique) # True

# merge the 'info' with df
combined = df.merge(
    info,
    left_on="carpark_number",    
    right_on="car_park_no",     
    how="left",
    indicator=True,
)

print(combined.shape)
print(combined.head())

# MARK: Data quality

# Each rule is True when a row is BAD
rule_too_many = combined["lots_available"] > combined["total_lots"]
rule_no_lots  = combined["total_lots"] <= 0
rule_negative = combined["lots_available"] < 0
rule_missing  = combined[["carpark_number", "lot_type",
                          "lots_available", "total_lots"]].isna().any(axis=1)
rule_dupe     = combined.duplicated(
    subset=["timestamp", "carpark_number", "lot_type"], keep=False
)
rule_unmatched = combined["_merge"] == "left_only"

rules = {
    "lots_available > total_lots": rule_too_many,
    "total_lots <= 0": rule_no_lots,
    "negative lots_available": rule_negative,
    "missing key values": rule_missing,
    "duplicate keys": rule_dupe,
    "no match in carpark info": rule_unmatched,
}

print("---- data quality report ----")
for name, rule in rules.items():
    print(f"{name}: {rule.sum()} rows")
    
serious_bad = rule_too_many | rule_no_lots | rule_negative | rule_missing | rule_dupe

bad  = combined[serious_bad]
good = combined[~serious_bad]

print("good rows:", len(good), " bad rows:", len(bad))

# Keep a record of the bad rows so you can inspect them later
Path("data/rejects").mkdir(parents=True, exist_ok=True)
if len(bad) > 0:
    bad.to_csv(f"data/rejects/rejects_{stamp}.csv", index=False)
    
bad_share = len(bad) / len(combined)
if bad_share > 0.05:
    raise ValueError(f"{bad_share:.1%} of rows failed checks. Stopping.")