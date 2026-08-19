# Vá lỗi tương thích cho Python 3.10+
import collections
import collections.abc
collections.Iterable = collections.abc.Iterable

import backtrader as bt
import pandas as pd
import numpy as np
import xgboost as xgb
from sqlalchemy import create_engine
import json # Khai báo thêm thư viện json

print("1. Đang nạp dữ liệu từ kho và huấn luyện nhanh AI (XGBoost)...")
# --- KẾT NỐI VÀ CHUẨN BỊ DỮ LIỆU ---
engine = create_engine('postgresql://admin:quant_password@localhost:5432/trading_data')
df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)
df['Date'] = pd.to_datetime(df['Date'])
df.set_index('Date', inplace=True)

# Kỹ thuật đặc trưng (Giống hệt bước 4)
df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
df['Volatility_5d'] = df['Log_Return'].rolling(window=5).std()
df['SMA_10'] = df['Close'].rolling(window=10).mean()
df['Volume_Change'] = df['Volume'].pct_change()
df['Target'] = (df['Close'].shift(-1) > df['Close']).astype(int)
df.dropna(inplace=True)

# CẮT DỮ LIỆU: 80% để Học, 20% để Thi (Backtest)
split_idx = int(len(df) * 0.8)
train_df = df.iloc[:split_idx]
test_df = df.iloc[split_idx:].copy()

# Huấn luyện AI trên 80% dữ liệu cũ
features = ['Log_Return', 'Volatility_5d', 'SMA_10', 'Volume_Change']
model = xgb.XGBClassifier(n_estimators=100, max_depth=5, learning_rate=0.1, random_state=42)
model.fit(train_df[features], train_df['Target'])

# Yêu cầu AI dự báo (Tạo tín hiệu) cho 20% dữ liệu tương lai
test_df['Signal'] = model.predict(test_df[features])

print("2. Đang khởi động sàn giao dịch ảo Backtrader...")
# --- TẠO CẤU TRÚC DỮ LIỆU TÙY CHỈNH CHO SÀN ---
class SignalData(bt.feeds.PandasData):
    lines = ('signal',)
    params = (('signal', 'Signal'),)

data_feed = SignalData(dataname=test_df)

# --- THIẾT LẬP CHIẾN LƯỢC GIAO DỊCH ---
class AIStrategy(bt.Strategy):
    def __init__(self):
        self.signal = self.datas[0].signal

    def next(self):
        # Nếu AI báo 1 (Tăng) và kho chưa có hàng -> MUA TẤT TAY
        if self.signal[0] == 1 and not self.position:
            self.buy()
        # Nếu AI báo 0 (Giảm) và đang ôm hàng -> BÁN CHỐT LỜI/CẮT LỖ
        elif self.signal[0] == 0 and self.position:
            self.sell()

# --- VẬN HÀNH MÔ PHỎNG ---
cerebro = bt.Cerebro()
cerebro.adddata(data_feed)
cerebro.addstrategy(AIStrategy)

# Cấp vốn 10,000 USD và đặt phí giao dịch 0.1% cho thực tế
cerebro.broker.setcash(10000.0)
cerebro.broker.setcommission(commission=0.001)

# Gắn các bộ cảm biến đo lường rủi ro
cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')

print(f"Vốn khởi điểm: {cerebro.broker.getvalue():.2f} USD")
results = cerebro.run()
strat = results[0]

# --- XUẤT BÁO CÁO NGHIỆM THU ---
print(f"Vốn cuối kỳ: {cerebro.broker.getvalue():.2f} USD")

dd = strat.analyzers.drawdown.get_analysis()
trades = strat.analyzers.trades.get_analysis()

print("\n=== BÁO CÁO RỦI RO & HIỆU QUẢ ===")
print(f"Sụt giảm tài khoản tối đa (Max Drawdown): {dd.max.drawdown:.2f}%")

total_trades = trades.total.closed if 'closed' in trades.total else 0
if total_trades > 0:
    win_rate = (trades.won.total / total_trades) * 100
    print(f"Tổng số lệnh đã đóng: {total_trades}")
    print(f"Tỷ lệ Thắng (Win Rate): {win_rate:.2f}%")
    print(f"Lợi nhuận ròng: {cerebro.broker.getvalue() - 10000:.2f} USD")
else:
    print("Hệ thống chưa đóng lệnh nào.")

# --- XUẤT JSON CHO WEB ---
print("\n3. Đang xuất file JSON cho Website...")
output_data = {
    "loi_nhuan": round(cerebro.broker.getvalue() - 10000, 2) if 'total_trades' in locals() and total_trades > 0 else 0,
    "ty_le_thang": round(win_rate, 2) if 'total_trades' in locals() and total_trades > 0 else 0,
    "max_drawdown": round(dd.max.drawdown, 2)
}

with open("/home/loc/my_quant_project/backtest_result.json", "w", encoding="utf-8") as f:
    json.dump(output_data, f, ensure_ascii=False, indent=4)

print("✅ Đã xuất báo cáo Backtest ra file backtest_result.json thành công!")
