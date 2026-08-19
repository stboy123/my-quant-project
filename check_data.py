import pandas as pd
from sqlalchemy import create_engine
import json # Khai báo thêm thư viện json để xuất file

# 1. Kết nối lại vào "Nhà kho"
db_url = 'postgresql://admin:quant_password@localhost:5432/trading_data'
engine = create_engine(db_url)

print("Đang gõ cửa PostgreSQL...")

# 2. Câu lệnh SQL: Lấy tất cả các cột từ bảng 'stock_aapl', 
# sắp xếp theo Ngày (Date) giảm dần, và chỉ lấy 5 ngày mới nhất.
query = 'SELECT * FROM stock_aapl ORDER BY "Date" DESC LIMIT 5'

# 3. Đọc dữ liệu từ DB thẳng vào bộ nhớ tạm (Pandas DataFrame)
df = pd.read_sql(query, engine)

# Đảm bảo cột Date ở định dạng chuẩn thời gian để lát nữa dùng hàm strftime không bị lỗi
df['Date'] = pd.to_datetime(df['Date'])

# 4. In ra màn hình để kiểm chứng
print("\n=== 5 NGÀY GIAO DỊCH GẦN NHẤT CỦA APPLE ===")
print(df.to_string(index=False))
print("===========================================\n")

# 5. Xuất JSON cho web
print("5. Đang xuất file JSON cho Website...")
if not df.empty:
    output_data = {
        "ngay_moi_nhat": str(df['Date'].iloc[0].strftime('%Y-%m-%d')),
        "gia_moi_nhat": float(df['Close'].iloc[0])
    }
    with open("/home/loc/my_quant_project/check_result.json", "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=4)
    print("✅ Đã xuất báo cáo Check Data ra file check_result.json thành công!")
else:
    print("❌ Dữ liệu trống, không thể xuất file JSON.")
