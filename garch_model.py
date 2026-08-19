import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from arch import arch_model
import json
import warnings
warnings.filterwarnings("ignore")

print("--- CHẠY MÔ HÌNH GARCH ---")
engine = create_engine('postgresql://admin:quant_password@localhost:5432/trading_data')
df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)

# GARCH cần dữ liệu biến động phần trăm để dễ hội tụ
returns = np.log(df['Close'] / df['Close'].shift(1)).dropna().values * 100

garch = arch_model(returns, vol='Garch', p=1, q=1)
garch_fit = garch.fit(disp='off')
garch_forecast = garch_fit.forecast(horizon=1)

predicted_volatility = np.sqrt(garch_forecast.variance.values[-1, :][0])
mean_volatility = np.std(returns)

# Nếu biến động dự báo cao gấp rưỡi mức trung bình -> Cảnh báo
status = "RỦI RO CAO ⚠️" if predicted_volatility > (mean_volatility * 1.5) else "AN TOÀN 🟢"

# Thêm dòng này để phiên dịch trạng thái sang lá phiếu
garch_vote = "GIẢM" if "RỦI RO" in status else "TĂNG"

output_data = {
    "model": "GARCH",
    "do_bien_dong_du_bao": round(predicted_volatility, 4),
    "trang_thai_rui_ro": status,
    "prediction": garch_vote
}
with open("/home/loc/my_quant_project/garch_result.json", "w", encoding="utf-8") as f:
    json.dump(output_data, f, ensure_ascii=False, indent=4)
print(f"✅ GARCH hoàn tất! Trạng thái: {status}")
