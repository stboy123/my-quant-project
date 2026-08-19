import requests
import json
import os
from datetime import datetime

# 1. Tạo thư mục chứa dữ liệu ngách (Alternative Data)
save_dir = "/home/loc/my_quant_project/raw_news/"
os.makedirs(save_dir, exist_ok=True)

print("Đang cào dữ liệu xu hướng công nghệ từ Hacker News API...")

# 2. Gọi API để lấy danh sách 20 bài viết Hot nhất
url_topstories = "https://hacker-news.firebaseio.com/v0/topstories.json"
response = requests.get(url_topstories)
top_ids = response.json()[:20]

news_data = []
for post_id in top_ids:
    post_url = f"https://hacker-news.firebaseio.com/v0/item/{post_id}.json"
    post_info = requests.get(post_url).json()
    if post_info:
        news_data.append(post_info)

# 3. Đóng gói và lưu thành file JSON theo ngày hiện tại
current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
file_name = f"tech_trends_{current_time}.json"
full_path = os.path.join(save_dir, file_name)

with open(full_path, 'w', encoding='utf-8') as f:
    json.dump(news_data, f, ensure_ascii=False, indent=4)

print(f"Hoàn tất! Đã lưu {len(news_data)} bản tin vào: {full_path}")
