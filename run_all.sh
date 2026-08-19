#!/bin/bash

# =========================================================
# SIÊU KỊCH BẢN TỔNG HỢP: FINANCE + BẤT ĐỘNG SẢN (FULL PIPELINE)
# Chạy trên máy chủ Z87 - Được điều phối bởi Mi Box
# =========================================================

echo "=== 1. CHẠY PIPELINE TÀI CHÍNH (FINANCE) ==="
source ~/miniconda3/etc/profile.d/conda.sh
conda activate quant_env

# 0. Dọn dẹp rác (báo cáo cũ) của ngày hôm qua để tránh đọc nhầm dữ liệu
echo "Đang dọn dẹp file kết quả JSON cũ..."
rm -f /home/loc/my_quant_project/arima_result.json
rm -f /home/loc/my_quant_project/garch_result.json
rm -f /home/loc/my_quant_project/hmm_result.json
rm -f /home/loc/my_quant_project/ensemble_result.json

# Chạy TẤT CẢ các kịch bản cào dữ liệu và huấn luyện AI
# 1. Cào dữ liệu (Giá cả & Dữ liệu thay thế/Tin tức)
python get_data.py
python get_alt_data.py

# 2. Kiểm tra và làm sạch dữ liệu vừa cào
python check_data.py

# 3. Chạy các mô hình tính toán định lượng / Vật lý kinh tế
python econophysics.py

# 4. Huấn luyện mô hình AI
python train_ai.py

# 5. Kiểm thử chiến lược giao dịch trên dữ liệu quá khứ
python backtest.py

# --- BẮT ĐẦU PHẦN TÍCH HỢP MỚI ---
echo "--- Đang chạy các mô hình Thống kê & Kinh tế lượng ---"
python arima_model.py
python garch_model.py
python hmm_model.py

echo "--- Hội đồng Định lượng đang họp và chốt kết quả ---"
python ensemble_voting.py
# --- KẾT THÚC PHẦN TÍCH HỢP MỚI ---

# 6. Tổng hợp kết quả và xuất ra file HTML (index.html)
python export_web.py


echo "=== 2. CHẠY PIPELINE BẤT ĐỘNG SẢN (REAL ESTATE) ==="
# Gọi kịch bản BĐS (Nó sẽ tự động kích hoạt môi trường bds_env bên trong)
bash ~/my_quant_project_real_estate/run_realestate.sh


echo "=== 3. GIAO HÀNG QUA MI BOX NỘI BỘ ==="
# Ném file index.html qua cục Mi Box bằng Tailscale (Port 8022 của Termux)
scp -P 8022 index.html 100.81.106.37:/data/data/com.termux/files/usr/share/nginx/html/

# Đẩy cả 2 file HTML của BĐS sang cùng thư mục Nginx trên Mi Box
scp -P 8022 ~/my_quant_project_real_estate/dashboard_tong.html 100.81.106.37:/data/data/com.termux/files/usr/share/nginx/html/
scp -P 8022 ~/my_quant_project_real_estate/ban_do_nhiet_bds.html 100.81.106.37:/data/data/com.termux/files/usr/share/nginx/html/


echo "=== 4. GOM FILE VÀO TRẠM TẬP KẾT ĐỂ LÊN MÂY ==="
# Dọn dẹp các file cũ của ngày hôm qua trong thư mục public_web
rm -f /home/loc/data2/public_web/*.html

# Chép file index.html của Finance vào trạm
cp index.html /home/loc/data2/public_web/

# Chép 2 file HTML của BĐS vào trạm
cp ~/my_quant_project_real_estate/dashboard_tong.html /home/loc/data2/public_web/
cp ~/my_quant_project_real_estate/ban_do_nhiet_bds.html /home/loc/data2/public_web/


echo "=== 5. PHÓNG LÊN ĐÁM MÂY GITHUB PAGES ==="
# Di chuyển vào trạm tập kết
cd /home/loc/data2/public_web

# Ghi nhận tất cả sự thay đổi của các file (index.html, ban_do_nhiet_bds.html,...)
git add .

# Đóng gói và tự động ghi chú ngày giờ cập nhật
git commit -m "Auto update dashboard: $(date +'%Y-%m-%d %H:%M:%S')"

# Phóng thẳng lên GitHub (Đã có khóa SSH nên sẽ tự động chạy)
git push origin main


echo "=== 6. KIỂM TRA ĐIỀU KIỆN TẮT MÁY Z87 ==="
# Đọc tham số $1 được gửi tới từ lệnh SSH của Mi Box
SLEEP_MODE=$1

if [ "$SLEEP_MODE" == "auto_sleep" ]; then
    echo "[!] Nhận lệnh từ Mi Box: Máy Z87 được gọi dậy tự động lúc nửa đêm -> TẮT HẲN MÁY (Shutdown)."
    sudo /sbin/shutdown -h now
elif [ "$SLEEP_MODE" == "keep_awake" ]; then
    echo "[!] Nhận lệnh từ Mi Box: Máy Z87 đã thức từ trước -> Giữ máy tiếp tục hoạt động."
else
    echo "Chạy thủ công -> Không tự động tắt máy."
fi
