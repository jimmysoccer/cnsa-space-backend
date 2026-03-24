import requests
from bs4 import BeautifulSoup
import json

headers = {"User-Agent": "Mozilla/5.0"}

base_url = "https://www.spacechina.com/n25/n142/n152/n657792/c3556658/"


def get_page_url(page):
    if page == 1:
        return base_url + "content.html"
    else:
        return base_url + f"content_{page}.html"


all_data = []
for page in range(1, 20):
    url = get_page_url(page)
    print(f"\n正在抓第 {page} 页: {url}")

    resp = requests.get(url, headers=headers, timeout=15)

    if resp.status_code != 200:
        print("页面不存在，停止")
        break

    resp.encoding = resp.apparent_encoding
    soup = BeautifulSoup(resp.text, "html.parser")

    table = soup.find("table")

    if not table:
        print("这一页没有表格，跳过")
        continue

    rows = table.find_all("tr")

    for row in rows:
        cols = row.find_all(["th", "td"])
        data = [col.get_text(strip=True) for col in cols]

        if not data:
            continue

        # 判断第一列是不是数字
        if data[0].isdigit():
            record = {
                "id": data[0],
                "rocket": data[1],
                "date": data[2],
                "location": data[3],
            }
            all_data.append(record)

with open("rocket_data.json", "w", encoding="utf-8") as f:
    json.dump(all_data, f, ensure_ascii=False, indent=4)


print(f"完成，共 {len(all_data)} 条数据")
