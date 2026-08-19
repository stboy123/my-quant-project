import pandas as pd
import numpy as np
from scipy.stats import norm
from sqlalchemy import create_engine
import json # Khai báo thêm thư viện json để xuất file

print("Đang tải dữ liệu từ nhà kho PostgreSQL...")

# 1. Kết nối cơ sở dữ liệu trên ổ SSD
db_url = 'postgresql://admin:quant_password@localhost:5432/trading_data'
engine = create_engine(db_url)
df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)
df.set_index("Date", inplace=True)

# 2. Tính toán Lợi suất Logarit (Động năng của giá)
df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
df.dropna(inplace=True)

# 3. Tính toán các thông số Mật độ Xác suất (PDF)
mu = df['Log_Return'].mean()
sigma = df['Log_Return'].std()

# 4. Đo lường ranh giới chuyển pha (Z-Score)
df['Z_Score'] = (df['Log_Return'] - mu) / sigma

# Lọc ra các điểm dị thường (Anomalies) nơi thị trường hỗn loạn
# Z-score > 3 hoặc < -3 (Nằm ngoài 99.7% của phân phối chuẩn)
anomalies = df[np.abs(df['Z_Score']) > 3]

# 5. In báo cáo thống kê
print("\n=== BÁO CÁO PHÂN TÍCH VẬT LÝ KINH TẾ (AAPL) ===")
print(f"Tổng số ngày giao dịch đã phân tích: {len(df)}")
print(f"Giá trị kỳ vọng (Mu): {mu:.6f}")
print(f"Độ biến động (Sigma): {sigma:.6f}")
print(f"Số điểm chuyển pha / dị thường phát hiện: {len(anomalies)}")

print("\n--- CHI TIẾT 5 NGÀY DỊ THƯỜNG GẦN NHẤT ---")
# Chỉ hiển thị các cột quan trọng
print(anomalies[['Close', 'Log_Return', 'Z_Score']].tail(5))

# 6. Xuất JSON cho web
print("\n6. Đang xuất file JSON cho Website...")
output_data = {
    "mu": round(mu, 6),
    "sigma": round(sigma, 6),
    "so_di_thuong": len(anomalies)
}
with open("/home/loc/my_quant_project/econo_result.json", "w", encoding="utf-8") as f:
    json.dump(output_data, f, ensure_ascii=False, indent=4)
    
print("✅ Đã xuất báo cáo Vật lý Kinh tế ra file econo_result.json thành công!")
