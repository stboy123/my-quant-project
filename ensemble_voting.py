import json
import pandas as pd
import os
from datetime import datetime
from sqlalchemy import create_engine
from pandas.tseries.offsets import BDay # Thư viện tính ngày làm việc

print("--- HỌP HỘI ĐỒNG BỎ PHIẾU (ENSEMBLE) ---")

# ==========================================
# 1. KẾT NỐI DB ĐỂ CHẤM ĐIỂM & TÍNH NGÀY DỰ BÁO
# ==========================================
try:
    engine = create_engine('postgresql://admin:quant_password@localhost:5432/trading_data')
    df = pd.read_sql('SELECT * FROM stock_aapl ORDER BY "Date" ASC', engine)
    
    # Tính ngày mục tiêu (Phiên giao dịch tiếp theo)
    df['Date'] = pd.to_datetime(df['Date'])
    ngay_cuoi_cung = df.iloc[-1]['Date']
    ngay_muc_tieu = (ngay_cuoi_cung + BDay(1)).strftime("%d/%m/%Y")
    
    gia_hom_nay = df.iloc[-1]['Close']
    gia_hom_qua = df.iloc[-2]['Close']
    thuc_te_hom_nay = "TĂNG" if gia_hom_nay > gia_hom_qua else "GIẢM"
except Exception as e:
    print(f"⚠️ Không thể kết nối DB để lấy giá thực tế: {e}")
    thuc_te_hom_nay = "Chưa rõ"
    ngay_muc_tieu = "N/A"

# Lấy ngày giờ thực chạy để lưu lịch sử
ngay_thuc_hien = datetime.now().strftime("%d/%m/%Y %H:%M")

# Đọc file lịch sử JSON (Dùng cho Web)
history_file_json = "/home/loc/my_quant_project/voting_history.json"
history_data = []
if os.path.exists(history_file_json):
    with open(history_file_json, "r", encoding="utf-8") as f:
        history_data = json.load(f)

# Chấm điểm Đúng/Sai cho phiên trước đó
if history_data and history_data[-1]['thuc_te'] == "Chưa rõ" and thuc_te_hom_nay != "Chưa rõ":
    du_bao_hom_qua = history_data[-1]['du_bao']
    history_data[-1]['thuc_te'] = thuc_te_hom_nay
    
    if ("TĂNG" in du_bao_hom_qua and thuc_te_hom_nay == "TĂNG") or ("GIẢM" in du_bao_hom_qua and thuc_te_hom_nay == "GIẢM"):
        history_data[-1]['ket_qua'] = "Đúng ✅"
    else:
        history_data[-1]['ket_qua'] = "Sai ❌"

# ==========================================
# 2. THU THẬP VÀ ĐẾM PHIẾU TỪ CÁC CỖ MÁY
# ==========================================
def doc_json(filepath):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None

ai_data = doc_json("/home/loc/my_quant_project/ai/ai_result.json") 
arima_data = doc_json("/home/loc/my_quant_project/arima_result.json")
hmm_data = doc_json("/home/loc/my_quant_project/hmm_result.json")
garch_data = doc_json("/home/loc/my_quant_project/garch_result.json")

if not all([ai_data, arima_data, hmm_data, garch_data]):
    print("⚠️ Lỗi: Một số cỗ máy chưa tính toán xong hoặc thiếu file JSON. Hủy bỏ phiếu.")
    exit()

# Lấy lá phiếu (Hỗ trợ nhiều chuẩn từ khóa dự phòng nếu bạn gõ nhầm: predict, prediction, xu_huong, pha_thi_truong)
ai_val = ai_data.get('predict', ai_data.get('prediction', ''))
arima_val = arima_data.get('predict', arima_data.get('prediction', arima_data.get('xu_huong', '')))
hmm_val = hmm_data.get('predict', hmm_data.get('prediction', hmm_data.get('pha_thi_truong', '')))

ai_vote = 1 if "TĂNG" in str(ai_val).upper() else 0
arima_vote = 1 if "TĂNG" in str(arima_val).upper() else 0
hmm_vote = 1 if ("TĂNG" in str(hmm_val).upper() or "BULL" in str(hmm_val).upper()) else 0

# Cảm biến GARCH: Phát hiện rủi ro cao
is_high_risk = True if "RỦI RO CAO" in str(garch_data.get('trang_thai_rui_ro', '')).upper() else False

# ==========================================
# 3. TÍNH TOÁN KẾT QUẢ CHỐT HẠ & PHỦ QUYẾT
# ==========================================
tong_diem = (ai_vote + arima_vote + hmm_vote) / 3
quyet_dinh = "TĂNG 🚀" if tong_diem >= 0.5 else "GIẢM 📉"

# Kích hoạt quyền phủ quyết của GARCH nếu thị trường sắp bão tố
if is_high_risk and tong_diem >= 0.5:
    quyet_dinh = "GIẢM (GARCH Phủ Quyết Cắt Lỗ) 🛑"
    tong_diem = 0 

ty_le_dong_thuan = round(tong_diem * 100, 2)
ngay_hom_nay = datetime.now().strftime("%Y-%m-%d")

print(f"Tổng hợp: AI({ai_vote}) | ARIMA({arima_vote}) | HMM({hmm_vote}) | GARCH(Rủi ro: {is_high_risk})")
print(f"✅ CHỐT HẠ: {quyet_dinh} (Độ đồng thuận: {ty_le_dong_thuan}%)")

# ==========================================
# 4. GHI VÀO SỔ LỊCH SỬ (CSV CHO EXCEL)
# ==========================================
history_file_csv = "/home/loc/my_quant_project/prediction_history.csv"
new_record = pd.DataFrame([{
    "Date": ngay_hom_nay,
    "AI_Vote": "TĂNG" if ai_vote == 1 else "GIẢM",
    "ARIMA_Vote": "TĂNG" if arima_vote == 1 else "GIẢM",
    "HMM_Vote": "TĂNG" if hmm_vote == 1 else "GIẢM",
    "GARCH_Risk": "CAO" if is_high_risk else "THẤP",
    "Consensus_%": ty_le_dong_thuan,
    "Final_Decision": quyet_dinh
}])

if not os.path.isfile(history_file_csv):
    new_record.to_csv(history_file_csv, index=False)
else:
    new_record.to_csv(history_file_csv, mode='a', header=False, index=False)
print(f"✅ Đã lưu dữ liệu vào lịch sử Excel ({history_file_csv})")

# ==========================================
# 5. GHI VÀO LỊCH SỬ WEB & XUẤT FILE CHO DASHBOARD
# ==========================================
# Ghi vào file JSON 2 tuần cho bảng theo dõi
history_data.append({
    "ngay_thuc_hien": ngay_thuc_hien,
    "ngay_muc_tieu": ngay_muc_tieu,
    "ai": "TĂNG" if ai_vote == 1 else "GIẢM",
    "arima": "TĂNG" if arima_vote == 1 else "GIẢM",
    "garch": "CẢNH BÁO" if is_high_risk else "AN TOÀN",
    "hmm": "TĂNG" if hmm_vote == 1 else "GIẢM",
    "du_bao": quyet_dinh,
    "thuc_te": "Chưa rõ",
    "ket_qua": "⏳ Đang chờ"
})

if len(history_data) > 10:
    history_data = history_data[-10:] # Chỉ giữ lại 10 phiên (2 tuần làm việc) để web khỏi bị dài

with open(history_file_json, "w", encoding="utf-8") as f:
    json.dump(history_data, f, ensure_ascii=False, indent=4)

# Xuất kết quả chốt phiên cho giao diện Web
phieu_tang = ai_vote + arima_vote + hmm_vote
phieu_giam = 3 - phieu_tang
if is_high_risk: 
    phieu_giam += 1 

output_web_data = {
    "phieu_tang": phieu_tang,
    "phieu_giam": phieu_giam,
    "ket_luan": quyet_dinh
}
with open("/home/loc/my_quant_project/ensemble_result.json", "w", encoding="utf-8") as f:
    json.dump(output_web_data, f, ensure_ascii=False, indent=4)

print("✅ Đã xuất báo cáo JSON cho Web thành công!")
