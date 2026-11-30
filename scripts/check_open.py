"""원문 페이지를 직접 받아 마감 문구가 있는지 확인한다.

AI가 적은 open_check 문장만 믿지 않고, 코드가 원문 HTML에서
마감 표시를 찾는다. 단독 실행하면 리포트 JSON의 공고를 하나씩 검사해 출력한다.
"""
import json
import re
import sys
import urllib.request

# 사이트 구분 없이 마감 공고에만 붙는 문구
CLOSED_MARKERS = [
    "마감된 공고",
    "마감된 채용공고",
    "채용이 마감",
    "모집이 마감",
    "접수가 마감",
    "지원이 마감",
    "채용마감",
    "접수마감",
    "모집마감",
]

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        raw = res.read()
        charset = res.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


def visible_text(html):
    html = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", text)


def check(url):
    """('closed'|'open'|'unknown', 근거) 를 돌려준다."""
    try:
        html = fetch(url)
    except Exception as e:  # 네트워크 오류, 403 등
        return "unknown", f"원문 열기 실패: {type(e).__name__}"
    text = visible_text(html)
    for m in CLOSED_MARKERS:
        if m in text:
            return "closed", f"원문에 '{m}' 표시"
    # 본문 텍스트 없이 스크립트만 내려주는 페이지는 판단하지 않는다
    if len(text) < 300:
        return "unknown", f"본문 텍스트가 거의 없음({len(text)}자)"
    return "open", "마감 문구 없음"


if __name__ == "__main__":
    path = sys.argv[1]
    report = json.load(open(path, encoding="utf-8"))
    for job in report.get("jobs", []):
        status, why = check(job["url"])
        print(f"[{status}] {job['company']} | {job['title']} | {why} | {job['url']}")
    # 디버그: 첫 공고의 원문 일부
    if len(sys.argv) > 2 and report.get("jobs"):
        html = fetch(report["jobs"][0]["url"])
        print("--- raw length", len(html))
        for m in ["마감", "간편 지원", "지원하기"]:
            i = html.find(m)
            print(m, i, html[max(0, i - 120):i + 120].replace("\n", " ") if i >= 0 else "")
