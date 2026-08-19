import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from statsmodels.tsa.arima.model import ARIMA
import json
import warnings
warnings.filterwarnings("ignore")

print("--- CHẠY MÔ HÌNH ARIMA ---")
engine = create_engine('postgresql://admin:quant_password@localhost:5432/trading_data')
df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)

close_prices = df['Close'].values
last_price = close_prices[-1]

# Cấu hình ARIMA(5,1,0): Nhìn lại 5 ngày, tính sai phân 1 lần
model = ARIMA(close_prices, order=(5, 1, 0))
model_fit = model.fit()
forecast = model_fit.forecast(steps=1)[0]

trend = "TĂNG" if forecast > last_price else "GIẢM"

output_data = {
    "gia_hien_tai": round(last_price, 2),
    "gia_du_bao": round(forecast, 2),
    "prediction": trend
}
with open("/home/loc/my_quant_project/arima_result.json", "w", encoding="utf-8") as f:
    json.dump(output_data, f, ensure_ascii=False, indent=4)
print(f"✅ ARIMA hoàn tất! Dự báo: {trend} (Mục tiêu: {forecast:.2f} USD)")






