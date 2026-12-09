import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_dummy_candles(start_date, days):
    data = []
    interval = timedelta(minutes=15)

    for d in range(days):
        date = pd.to_datetime(start_date) + timedelta(days=d)
        time = datetime(date.year, date.month, date.day, 9, 15)

        for _ in range(26):  # 9:15 AM to 3:30 PM = 26 candles per day
            open_price = np.random.uniform(100, 200)
            high = open_price + np.random.uniform(0.5, 2)
            low = open_price - np.random.uniform(0.5, 2)
            close = np.random.uniform(low, high)
            volume = np.random.randint(10000, 50000)

            data.append([time, round(open_price, 2), round(high, 2),
                         round(low, 2), round(close, 2), volume])

            time += interval

    df = pd.DataFrame(data, columns=['Date', 'Open', 'High', 'Low', 'Close', 'Volume'])
    return df

if __name__ == "__main__":
    df = generate_dummy_candles(start_date="2025-08-01", days=10)
    df.to_csv("data.csv", index=False)
    print("✅ Dummy candle data generated as data.csv")
