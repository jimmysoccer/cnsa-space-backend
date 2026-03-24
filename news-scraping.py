import requests
from bs4 import BeautifulSoup
import json
import time
import random
import re
from datetime import datetime
from urllib.parse import urljoin

headers = {"User-Agent": "Mozilla/5.0"}

base_url = "https://www.spacechina.com/n25/n2014789/n2014809/"


def get_page_url(page):
    if page == 0:
        return base_url + "index.html"
    else:
        return base_url + f"index_4125630_{page}.html"


def get_article_detail(url):
    if "spacechina.com" in url:
        return get_spacechina_article_detail(url)
    elif "mp.weixin.qq.com" in url:
        return get_wechat_article_detail(url)
    else:
        return {"title": "", "source": "", "date": "", "content": ""}


def get_spacechina_article_detail(url):
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()

        resp.encoding = resp.apparent_encoding
        html = resp.text

        soup = BeautifulSoup(html, "html.parser")

        # 标题
        title_tag = soup.find("div", class_="article_title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # 来源和日期
        attr_tag = soup.find("div", class_="article_attr")
        source = ""
        date = ""

        if attr_tag:
            attr_text = attr_tag.get_text(" ", strip=True)
            # 例如：来源：中国航天报 日期：2022年01月04日
            if "来源：" in attr_text:
                source = attr_text.split("来源：", 1)[1].split("日期：", 1)[0].strip()
            if "日期：" in attr_text:
                date = attr_text.split("日期：", 1)[1].strip()
                date = date.replace("\xa0", " ").split("字体")[0].strip()

        # 正文
        content_tag = soup.find("div", class_="article_text")
        content = ""
        if content_tag:
            paragraphs = content_tag.find_all("p")
            if paragraphs:
                content = "\n".join(
                    p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)
                )
            else:
                content = content_tag.get_text("\n", strip=True)

        return {
            "title": title,
            "source": source,
            "date": date,
            "content": content,
        }
    except Exception as e:
        print(f"详情页出错: {url} -> {e}")
        return {"title": "", "source": "", "date": "", "content": ""}


def get_wechat_article_detail(url):
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X)",
            "Referer": "https://mp.weixin.qq.com/",
        }
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()

        resp.encoding = resp.apparent_encoding
        html = resp.text

        soup = BeautifulSoup(html, "html.parser")

        # 标题
        title_tag = soup.find("h1", class_="rich_media_title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # 来源和日期
        company_tag = soup.find("div", id="meta_content")
        company = ""

        if company_tag:
            company = company_tag.get_text(" ", strip=True)

        date = ""

        date_tag = soup.find("em", id="publish_time")
        if date_tag:
            date = date_tag.get_text(strip=True).replace("\xa0", " ")

        if not date:
            match = re.search(r'ct\s*[:=]\s*"?(\d{10})"?', html)
            if match:
                dt = datetime.fromtimestamp(int(match.group(1)))
                date = f"{dt.year}年{dt.month}月{dt.day}日 {dt:%H:%M}"

        # 正文
        content_tag = soup.find("div", id="js_content")
        content = ""
        if content_tag:
            paragraphs = content_tag.find_all("p")
            if paragraphs:
                content = "\n".join(
                    p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)
                )
            else:
                content = content_tag.get_text("\n", strip=True)

        match = re.search(r"来源：《(.*?)》", content)
        source = match.group(1) if match else ""

        return {
            "title": title,
            "source": source,
            "company": company,
            "date": date,
            "content": content,
        }
    except Exception as e:
        print(f"微信公众号详情页出错: {url} -> {e}")
        return {"title": "", "source": "", "company": "", "date": "", "content": ""}


all_news = []

# 0 = 第一页（index.html）
for page in range(0, 300):
    url = get_page_url(page)
    print(f"抓取第 {page} 页: {url}")

    try:
        resp = requests.get(url, headers=headers, timeout=15)

        if resp.status_code != 200:
            print("页面不存在，停止")
            break

        resp.encoding = resp.apparent_encoding
        html = resp.text

        soup = BeautifulSoup(html, "html.parser")

        items = soup.find_all("li")

        page_count = 0

        for item in items:
            a = item.find("a")
            if not a:
                continue

            title = a.get_text(strip=True)
            link = a.get("href")

            if not title:
                continue

            # 补全链接
            if link and not link.startswith("http"):
                link = urljoin(url, link)

            span = item.find("span")
            date = span.get_text(strip=True) if span else ""

            if date == "":
                continue

            detail = get_article_detail(link)
            all_news.append(
                {
                    "title": detail["title"],
                    "date": detail["date"],
                    "source": detail["source"],
                    "content": detail["content"],
                    "url": link,
                }
            )

            page_count += 1

        print(f"本页抓到 {page_count} 条")

        # 如果这一页一条都没有，说明结束
        if page_count == 0:
            print("没有数据了，停止")
            break

        time.sleep(random.uniform(0.5, 1.5))

    except Exception as e:
        print("出错:", e)
        break


# 💾 保存 JSON
with open("spacechina_news.json", "w", encoding="utf-8") as f:
    json.dump(all_news, f, ensure_ascii=False, indent=2)

print(f"\n完成!总共抓取 {len(all_news)} 条新闻")
