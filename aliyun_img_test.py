#!/usr/bin/env python3
"""
Aliyun Maas image generation quick check (DashScope native multimodal).
Usage:
  python3 aliyun_img_test.py [prompt]

Image generation is NOT exposed via the OpenAI compatible endpoint on Maas.
Must hit the multimodal-generation service directly.
"""
import os
import sys
import time

import requests

# Maas compatible-mode base; multimodal generation uses the same host, different path.
HOST = "https://token-plan.cn-beijing.maas.aliyuncs.com"
API_KEY = "sk-sp-H.XIEII.gE0v.MEQCIGFfgWkYnN422twkVm5Vpk03He3CZnehJdAEpTObXCuZAiA6NrsdFNPl1AfXxGihcQyi4ahv4KBAEDn2bDISI2nr5A"
MODEL = "wan2.7-image"
ENDPOINT = f"{HOST}/api/v1/services/aigc/multimodal-generation/generation"

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT_DIR, exist_ok=True)


def main() -> int:
    prompt = " ".join(sys.argv[1:]).strip() or "500kW-2MWh白色工商业储能柜整齐排列于厂区，会议桌上放置标注“4套NPV决策路径”的文档及储能行业白皮书，体现工商业长决策周期属性，严谨商务写实风格，8k高清，尺寸对应：小红书3:4（768 * 1024）"
    print(f"[info] endpoint = {ENDPOINT}")
    print(f"[info] model    = {MODEL}")
    print(f"[info] prompt   = {prompt!r}")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "input": {
            "messages": [
                {"role": "user", "content": [{"text": prompt}]}
            ]
        },
        "parameters": {
            "prompt_extend": True,
            "watermark": False,
            "n": 1,
            "negative_prompt": "",
            "size": "1280*1280",
        },
    }

    t0 = time.time()
    try:
        resp = requests.post(ENDPOINT, headers=headers, json=payload, timeout=180)
    except requests.RequestException as exc:
        print(f"[error] request failed: {exc}")
        return 1

    print(f"[info] HTTP {resp.status_code} in {time.time()-t0:.2f}s")
    if resp.status_code >= 400:
        print(resp.text[:2000])
        return 2

    data = resp.json()
    # Expected: output.choices[0].message.content[0].image == image URL
    try:
        url_out = data["output"]["choices"][0]["message"]["content"][0]["image"]
    except (KeyError, IndexError, TypeError):
        print("[warn] unexpected response shape:")
        print(data)
        return 4

    print(f"[info] image url = {url_out}")

    # Download
    try:
        img = requests.get(url_out, timeout=60)
        img.raise_for_status()
    except requests.RequestException as exc:
        print(f"[error] image download failed: {exc}")
        return 5

    ts = time.strftime("%Y%m%d-%H%M%S")
    path = os.path.join(OUT_DIR, f"wan27-{ts}.png")
    with open(path, "wb") as fh:
        fh.write(img.content)
    print(f"[ok] saved {path} ({len(img.content) // 1024} KB)")

    # Quick magic-byte sanity check
    head = img.content[:8]
    if head[:8].startswith(b"\x89PNG\r\n\x1a\n"):
        print("[ok] PNG signature verified")
    else:
        print(f"[warn] non-PNG header: {head!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())