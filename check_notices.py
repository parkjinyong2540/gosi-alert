import os
import datetime
import smtplib
from email.mime.text import MIMEText
import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SITES = {
    "나주시": "https://www.naju.go.kr/www/administration/notice/gosi_new",
    "장성군": "https://www.jangseong.go.kr/home/www/news/jangseong/announcement",
    "영광군": "https://www.yeonggwang.go.kr/bbs/?b_id=news_notice&site=headquarter_new&mn=9054",
    "영암군": "https://www.yeongam.go.kr/home/www/open_information/yeongam_news/announcement/announcement_01/yeongam.go",
    "함평군": "https://www.hampyeong.go.kr/pg/GosiList.do?pageId=www273&notAncmtSeCode=01,03,04",
    "화순군": "https://eminwon.hwasun.go.kr/emwp/gov/mogaha/ntis/web/ofr/action/OfrAction.do",
    "무안군": "https://www.muan.go.kr/www/openmuan/new/announcement",
    "신안군": "https://www.shinan.go.kr/home/www/openinfo/participation_07/participation_07_04/page.wscms",
}

KEYWORDS = ["방제", "벼", "화상병"]

kst_now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
today_formats = [
    kst_now.strftime("%Y-%m-%d"),
    kst_now.strftime("%Y.%m.%d"),
    kst_now.strftime("%Y/%m/%d"),
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def send_email(subject, body):
    sender = os.environ["NAVER_USER"]
    password = os.environ["NAVER_PASSWORD"]
    receivers = [email.strip() for email in os.environ["OUTLOOK_EMAIL"].split(",") if email.strip()]

    msg = MIMEText(body, _charset="utf-8")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(receivers)

    with smtplib.SMTP_SSL("smtp.naver.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, receivers, msg.as_string())

def check_all():
    found = []
    for city, url in SITES.items():
        try:
            res = requests.get(url, headers=HEADERS, timeout=20, verify=False)
            res.encoding = res.apparent_encoding
            soup = BeautifulSoup(res.text, "html.parser")

            for row in soup.find_all("tr"):
                text = " ".join(row.get_text(" ", strip=True).split())
                if not text:
                    continue
                has_today = any(d in text for d in today_formats)
                has_keyword = any(k in text for k in KEYWORDS)
                if has_today and has_keyword:
                    found.append(f"[{city}]\n{text[:100]}\n{url}")
        except Exception as e:
            print(f"{city} 확인 중 오류: {e}")

    if found:
        subject = f"[고시공고 알림] {today_formats[0]} 신규 공고 {len(found)}건"
        body = f"오늘({today_formats[0]}) 조건에 맞는 신규 고시공고입니다.\n\n" + "\n\n".join(found)
        send_email(subject, body)
    else:
        print("오늘 조건에 맞는 신규 공고가 없습니다.")

if __name__ == "__main__":
    check_all()
