# گزارش اجرای تست‌های مرحلهٔ ۸

تمام تست‌های پوشهٔ `tests` در یک اجرای pytest بررسی شدند. جدول بر اساس پرونده‌های آزمون در JUnit XML همین اجرا تولید شده است.

- شروع (Asia/Tehran): 2026-11-28T17:59:37.269019+03:30
- کامیت مبنای اجرا: `8d01773e37fcd081dba4a2e0e9c975e74e3652d0`
- فرمان بازتولید: `python scripts/run_final_report.py --stage-8`
- کد خروج واقعی pytest: **0**
- مرورگر: **Playwright headless / Chromium 156.0.8078.79**

| نوع | Passed | Failed | Error | Skipped | مجموع |
|---|---:|---:|---:|---:|---:|
| Unit | 23 | 0 | 0 | 0 | 23 |
| Integration | 92 | 0 | 0 | 0 | 92 |
| System | 1 | 0 | 0 | 0 | 1 |
| Acceptance | 3 | 0 | 0 | 0 | 3 |
| کل | 119 | 0 | 0 | 0 | 119 |

زمان ثبت‌شده در JUnit XML برابر با 26.554 ثانیه است.

## راه‌اندازی مرورگر

```text
NoSuchDriverException: Unable to obtain driver for chrome; For documentation on this error, please visit: https://www.selenium.dev/documentation/webdriver/troubleshooting/errors/driver_location
[2026-11-28T14:29:38Z ERROR selenium_manager::logger] error sending request for url (https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json)

    Caused by:
        0: client error (Connect)
        1: tunnel error: unsuccessful
```

آزمون‌های مرورگری روی سرور HTTP محلی و SQLite موقت اجرا می‌شوند و مسیر خرید از درگاه شبیه‌سازی‌شدهٔ برنامه می‌گذرد. [نگاشت ابزارها به آزمون‌ها](../test-tools-mapping.md)
