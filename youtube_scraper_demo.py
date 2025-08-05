import requests
import csv
import os
import time

API_KEY = 'AIzaSyDLbzP1NJrrwYKe7imwUxXbLkouwpB7du8'  # 換成你的 YouTube API 金鑰
CSV_FILE = 'creator_data/us_popular_creators_unique.csv'

os.makedirs(os.path.dirname(CSV_FILE), exist_ok=True)

YOUTUBE_VIDEOS_URL = 'https://www.googleapis.com/youtube/v3/videos'
YOUTUBE_CHANNELS_URL = 'https://www.googleapis.com/youtube/v3/channels'

max_results = 50
batch_size = 50

# 讀取已儲存過的頻道 ID
existing_channel_ids = set()
if os.path.exists(CSV_FILE):
    with open(CSV_FILE, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            existing_channel_ids.add(row['channel_id'])

csv_file = open(CSV_FILE, mode='a', newline='', encoding='utf-8')
fieldnames = [
    'channel_id', 'channel_title', 'publishedAt',
    'description', 'country', 'subscriberCount',
    'videoCount', 'viewCount'
]
writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
if os.stat(CSV_FILE).st_size == 0:
    writer.writeheader()

# 抓美國熱門影片
params = {
    'part': 'snippet',
    'chart': 'mostPopular',
    'regionCode': 'US',
    'maxResults': max_results,
    'key': API_KEY
}

response = requests.get(YOUTUBE_VIDEOS_URL, params=params)
if response.status_code != 200:
    print("❌ Error:", response.json())
    exit(1)

data = response.json()

# 只留下還沒記錄過的頻道 ID
channel_ids = set()
for item in data.get('items', []):
    channel_id = item['snippet']['channelId']
    if channel_id not in existing_channel_ids:
        channel_ids.add(channel_id)

if not channel_ids:
    print("⚠️ 沒有新創作者。")
    csv_file.close()
    exit(0)

# 查詢頻道詳細資料
channel_ids = list(channel_ids)
new_channels = 0

for i in range(0, len(channel_ids), batch_size):
    batch = channel_ids[i:i + batch_size]
    params = {
        'part': 'snippet,statistics',
        'id': ','.join(batch),
        'key': API_KEY
    }
    response = requests.get(YOUTUBE_CHANNELS_URL, params=params)
    if response.status_code != 200:
        print("❌ Error fetching channels:", response.json())
        continue

    for channel in response.json().get('items', []):
        snippet = channel.get('snippet', {})
        stats = channel.get('statistics', {})
        channel_id = channel.get('id')

        if channel_id in existing_channel_ids:
            continue

        writer.writerow({
            'channel_id': channel_id,
            'channel_title': snippet.get('title'),
            'publishedAt': snippet.get('publishedAt'),
            'description': snippet.get('description', '').replace('\n', ' ').strip(),
            'country': snippet.get('country', ''),
            'subscriberCount': stats.get('subscriberCount', 'hidden'),
            'videoCount': stats.get('videoCount', ''),
            'viewCount': stats.get('viewCount', '')
        })
        existing_channel_ids.add(channel_id)
        new_channels += 1
        print(f"✅ 新創作者：{snippet.get('title')} ({channel_id})")

    time.sleep(1)

csv_file.close()
print(f"\n🎉 共新增 {new_channels} 位新創作者，已儲存至 {CSV_FILE}")
