import yfinance as yf
from sqlalchemy import create_engine

db_url = 'postgresql://admin:quant_password@localhost:5432/trading_data'
engine = create_engine(db_url)

print("Đang kết nối API và kéo dữ liệu Apple (AAPL)...")
df = yf.download('AAPL', period='1y', interval='1d')
df = df.dropna()

# --- BƯỚC LÀM SẠCH MỚI ---
# 1. Gọt bỏ tầng tên cổ phiếu ('AAPL') thừa thãi trên tiêu đề cột
if hasattr(df.columns, 'droplevel'):
    df.columns = df.columns.droplevel(1)

# 2. Rút cột Ngày (Date) từ vị trí Index ra thành một cột bình thường
df = df.reset_index()
# -------------------------

print("Đang đóng gói và chuẩn hóa vào PostgreSQL...")
# Thêm tham số index=False để không lưu các số thứ tự 0, 1, 2 thừa thãi vào SQL
df.to_sql('stock_aapl', engine, if_exists='replace', index=False)

print("Hoàn tất! Dữ liệu đã sạch sẽ và nằm an toàn trong kho SSD.")
