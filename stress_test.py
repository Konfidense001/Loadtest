import asyncio
import os
import sys
import time
from urllib.parse import urlparse

import aiohttp

MAX_CONCURRENCY = 50
MAX_TOTAL_REQUESTS = 2000
MAX_TIMEOUT = 30


def get_config():
    target_url = os.environ.get("TARGET_URL", "").strip()
    if not target_url:
        raise ValueError("TARGET_URL environment variable is required.")

    parsed = urlparse(target_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("TARGET_URL must be a valid http:// or https:// URL.")

    concurrency = max(1, min(MAX_CONCURRENCY, int(os.environ.get("CONCURRENCY", "10"))))
    total_requests = max(1, min(MAX_TOTAL_REQUESTS, int(os.environ.get("TOTAL_REQUESTS", "200"))))
    timeout_sec = max(1, min(MAX_TIMEOUT, int(os.environ.get("TIMEOUT", "5"))))

    return target_url, concurrency, total_requests, timeout_sec


def percentile(values, p):
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int((p / 100.0) * len(ordered) + 0.999999) - 1))
    return ordered[idx]


async def run():
    target_url, concurrency, total_requests, timeout_sec = get_config()
    print(f"Target URL:      {target_url}")
    print(f"Concurrency:     {concurrency} (max {MAX_CONCURRENCY})")
    print(f"Total Requests:  {total_requests} (max {MAX_TOTAL_REQUESTS})")
    print(f"Timeout:         {timeout_sec}s")
    print("TLS Verify:      enabled\n")

    codes = {"2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0, "err": 0}
    latencies_ms = []
    semaphore = asyncio.Semaphore(concurrency)
    client_timeout = aiohttp.ClientTimeout(total=timeout_sec)
    connector = aiohttp.TCPConnector(limit=concurrency)
    start_time = time.perf_counter()

    async def fetch(session):
        async with semaphore:
            t0 = time.perf_counter()
            try:
                async with session.get(target_url) as response:
                    await response.read()
                    latencies_ms.append((time.perf_counter() - t0) * 1000.0)
                    status = response.status
                    if 200 <= status < 300:
                        codes["2xx"] += 1
                    elif 300 <= status < 400:
                        codes["3xx"] += 1
                    elif 400 <= status < 500:
                        codes["4xx"] += 1
                    elif status >= 500:
                        codes["5xx"] += 1
                    else:
                        codes["err"] += 1
            except Exception:
                codes["err"] += 1

    async with aiohttp.ClientSession(connector=connector, timeout=client_timeout) as session:
        await asyncio.gather(*(fetch(session) for _ in range(total_requests)))

    elapsed = max(time.perf_counter() - start_time, 1e-6)
    completed = sum(codes.values())
    rps = completed / elapsed
    avg_ms = sum(latencies_ms) / len(latencies_ms) if latencies_ms else 0.0
    p95_ms = percentile(latencies_ms, 95)
    p99_ms = percentile(latencies_ms, 99)

    print("--- TEST COMPLETE ---")
    print(f"Elapsed:         {elapsed:.2f}s")
    print(f"Total Sent:      {completed}")
    print(f"RPS:             {rps:.2f}")
    print(f"Avg Latency:     {avg_ms:.1f}ms")
    print(f"p95 Latency:     {p95_ms:.1f}ms")
    print(f"p99 Latency:     {p99_ms:.1f}ms")
    print(
        f"Status Codes:    2xx={codes['2xx']} 3xx={codes['3xx']} "
        f"4xx={codes['4xx']} 5xx={codes['5xx']} err={codes['err']}"
    )


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\nTest stopped by user.")
        sys.exit(0)
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        sys.exit(1)
