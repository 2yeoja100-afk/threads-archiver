#!/usr/bin/env python3
"""Threads 장기 액세스 토큰(60일) 갱신. 만료 전에 실행해서 새 토큰을 GitHub Secret에 다시 넣으세요.

    THREADS_ACCESS_TOKEN=기존토큰 python refresh_token.py
"""
import json
import os
import sys
import urllib.parse
import urllib.request

token = os.environ.get("THREADS_ACCESS_TOKEN")
if not token:
    sys.exit("THREADS_ACCESS_TOKEN 환경변수가 필요합니다.")

url = "https://graph.threads.net/refresh_access_token?" + urllib.parse.urlencode(
    {"grant_type": "th_refresh_token", "access_token": token})
with urllib.request.urlopen(url, timeout=30) as resp:
    data = json.load(resp)
print("새 토큰:", data["access_token"])
print("유효기간(일):", round(data.get("expires_in", 0) / 86400))
