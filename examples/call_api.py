#!/usr/bin/env python3
"""anima API 서버를 호출해 그림 한 장을 받는 예제.

사용법:
    ANIMA_BASE_URL=https://... ANIMA_TOKEN=... python3 call_api.py "프롬프트"

토큰은 환경변수로만 전달하세요. 코드에 직접 쓰지 마세요.
"""
import json
import os
import sys
import time
import urllib.request

BASE_URL = os.environ["ANIMA_BASE_URL"].rstrip("/")
TOKEN = os.environ["ANIMA_TOKEN"]


def request(method, path, data=None, timeout=180):
    req = urllib.request.Request(
        BASE_URL + path,
        method=method,
        data=json.dumps(data).encode() if data else None,
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def main():
    prompt = sys.argv[1] if len(sys.argv) > 1 else (
        "adult woman, anime style, cafe, sitting by window, soft daylight"
    )
    body = request("POST", "/generate", {
        "prompt": prompt,
        "width": 512,
        "height": 512,
        "steps": 4,
        "seed": 42,
    })
    request_id = json.loads(body)["request_id"]
    print("request_id:", request_id)

    while True:
        time.sleep(15)
        status = json.loads(request("GET", f"/status/{request_id}", timeout=60))
        print(status.get("status"))
        if status.get("status") == "completed":
            image = request("GET", status["image_url"], timeout=60)
            with open("output.png", "wb") as f:
                f.write(image)
            print("saved output.png", len(image), "bytes")
            break
        if status.get("status") in ("failed", "error"):
            print("failed:", status)
            break


if __name__ == "__main__":
    main()
