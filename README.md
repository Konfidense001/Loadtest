# Loadtest

Parameterized GitHub Actions load test for **websites and staging environments you own or have explicit permission to test**.

## Trigger from GitHub Actions

1. Open the **Actions** tab → **Run Load Test**.
2. Click **Run workflow** and enter:
   - `target_url` (required): full `http://` or `https://` URL
   - `concurrency` (`1–50`, default `10`)
   - `total_requests` (`1–2000`, default `200`)
   - `timeout` (`1–30` seconds, default `5`)

## Trigger from PulseLoad Local

You can also dispatch this workflow directly from the PulseLoad Local app using a fine-grained GitHub token with **Actions: Read and write** permission scoped only to this repository.

## Local CLI

```bash
pip install aiohttp
TARGET_URL="https://your-staging-site.example" CONCURRENCY=10 TOTAL_REQUESTS=200 python stress_test.py
```

## Safeguards

- No hardcoded target URL.
- TLS certificate verification is enabled.
- Bounded to `50` concurrent workers, `2000` total requests, and a `5`-minute workflow timeout.