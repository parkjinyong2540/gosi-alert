import os
import smtplib
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from bs4 import BeautifulSoup

# 한국 시간(KST) 기준 오늘 날짜
KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime("%Y-%m-%d")
TODAY_DOT = datetime.now(KST).strftime("%Y.%m.%d")

SITES = {
    "나주시": "https://www.naju.go.kr/www/administration/notice/gosi_new",
    "장성군": "https://www.jangseong.go.kr/home/www/news/jangseong/announcement",
    "영광군": "https://www.yeonggwang.go.kr/bbs/?b_id=news_notice&site=headquarter_new&mn=9054",
    "영암군": "https://www.yeongam.go.kr/home/www/open_information/yeongam_news/announcement/announcement_01/yeongam.go",
    "함평군": "https://www.hampyeong.go.kr/pg/GosiList.do?pageId=www273&notAncmtSeCode=01,03,04",
    "화순군": "https://eminwon.hwasun.go.kr/emwp/gov/mogaha/ntis/web/ofr/action/OfrAction.do",
    "무안군": "https://www.muan.go.kr/www/openmuan/new/announcement",
    "신안군": "https://www.shinan.go.kr/home/www/openinfo/participation_07/participation_07_04/page.wscms",
    "전남광주통합특별시": "https://www.jeonnam-gwangju.go.kr/contentsView.do?pageId=jngj24",
}

KEYWORDS = ["방제", "벼", "화상병", "토마토", "농약", "육묘상", "병해충"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def check_sites():
    matched_notices = []

    for region, url in SITES.items():
        try:
            response = requests.get(url, headers=HEADERS, timeout=20)
            response.encoding = response.apparent_encoding
            soup = BeautifulSoup(response.text, "html.parser")

            rows = soup.find_all("tr")
            for row in rows:
                text = row.get_text(" ", strip=True)
                if (TODAY in text or TODAY_DOT in text) and any(kw in text for kw in KEYWORDS):
                    matched_kw = [kw for kw in KEYWORDS if kw in text]
                    matched_notices.append({
                        "region": region,
                        "url": url,
                        "keywords": ", ".join(matched_kw),
                        "text": text[:120] + ("..." if len(text) > 120 else "")
                    })
        except Exception as e:
            print(f"{region} 확인 중 오류: {e}")

    return matched_notices


def send_email(notices):
    naver_user = os.environ["NAVER_USER"]
    naver_password = os.environ["NAVER_PASSWORD"]
    recipients = [email.strip() for email in os.environ["OUTLOOK_EMAIL"].split(",") if email.strip()]

    now_str = datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    subject = f"[고시공고 알림] {TODAY} 신규 공고 {len(notices)}건 발견"

    items_html = ""
    for item in notices:
        items_html += f"""
        <div style="border:1px solid #ddd; border-radius:8px; padding:14px; margin-bottom:12px; background-color:#fafafa;">
            <div style="margin-bottom:6px;">
                <strong style="font-size:16px; color:#1a73e8;">[{item['region']}]</strong>
                <span style="background:#e8f0fe; color:#1967d2; padding:2px 8px; border-radius:12px; font-size:12px; margin-left:6px;">
                    키워드: {item['keywords']}
                </span>
            </div>
            <div style="font-size:14px; color:#333; margin-bottom:10px; line-height:1.5;">
                {item['text']}
            </div>
            <a href="{item['url']}" target="_blank"
               style="display:inline-block; padding:8px 14px; background-color:#1a73e8; color:#ffffff; text-decoration:none; border-radius:5px; font-size:13px; font-weight:bold;">
                {item['region']} 고시공고 바로가기 →
            </a>
        </div>
        """

    html_body = f"""
    <html>
      <body style="font-family: 'Malgun Gothic', Arial, sans-serif; color:#222; padding:10px;">
        <h2 style="color:#111; border-bottom:2px solid #1a73e8; padding-bottom:8px;">
          시군별 신규 고시공고 알림 ({now_str} 기준)
        </h2>
        <p style="font-size:14px; color:#555;">
          아래 버튼을 클릭하면 해당 지자체 고시공고 페이지로 바로 이동합니다.
        </p>
        {items_html}
      </body>
    </html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = naver_user
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP("smtp.naver.com", 587) as server:
        server.starttls()
        server.login(naver_user, naver_password)
        server.sendmail(naver_user, recipients, msg.as_string())

    print(f"메일 발송 완료: {len(notices)}건 -> {recipients}")


if __name__ == "__main__":
    results = check_sites()
    if results:
        send_email(results)
    else:
        print("오늘 조건에 맞는 신규 공고가 없습니다.")
