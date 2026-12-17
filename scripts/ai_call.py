#!/usr/bin/env python3
"""Gemini API를 한 번 호출하고 상태 코드와 응답 본문 원문을 출력한다.

- 표준 라이브러리만 사용 (Python 3.10+)
- API 키는 환경변수 GEMINI_API_KEY 에서만 읽는다. 코드와 출력에 키 값은 절대 남지 않는다.
- 모델 이름은 환경변수 GEMINI_MODEL 로 지정. 없으면 사용 가능한 모델 목록에서 flash 모델을 자동 선택.

사용법:
    python3 ai_call.py --list                 # generateContent 가능한 모델 목록
    python3 ai_call.py "클라우드를 한 문장으로 설명해줘"
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = "https://generativelanguage.googleapis.com/v1beta"
# 일부 서비스는 기본 User-Agent(Python-urllib/x.y)를 막기 때문에 명시적으로 지정한다.
HEADERS_BASE = {"User-Agent": "cloud-mission/1.0", "Content-Type": "application/json"}


def get_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        sys.exit("GEMINI_API_KEY 환경변수가 비어 있습니다. 먼저: read -rs GEMINI_API_KEY && export GEMINI_API_KEY")
    return key


def request(method: str, url: str, body: dict | None = None):
    headers = dict(HEADERS_BASE, **{"x-goog-api-key": get_key()})  # 키는 URL이 아니라 헤더로 보낸다
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:          # 4xx/5xx: 상태 코드와 오류 본문을 그대로 돌려준다
        return e.code, e.read().decode()
    except urllib.error.URLError as e:           # DNS 실패, 연결 거부, 타임아웃 등
        sys.exit(f"요청 실패(응답 없음): {e.reason}")


def list_models() -> list[str]:
    status, text = request("GET", f"{BASE}/models?pageSize=200")
    if status != 200:
        sys.exit(f"모델 목록 조회 실패\nHTTP {status}\n{text}")
    return [m["name"].removeprefix("models/")
            for m in json.loads(text).get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])]


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        print("\n".join(list_models()))
        return

    prompt = " ".join(sys.argv[1:]) or "클라우드 컴퓨팅을 한 문장으로 설명해줘."
    model = os.environ.get("GEMINI_MODEL") or next(
        (m for m in list_models() if "flash" in m and "lite" not in m), None)
    if not model:
        sys.exit("사용할 모델을 찾지 못했습니다. --list 로 확인 후 GEMINI_MODEL 을 지정하세요.")

    url = f"{BASE}/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    print(f"POST {url}")            # 기록용: 엔드포인트와 요청 본문 (키 없음)
    print(f"request body: {json.dumps(body, ensure_ascii=False)}")
    status, text = request("POST", url, body)
    print(f"HTTP {status}")
    print(text)                     # 응답 본문 원문 그대로


if __name__ == "__main__":
    main()
