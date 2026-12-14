import json
import re
from datetime import datetime, timezone, timedelta
import urllib.request

# Thay URL này bằng đường dẫn nguồn dữ liệu RSS hoặc JSON công khai bạn muốn lấy
SOURCE_URL = "https://example.com/du-lieu-so.rss"
DATA_FILE = "data.json"

def fetch_latest_numbers():
    req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        content = response.read().decode("utf-8")
    
    # Ví dụ: trích xuất các cặp 2 chữ số từ nội dung nguồn (tùy chỉnh theo cấu trúc nguồn thực tế)
    numbers = re.findall(r"\b\d{2}\b", content)
    return numbers[:27]  # Lấy tối đa 27 số đầu tiên

def main():
    vn_tz = timezone(timedelta(hours=7))
    now_vn = datetime.now(vn_tz)
    today_str = now_vn.strftime("%Y-%m-%d")

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Tránh ghi trùng nếu ngày hôm nay đã cập nhật rồi
    if data["history"] and data["history"][-1]["date"] == today_str:
        print("Dữ liệu hôm nay đã tồn tại.")
        return

    new_numbers = fetch_latest_numbers()
    if new_numbers:
        data["history"].append({
            "date": today_str,
            "numbers": new_numbers
        })
        data["updated_at"] = now_vn.strftime("%Y-%m-%d %H:%M")

        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Đã cập nhật dữ liệu ngày {today_str}")

if __name__ == "__main__":
    main()
