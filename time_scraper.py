import os
import csv
import requests
import time
from datetime import datetime, timedelta, timezone
import string

# === API 和 URL ===
API_KEY = "AIzaSyD2TXGLSBG9gyyOyWx_ob3DN99-MHnxfP8"
VIDEO_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEO_DETAILS_URL = "https://www.googleapis.com/youtube/v3/videos"

# === 本地時間設定（例如美國東部 UTC-4）===
LOCAL_TZ_OFFSET = timedelta(hours=-4)  # 夏令時間
LOCAL_DATE = datetime(2025, 8, 5)  # 你要的日期
START_HOUR = 9  # 早上8點
DURATION_HOURS = 1  # 抓1小時區段

local_start = datetime(LOCAL_DATE.year, LOCAL_DATE.month, LOCAL_DATE.day, START_HOUR)
local_end = local_start + timedelta(hours=DURATION_HOURS)
start_time_utc = (local_start - LOCAL_TZ_OFFSET).replace(tzinfo=timezone.utc)
end_time_utc = (local_end - LOCAL_TZ_OFFSET).replace(tzinfo=timezone.utc)

published_after = start_time_utc.isoformat().replace("+00:00", "Z")
published_before = end_time_utc.isoformat().replace("+00:00", "Z")

print(f"🔍 抓取時間（UTC）: {published_after} ~ {published_before}")

# === 檔案和欄位設定 ===
new_videos = 0
skipped_existing = 0
skipped_no_details = 0

CSV_FILE = "video_data/recent_videos.csv"
os.makedirs(os.path.dirname(CSV_FILE), exist_ok=True)

existing_video_ids = set()
if os.path.exists(CSV_FILE):
    with open(CSV_FILE, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            existing_video_ids.add(row['video_id'])

csv_file = open(CSV_FILE, mode='a', newline='', encoding='utf-8')
fieldnames = [
    'video_id', 'title', 'channel_title', 'channel_id',
    'publishedAt', 'categoryId', 'description',
    'viewCount', 'likeCount', 'commentCount', 'video_url'
]
writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
if os.stat(CSV_FILE).st_size == 0:
    writer.writeheader()

# === a-z 關鍵字搜尋 ===
q_list = list(string.ascii_lowercase)
max_results = 10
new_video_ids = []

for q in q_list:
    params = {
        'part': 'snippet',
        'q': q,
        'type': 'video',
        'order': 'date',
        'regionCode': 'US',
        'eventType': 'completed',
        'publishedAfter': published_after,
        'publishedBefore': published_before,
        'maxResults': max_results,
        'key': API_KEY
    }

    response = requests.get(VIDEO_SEARCH_URL, params=params)
    if response.status_code != 200:
        print(f"❌ 搜尋失敗 q={q}: {response.text}")
        continue

    items = response.json().get('items', [])
    for item in items:
        video_id = item['id']['videoId']
        if video_id not in existing_video_ids:
            new_video_ids.append(video_id)

    time.sleep(0.2)

print(f"✅ 共找到 {len(new_video_ids)} 部新影片，準備抓詳細資料...")

# === 抓影片詳細資料 ===
batch_size = 50
new_videos = 0

for i in range(0, len(new_video_ids), batch_size):
    batch = new_video_ids[i:i + batch_size]
    params = {
        'part': 'snippet,statistics',
        'id': ','.join(batch),
        'key': API_KEY
    }
    response = requests.get(VIDEO_DETAILS_URL, params=params)
    if response.status_code != 200:
        print("❌ 抓影片詳細資料失敗:", response.text)
        continue

    videos = response.json().get('items', [])
    for video in videos:
        video_id = video['id']

        if video_id in existing_video_ids:
            skipped_existing += 1
            continue

        if 'snippet' not in video or 'statistics' not in video:
            skipped_no_details += 1
            continue

        snippet = video['snippet']
        stats = video['statistics']

        writer.writerow({
            'video_id': video_id,
            'title': snippet.get('title', ''),
            'channel_title': snippet.get('channelTitle', ''),
            'channel_id': snippet.get('channelId', ''),
            'publishedAt': snippet.get('publishedAt', ''),
            'categoryId': snippet.get('categoryId', ''),
            'description': snippet.get('description', '').replace('\n', ' ').strip(),
            'viewCount': stats.get('viewCount', ''),
            'likeCount': stats.get('likeCount', ''),
            'commentCount': stats.get('commentCount', ''),
            'video_url': f"https://www.youtube.com/watch?v={video_id}"
        })

        existing_video_ids.add(video_id)
        new_videos += 1


    time.sleep(1)

csv_file.close()
print(f"\n🎉 共新增 {new_videos} 筆影片資料，已儲存至 {CSV_FILE}")
print(f"\n✅ 共找到 {len(new_video_ids)} 部新影片")
print(f"🎉 新增 {new_videos} 筆影片資料，已儲存至 {CSV_FILE}")
print(f"⚠️ 跳過 {skipped_existing} 筆（已存在）")
print(f"⚠️ 跳過 {skipped_no_details} 筆（無法取得詳細資料）")
