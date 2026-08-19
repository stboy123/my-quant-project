import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import plotly.graph_objects as go
import os
import json
from pandas.tseries.offsets import BDay 

print("1. Đang nạp và tính toán dữ liệu...")
try:
    engine = create_engine('postgresql://admin:quant_password@localhost:5432/trading_data')
    df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)
except Exception as e:
    print(f"⚠️ Lỗi kết nối CSDL: {e}")
    df = pd.DataFrame(columns=['Date', 'Close']) 

if not df.empty:
    df['Date'] = pd.to_datetime(df['Date'])
    ngay_cuoi_cung = df['Date'].max()
    ngay_du_bao = ngay_cuoi_cung + BDay(1)
    chuoi_ngay_du_bao = ngay_du_bao.strftime('%d/%m/%Y')

    df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
    df['Z_Score'] = (df['Log_Return'] - df['Log_Return'].mean()) / df['Log_Return'].std()
    df = df.dropna()
else:
    chuoi_ngay_du_bao = "N/A"

print("2. Đang vẽ biểu đồ Line Chart...")
if not df.empty:
    fig = go.Figure(data=go.Scatter(x=df['Date'], y=df['Close'], mode='lines', line=dict(color='#1f77b4', width=2)))
    fig.update_layout(
        autosize=True, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=True, gridcolor='#f0f2f6'), yaxis=dict(showgrid=True, gridcolor='#f0f2f6')
    )
    chart_div = fig.to_html(full_html=False, include_plotlyjs='cdn', default_width='100%', default_height='400px')
else:
    chart_div = "<p>Chưa có dữ liệu biểu đồ.</p>"

print("3. Đang lọc tín hiệu Chuyển pha...")
if not df.empty:
    anomalies = df[np.abs(df['Z_Score']) > 3].copy()
    anomalies['Date_Str'] = anomalies['Date'].dt.strftime('%Y-%m-%d %H:%M:%S')
    anomalies['Close'] = anomalies['Close'].round(4)
    anomalies['Log_Return'] = anomalies['Log_Return'].round(4)
    anomalies['Z_Score'] = anomalies['Z_Score'].round(4)
    table_html = anomalies[['Date_Str', 'Close', 'Log_Return', 'Z_Score']].rename(columns={'Date_Str': 'Date'}).to_html(index=False, classes='st-table')
else:
    table_html = "<p>Chưa có dữ liệu chuyển pha.</p>"

print("4. Đang gom dữ liệu JSON từ các hệ thống con...")

try:
    with open("/home/loc/my_quant_project/ensemble_result.json", "r", encoding="utf-8") as f:
        ens_data = json.load(f)
        ket_luan = ens_data.get('ket_luan', 'N/A')
        
        ai_message = f"⚖️ HỘI ĐỒNG ĐỊNH LƯỢNG CHỐT HẠ: Phiên tiếp theo ({chuoi_ngay_du_bao}) giá sẽ {ket_luan} (Tăng: {ens_data.get('phieu_tang', 0)} phiếu | Giảm: {ens_data.get('phieu_giam', 0)} phiếu)"
        
        if "TĂNG" in ket_luan:
            bg_color, text_color, border_color = "#d1e7dd", "#0f5132", "#badbcc"
        else:
            bg_color, text_color, border_color = "#f8d7da", "#842029", "#f5c2c7"
except FileNotFoundError:
    ai_message = f"Hệ thống đang chờ kết quả biểu quyết cho phiên {chuoi_ngay_du_bao}..."
    bg_color, text_color, border_color = "#e2e3e5", "#41464c", "#d3d6d8"

voting_history_html = ""
try:
    with open("/home/loc/my_quant_project/voting_history.json", "r", encoding="utf-8") as f:
        history_data = json.load(f)
        rows = ""
        for row in reversed(history_data): 
            color_kq = "color: green; font-weight: bold;" if "Đúng" in row.get('ket_qua', '') else ("color: red; font-weight: bold;" if "Sai" in row.get('ket_qua', '') else "color: gray;")
            color_db = "color: #0f5132;" if "TĂNG" in row.get('du_bao', '') else "color: #842029;"
            
            ngay_chay = row.get('ngay_thuc_hien', row.get('ngay', ''))
            ngay_dich = row.get('ngay_muc_tieu', 'N/A')
            
            rows += f"""
            <tr>
                <td>{ngay_chay}</td>
                <td style="color: #1f77b4; font-weight: bold;">{ngay_dich}</td>
                <td>{row.get('ai', '')}</td>
                <td>{row.get('arima', '')}</td>
                <td>{row.get('garch', '')}</td>
                <td>{row.get('hmm', '')}</td>
                <td style="{color_db} font-weight: bold;">{row.get('du_bao', '')}</td>
                <td>{row.get('thuc_te', '')}</td>
                <td style="{color_kq}">{row.get('ket_qua', '')}</td>
            </tr>
            """
        
        voting_history_html = f"""
        <table class="st-table" style="margin-top: 10px; font-size: 13px; text-align: center;">
            <tr>
                <th style="text-align: center;">Lúc chạy mô hình</th>
                <th style="text-align: center;">Dự báo cho phiên</th>
                <th style="text-align: center;">AI XGBoost</th>
                <th style="text-align: center;">ARIMA</th>
                <th style="text-align: center;">GARCH</th>
                <th style="text-align: center;">HMM</th>
                <th style="text-align: center;">CHỐT HẠ</th>
                <th style="text-align: center;">Thực tế</th>
                <th style="text-align: center;">Đánh giá</th>
            </tr>
            {rows}
        </table>
        """
except FileNotFoundError:
    voting_history_html = "<p style='color: gray; font-style: italic; padding: 10px;'>Đang chờ dữ liệu lịch sử Voting (Sẽ cập nhật vào phiên tiếp theo)...</p>"

try:
    with open("/home/loc/my_quant_project/backtest_result.json", "r", encoding="utf-8") as f:
        bt_data = json.load(f)
        backtest_html = f"""
        <table class="st-table">
            <tr><th>Chỉ số Backtest</th><th>Kết quả</th></tr>
            <tr><td>Lợi nhuận ròng</td><td><strong style="color: green;">{bt_data.get('loi_nhuan', 0)} USD</strong></td></tr>
            <tr><td>Tỷ lệ thắng (Win Rate)</td><td>{bt_data.get('ty_le_thang', 0)}%</td></tr>
            <tr><td>Sụt giảm tối đa (Max Drawdown)</td><td>{bt_data.get('max_drawdown', 0)}%</td></tr>
        </table>
        """
except FileNotFoundError:
    backtest_html = "<p style='color: gray; font-style: italic; padding: 10px;'>Đang chờ dữ liệu Backtest...</p>"

try:
    with open("/home/loc/my_quant_project/check_result.json", "r", encoding="utf-8") as f:
        cd_data = json.load(f)
        check_data_html = f"""
        <table class="st-table" style="margin-top: 10px;">
            <tr><th>Kiểm tra Dữ liệu (Check Data)</th><th>Trạng thái</th></tr>
            <tr><td>Bản ghi mới nhất</td><td>{cd_data.get('ngay_moi_nhat', 'N/A')}</td></tr>
            <tr><td>Giá đóng cửa gần nhất</td><td><strong style="color: #1f77b4;">{cd_data.get('gia_moi_nhat', 0)} USD</strong></td></tr>
        </table>
        """
except FileNotFoundError:
    check_data_html = "<p style='color: gray; font-style: italic; padding: 10px;'>Đang chờ dữ liệu Check Data...</p>"

try:
    with open("/home/loc/my_quant_project/econo_result.json", "r", encoding="utf-8") as f:
        ec_data = json.load(f)
        econo_html = f"""
        <table class="st-table" style="margin-top: 10px;">
            <tr><th>Vật lý Kinh tế (Econophysics)</th><th>Giá trị</th></tr>
            <tr><td>Giá trị kỳ vọng (Mu)</td><td>{ec_data.get('mu', 0)}</td></tr>
            <tr><td>Độ biến động (Sigma)</td><td>{ec_data.get('sigma', 0)}</td></tr>
            <tr><td>Tổng số điểm dị thường</td><td><strong style="color: red;">{ec_data.get('so_di_thuong', 0)} điểm</strong></td></tr>
        </table>
        """
except FileNotFoundError:
    econo_html = "<p style='color: gray; font-style: italic; padding: 10px;'>Đang chờ dữ liệu Econophysics...</p>"

print("5. Đang xuất giao diện Dashboard...")
html_template = f"""
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>Quant Trading Dashboard</title>
    
    <!-- GOOGLE ANALYTICS (Nhớ thay G-XXXXXXXXXX bằng mã của bạn) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-XXXXXXXXXX"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('js', new Date());
      gtag('config', 'G-XXXXXXXXXX');
    </script>
    <!-- KẾT THÚC GOOGLE ANALYTICS -->

    <style>
        @import url('https://fonts.googleapis.com/css2?family=Source+Sans+Pro:wght@400;600&display=swap');
        body {{ font-family: 'Source Sans Pro', sans-serif; background-color: #FFFFFF; color: #31333F; padding: 2rem 5rem; margin: 0; }}
        h1 {{ font-weight: 600; font-size: 2.2rem; margin-bottom: 2rem; }}
        h2 {{ font-weight: 600; font-size: 1.2rem; margin-bottom: 1rem; margin-top: 1.5rem; border-bottom: 2px solid #f0f2f6; padding-bottom: 5px; }}
        
        .st-columns {{ display: flex; flex-wrap: wrap; gap: 2rem; margin-bottom: 1rem; }}
        .st-col {{ flex: 1; min-width: 45%; max-width: 100%; overflow: hidden; }}
        
        .st-table {{ width: 100%; border-collapse: collapse; font-size: 14px; border: 1px solid #f0f2f6; }}
        .st-table th, .st-table td {{ border-bottom: 1px solid #f0f2f6; padding: 8px 10px; text-align: right; }}
        .st-table th {{ background-color: #f8f9fb; font-weight: 600; color: #31333F; }}
        .st-table th:first-child, .st-table td:first-child {{ text-align: left; }}
        
        .ai-alert {{ background-color: {bg_color}; color: {text_color}; padding: 1.2rem; border-radius: 0.4rem; margin-bottom: 2rem; font-size: 1.1rem; font-weight: 600; border: 1px solid {border_color}; text-align: center; }}
        
        .nav-buttons {{ margin-bottom: 2rem; }}
        .nav-buttons a {{ padding: 10px 15px; color: white; text-decoration: none; border-radius: 5px; margin-right: 10px; font-weight: 600; font-size: 14px; }}
    </style>
</head>
<body>
    <h1>📈 Hệ thống Giao dịch Định lượng (AI & Econophysics)</h1>
    
    <div class="nav-buttons">
        <a href="dashboard_tong.html" style="background-color: #1f77b4;">🏠 Dashboard Bất Động Sản</a>
        <a href="ban_do_nhiet_bds.html" style="background-color: #ff7f0e;">🔥 Bản đồ Nhiệt BĐS</a>
    </div>

    <!-- Thanh Cảnh báo của Hội đồng -->
    <div class="ai-alert">{ai_message}</div>
    
    <!-- SECTION MỚI: Bảng lịch sử biểu quyết -->
    <div class="st-columns">
        <div class="st-col" style="min-width: 100%;">
            <h2>Thành tích Biểu quyết Hội Đồng (Voting History - 2 Tuần qua)</h2>
            {voting_history_html}
        </div>
    </div>
    
    <div class="st-columns">
        <div class="st-col">
            <h2>1. Động lượng Giá Cổ Phiếu (AAPL)</h2>
            {chart_div}
        </div>
        <div class="st-col">
            <h2>2. Phát hiện Chuyển pha (Z-Score > 3)</h2>
            {table_html}
        </div>
    </div>
    
    <div class="st-columns">
        <div class="st-col">
            <h2>3. Trạng thái Dữ liệu & Vật lý Kinh tế</h2>
            {check_data_html}
            {econo_html}
        </div>
        
        <div class="st-col">
            <h2>4. Hiệu suất Thuật toán AI (Backtest)</h2>
            {backtest_html}
        </div>
    </div>
</body>
</html>
"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html_template)

print(f"✅ Đã tạo xong file index.html! (Dự báo cho ngày: {chuoi_ngay_du_bao})")
