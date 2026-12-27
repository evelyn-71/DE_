
from datetime import datetime, timedelta, timezone
import requests   
import io
import pandas as pd
import json

URL = "https://api.data.gov.sg/v1/transport/carpark-availability"
SGT = timezone(timedelta(hours=8))

params = {
    "date_time": datetime.now(SGT).strftime("%Y-%m-%dT%H:%M:%S")
}

response = requests.get(URL, params=params, timeout=10) # 'response' = HTTP response object

data = response.json() # .json() converts JSON response to Python obj

# inspect the structure of the data
print(json.dumps(data, indent=4)) 

print(data)
print(data.keys())
print(data["items"][0]) # the first item in the 'items' list


data["items"][0]["carpark_data"][0]["carpark_info"][0] # the first parking lot info of first carpark of the first item in 'items'
data["items"][0]["carpark_data"][2]["carpark_info"][0] # the third parking lot info of first carpark of the first item in 'items'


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

print(df)
 