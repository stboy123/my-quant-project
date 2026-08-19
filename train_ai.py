import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import xgboost as xgb
import time
import json # THÊM VÀO: Thư viện để đóng gói kết quả cho Web đọc

print("1. CPU Xeon đang tải và nhào nặn dữ liệu...")
# Kết nối kho SSD
db_url = 'postgresql://admin:quant_password@localhost:5432/trading_data'
engine = create_engine(db_url)
df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)
df.set_index("Date", inplace=True)

# KỸ THUẬT ĐẶC TRƯNG (Feature Engineering) - Dạy AI cách nhìn thị trường
# Tạo các biến số (features) để AI học
df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
df['Volatility_5d'] = df['Log_Return'].rolling(window=5).std() # Biến động 5 ngày
df['SMA_10'] = df['Close'].rolling(window=10).mean()          # Trung bình giá 10 ngày
df['Volume_Change'] = df['Volume'].pct_change()               # Đột biến khối lượng

# MỤC TIÊU DỰ BÁO (Target)
# Nếu giá đóng cửa ngày mai CAO HƠN hôm nay -> Nhãn 1 (Tăng)
# Nếu thấp hơn hoặc bằng -> Nhãn 0 (Giảm)
df['Target'] = (df['Close'].shift(-1) > df['Close']).astype(int)

# Dọn dẹp dữ liệu rác (loại bỏ các dòng có giá trị NaN do tính toán rolling)
df.dropna(inplace=True)

# Tách dữ liệu: 80% để Học (Train), 20% để Thi (Test)
features = ['Log_Return', 'Volatility_5d', 'SMA_10', 'Volume_Change']
X = df[features]
y = df['Target']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)

print(f"Kích thước tập huấn luyện: {len(X_train)} ngày.")
print(f"Kích thước tập kiểm tra: {len(X_test)} ngày.")

# ĐẨY SANG CARD ĐỒ HỌA (CUDA)
print("\n2. Đang kích hoạt lõi CUDA trên GPU NVIDIA để huấn luyện...")
start_time = time.time()

# Cấu hình XGBoost chạy bằng sức mạnh GPU
model = xgb.XGBClassifier(
    n_estimators=100,         # Tạo 100 cây quyết định
    learning_rate=0.1,        # Tốc độ học
    max_depth=5,              # Độ sâu của cây
    tree_method='hist',       # Thuật toán tạo cây hiện đại
    device='cuda',            # Bắt buộc ép chạy qua Card đồ họa NVIDIA
    random_state=42
)

model.fit(X_train, y_train)
end_time = time.time()

print(f"Hoàn tất huấn luyện AI trong {end_time - start_time:.4f} giây! (Nhanh như chớp nhờ CUDA)")

# NGHIỆM THU MÔ HÌNH
print("\n3. Báo cáo Năng lực Dự báo của AI:")
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"Độ chính xác (Accuracy) trên tập dữ liệu chưa từng thấy: {accuracy * 100:.2f}%\n")

# AI ĐÁNH GIÁ MỨC ĐỘ QUAN TRỌNG CỦA CÁC CHỈ SỐ
importance = model.feature_importances_
print("AI cho rằng các yếu tố sau quyết định việc giá Tăng/Giảm:")
for i, feature in enumerate(features):
    print(f"- {feature}: {importance[i] * 100:.2f}%")

# =====================================================================
# ĐOẠN MÃ ĐƯỢC THÊM MỚI: XUẤT KẾT QUẢ CHO TRANG WEB (MI BOX) ĐỌC
# =====================================================================
print("\n4. Đang lưu kết quả để chuyển lên bảng điều khiển...")

# Lấy dự báo cho ngày tiếp theo (dòng cuối cùng của tập test)
next_day_prediction = "TĂNG 🚀" if y_pred[-1] == 1 else "GIẢM 📉"

# Đóng gói dữ liệu lại thành format từ điển (dictionary)
ai_results = {
    "accuracy": round(accuracy * 100, 2),
    "prediction": next_day_prediction
}

# Xuất file json
with open("/home/loc/my_quant_project/ai/ai_result.json", "w", encoding="utf-8") as f:
    json.dump(ai_results, f)

print("✅ Đã lưu thành công kết quả dự báo ra file ai_result.json!")
