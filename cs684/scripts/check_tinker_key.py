"""Check that the TINKER_API_KEY in cs684/.env works, without printing the key.

Usage: python cs684/scripts/check_tinker_key.py
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values
from openai import OpenAI

CS684 = Path(__file__).resolve().parents[1]
DEFAULT_URL = "https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1"


def main() -> int:
    vals = dotenv_values(CS684 / ".env")
    key = (vals.get("TINKER_API_KEY") or "").strip().strip('"').strip("'")
    url = (vals.get("TINKER_BASE_URL") or DEFAULT_URL).strip()
    shell_key = os.environ.get("TINKER_API_KEY")
    print(f".env key: length={len(key)}, prefix={key[:4]!r}")
    print(f"shell already has TINKER_API_KEY: {shell_key is not None}"
          + (f" (same as .env: {shell_key == key})" if shell_key is not None else ""))
    print(f"base_url: {url}")
    if not key:
        print("FAIL: no key in cs684/.env")
        return 1
    client = OpenAI(api_key=key, base_url=url)
    try:
        r = client.chat.completions.create(
            model="thinkingmachines/Inkling-2-Mini:peft:65536:free",
            messages=[{"role": "user", "content": "Reply with the single word: ok"}],
            max_tokens=16,
        )
        print("OK:", repr((r.choices[0].message.content or "")[:50]))
        return 0
    except Exception as exc:  # report status only
        print("FAIL:", type(exc).__name__, str(exc)[:300])
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
