import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from hmmlearn.hmm import GaussianHMM
import json
import warnings
warnings.filterwarnings("ignore")

print("--- CHẠY MÔ HÌNH HMM ---")
engine = create_engine('postgresql://admin:quant_password@localhost:5432/trading_data')
df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)

returns = np.log(df['Close'] / df['Close'].shift(1)).dropna().values

# Cấu hình tìm kiếm 2 trạng thái ẩn
hmm_model = GaussianHMM(n_components=2, covariance_type="full", n_iter=1000, random_state=42)
hmm_model.fit(returns.reshape(-1, 1))
hidden_states = hmm_model.predict(returns.reshape(-1, 1))

current_state = hidden_states[-1]

# Phân loại trạng thái nào là Bull, trạng thái nào là Bear dựa trên lợi suất
state_0_mean = returns[hidden_states == 0].mean()
state_1_mean = returns[hidden_states == 1].mean()

bull_state = 0 if state_0_mean > state_1_mean else 1
pha_thi_truong = "PHA BÒ (BULL) 🐂" if current_state == bull_state else "PHA GẤU (BEAR) 🐻"

hmm_vote = "TĂNG" if current_state == bull_state else "GIẢM"
output_data = {
    "model": "HMM",
    "pha_thi_truong": pha_thi_truong,
    "prediction": hmm_vote
}
with open("/home/loc/my_quant_project/hmm_result.json", "w", encoding="utf-8") as f:
    json.dump(output_data, f, ensure_ascii=False, indent=4)
print(f"✅ HMM hoàn tất! Nhận diện: {pha_thi_truong}")
