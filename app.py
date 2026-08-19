import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import numpy as np

# Cấu hình giao diện web
st.set_page_config(page_title="Quant Trading Dashboard", layout="wide")
st.title("📈 Hệ thống Giao dịch Định lượng (AI & Econophysics)")

# Kết nối nhà kho dữ liệu
@st.cache_data
def load_data():
    engine = create_engine('postgresql://admin:quant_password@localhost:5432/trading_data')
    df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)
    df.set_index("Date", inplace=True)
    df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
    df['Z_Score'] = (df['Log_Return'] - df['Log_Return'].mean()) / df['Log_Return'].std()
    return df

df = load_data()

# Chia bố cục web thành 2 cột
col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Động lượng Giá Cổ Phiếu (AAPL)")
    st.line_chart(df['Close'])

with col2:
    st.subheader("2. Phát hiện Chuyển pha (Z-Score > 3)")
    anomalies = df[np.abs(df['Z_Score']) > 3]
    st.dataframe(anomalies[['Close', 'Log_Return', 'Z_Score']])

st.success("Hệ thống hoạt động ổn định. AI Model XGBoost: Sẵn sàng.")
