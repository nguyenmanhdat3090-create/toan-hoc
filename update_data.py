import csv
import io
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

# 1. Nguồn RSS cập nhật kết quả mới nhất ngay sau 18h30 hằng ngày
RSS_SOURCE_URL = "https://xskt.com.vn/rss-feed/mien-bac-xsmb.rss"

# 2. Nguồn dữ liệu lịch sử mở (MIT License) để nạp sẵn 365 ngày quá khứ khi khởi tạo
HISTORY_CSV_URL = "https://raw.githubusercontent.com/khiemdoan/vietnam-lottery-xsmb-analysis/main/data/xsmb-2-digits.csv"

DATA_FILE = "data.json"

# Đặt True nếu muốn lấy đủ 27 số mỗi ngày; đặt False nếu chỉ lấy 1 số (2 số cuối giải ĐB)
USE_ALL_27_NUMBERS = True

# Số ngày lịch sử gần nhất muốn nạp và duy trì trong data.json
HISTORY_DAYS = 120


def fetch_url_text(url: str) -> str:
    """Tải nội dung văn bản từ URL với User-Agent chuẩn."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; StatsBot/1.0)"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def seed_initial_history(limit_days: int = 365) -> list:
    """Nạp sẵn dữ liệu lịch sử nhiều ngày từ kho dữ liệu mở trên GitHub."""
    try:
        raw_csv = fetch_url_text(HISTORY_CSV_URL)
        reader = csv.reader(io.StringIO(raw_csv))
        header = next(reader, None)
        history = []

        for row in reader:
            if not row or len(row) < 2:
                continue
            date_str = row[0].strip()
            # Trích xuất tất cả các cặp 2 chữ số trong dòng đó
            two_digits = []
            for cell in row[1:]:
                matches = re.findall(r"\b\d{2}\b", cell.strip())
                two_digits.extend(matches)

            if two_digits:
                nums = two_digits[:27] if USE_ALL_27_NUMBERS else [two_digits[0]]
                history.append({"date": date_str, "numbers": nums})

        return history[-limit_days:]
    except Exception as e:
        print(f"Không thể tải lịch sử CSV khởi tạo: {e}")
        return []


def parse_latest_from_rss() -> tuple[str, list]:
    """Đọc bản tin mới nhất từ RSS XSKT và trích xuất bộ 2 chữ số."""
    xml_text = fetch_url_text(RSS_SOURCE_URL)
    root = ET.fromstring(xml_text)
    first_item = root.find("./channel/item")
    if first_item is None:
        return "", []

    title = first_item.findtext("title", default="")
    description = first_item.findtext("description", default="")

    # Tìm ngày tháng dạng dd/mm hoặc dd/mm/yyyy trong tiêu đề RSS
    vn_tz = timezone(timedelta(hours=7))
    now_vn = datetime.now(vn_tz)
    date_match = re.search(r"(\d{1,2})/(\d{1,2})(?:/(\d{4}))?", title)
    if date_match:
        day = int(date_match.group(1))
        month = int(date_match.group(2))
        year = int(date_match.group(3)) if date_match.group(3) else now_vn.year
        record_date = f"{year:04d}-{month:02d}-{day:02d}"
    else:
        record_date = now_vn.strftime("%Y-%m-%d")

    # Loại bỏ nhãn giải thưởng (ĐB:, 1:, 2:, ..., 7:) và lấy 2 số cuối của từng giải
    cleaned_desc = re.sub(r"\b(ĐB|DB|[1-7])\s*:", " ", description)
    prize_numbers = re.findall(r"\b\d{2,5}\b", cleaned_desc)
    two_digits = [num[-2:].zfill(2) for num in prize_numbers]

    if not two_digits:
        return record_date, []

    selected = two_digits[:27] if USE_ALL_27_NUMBERS else [two_digits[0]]
    return record_date, selected


def main():
    vn_tz = timezone(timedelta(hours=7))
    now_vn = datetime.now(vn_tz)

    # Đọc data.json hiện có hoặc khởi tạo mới
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"updated_at": "", "history": []}

    # Nếu lịch sử đang ít hơn số ngày yêu cầu, tự động nạp sẵn 120 ngày thực tế làm nền
    if len(data.get("history", [])) < HISTORY_DAYS:
        seeded = seed_initial_history(HISTORY_DAYS)
        if seeded:
            data["history"] = seeded
            print(f"Đã nạp sẵn {len(seeded)} ngày lịch sử thực tế.")

    # Lấy kết quả mới nhất từ RSS
    rss_date, latest_numbers = parse_latest_from_rss()
    if latest_numbers:
        existing_dates = {item["date"] for item in data["history"]}
        if rss_date not in existing_dates:
            data["history"].append({
                "date": rss_date,
                "numbers": latest_numbers
            })
            print(f"Đã thêm dữ liệu ngày {rss_date}: {len(latest_numbers)} số.")
        else:
            print(f"Dữ liệu ngày {rss_date} đã có sẵn trong data.json.")

    # Luôn giữ đúng cửa sổ 120 ngày gần nhất
    data["history"] = data["history"][-HISTORY_DAYS:]
    data["updated_at"] = now_vn.strftime("%Y-%m-%d %H:%M")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
