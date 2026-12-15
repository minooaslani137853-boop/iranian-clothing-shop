# گزارش نهایی پوشه تا مرحلهٔ ۱۹

| مرحله | تغییر | تست موفق | ادغام |
|---|---|---|---|
| 14 | طراحی و دسترس‌پذیری | [137](test-reports/stage14.xml) | [PR #14](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/14) |
| 15 | صفحهٔ شروع و خبرنامه | [139](test-reports/stage15.xml) | [PR #15](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/15) |
| 16 | کاتالوگ و مدیریت دسته‌ها | [144](test-reports/stage16.xml) | [PR #16](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/16) |
| 19 | ویترین و مدیریت تصاویر | [150](test-reports/stage19.xml) | [PR #17](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/17) |

## کارت مستقل رنگ‌ها در خانه

برای هر ترکیب رنگ و سایز یک محصول ثبت کنید. نام و دستهٔ رکوردهای یک مدل باید یکسان باشند. برای نمونه، دو سایز از یک مدل آبی و سه سایز از همان مدل سبز، دو کارت در فهرست اصلی می‌سازند. بخش تازه‌ها رنگ‌های موجود چهار مدل آخر را نشان می‌دهد. انتخاب رنگ، تصویر، قیمت، سایزها و کالای قابل خرید را تغییر می‌دهد. اگر سایز انتخابی موجود نباشد اولین سایز موجود آن رنگ نمایش داده می‌شود.

در مدیریت ← تصاویر ویترین، عکس محصول و در صورت تمایل «نمونه رنگ» را بارگذاری کنید. عکس مربعی بافت پارچه برای نمونه مناسب است. یک عکس برای هر رنگ کافی است و سایر سایزهای همان رنگ می‌توانند از آن استفاده کنند. دایره‌ها به ترتیب از نمونهٔ پارچه، نمای نزدیک عکس محصول یا رنگ ساده استفاده می‌کنند. برای نام رنگ ناشناخته و بدون عکس، دایره خاکستری است. تصاویر گزارش با دادهٔ آزمایشی و بدون عکس فروشگاهی تهیه شده‌اند.

اجرای کامل با Playwright و Chromium در 132.792 ثانیه، 157 قبولی شامل 23 واحد، 112 یکپارچه، 15 سیستم و 7 پذیرش داشت. شکست، خطا و ردشده صفر بود.

[PR #19](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/19) · [گزارش آزمون](test-reports/colors.xml) · [مرورگر](test-reports/colors-browser.json) · [خانه](test-reports/colors-home.png) · [موبایل](test-reports/colors-390.png) · [دسکتاپ](test-reports/colors-1440.png)

## تکمیل ویترین بر اساس تصاویر مرجع

منوی چندستونه، چهار کارت مربعی، بنرهای میان تازه‌ها و پرفروش‌ها، فهرست سه‌ستونی دسته در دسکتاپ و نمایش سریع به پوشه اضافه شدند. در پنجرهٔ نمایش سریع می‌توان تعداد را تغییر داد و کالا را به سبد فرستاد. بعضی پیوندهای منو تا زمان ثبت کالا برای آن دسته، نتیجهٔ خالی دارند.

در مدیریت، «تصاویر ویترین» برای عکس منو، عکس دوم محصول و تصاویر شش شعبه است. در «تماس و شعب» نشانی و راه تماس را وارد کنید. در ویرایش محصول از «مشخصات تکمیلی و نگهداری» برای ثبت کد مدل، فصل، جنس، سایز و دستور مراقبت استفاده کنید. اطلاعات در فایل‌های JSON کنار عکس‌ها در instance/media ذخیره می‌شوند. نسخهٔ پشتیبان این مسیر را همراه پایگاه داده نگه دارید.

برای جایگزینی طرح‌های گرافیکی از عکس‌های خود فروشگاه استفاده کنید. نسبت پیشنهادی هیرو ۳ به ۱، دسته ۱ به ۱، بنر ۱۰ به ۷ و محصول ۴۱ به ۵۰ است. تصاویر گزارش با دادهٔ آزمایشی ثبت شده‌اند. قیمت، تماس، عکس و نشان تجاری سایت مرجع وارد نشده‌اند. اتصال پرداخت اقساطی و موجودی جداگانهٔ شعب در این نسخه وجود ندارد.

نتیجهٔ اجرای کامل در 112.041 ثانیه، 153 قبولی شامل 23 واحد، 112 یکپارچه، 11 سیستم و 7 پذیرش بود. شکست، خطا و ردشده صفر بود. آزمون‌های مرورگر با Playwright و Chromium در ابعاد دسکتاپ و موبایل اجرا شدند. Selenium Manager درایور را دریافت نکرد.

`python -m pytest -q --junitxml=docs/test-reports/window.xml`

[PR #18](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/18) · [JUnit](test-reports/window.xml) · [مرورگر](test-reports/window-browser.json) · [دسکتاپ](test-reports/window-1600.png) · [موبایل](test-reports/window-390.png) · [منو](test-reports/window-menu.png) · [دسته‌ها](test-reports/window-departments.png) · [فهرست](test-reports/window-category.png) · [بنرها](test-reports/window-offers.png) · [محصول](test-reports/window-item-1600.png) · [چت](test-reports/window-chat-390.png) · [فوتر](test-reports/window-footer.png)

## مرحلهٔ ۱۹

مرحلهٔ ۱۹ روی آخرین main مرحلهٔ ۱۶ ساخته شد. ویترین راست‌به‌چپ با وزیرمتن، اسلایدر سه‌تایی، دسته‌ها، محصولات جدید، پرفروش‌ها، بنرها، دستیار و خبرنامه دارد. منوی موبایل، فیلتر کشویی، سبد با مبلغ نهایی و تم روشن یا تاریک در مسیر خرید فعال‌اند. پرفروش‌ها از سفارش‌های پرداخت‌شده محاسبه می‌شوند. تا پیش از فروش، این بخش پیام خالی دارد.

در پنل مدیریت وارد «تصاویر ویترین» در /admin/showcase شوید. جایگاه اسلاید، بنر، دسته یا محصول را انتخاب و فایل JPEG، PNG یا WebP را ذخیره کنید. سقف درخواست ۸ مگابایت و سقف تصویر ۲۰ مگاپیکسل است. برای اسلاید از عکس افقی با سوژه در سمت چپ، برای دسته و محصول از عکس عمودی و برای بنر از عکس مربعی استفاده کنید. فایل‌های بازکدگذاری‌شده در instance/media نگهداری می‌شوند. این مسیر باید پایدار، قابل‌نوشتن و در پشتیبان‌گیری لحاظ شود. جایگاه دسته با نام آن تعیین می‌شود. پس از تغییر نام دسته تصویر را دوباره انتخاب کنید.

چهار دستهٔ اول دارای کالا بر اساس ترتیب مدیریت در کارت‌های بزرگ نمایش داده می‌شوند و سایر دسته‌ها لینک کوچک دارند. کارت‌ها رنگ و سایز رکوردهای فعال هم‌نام در یک دسته را نمایش می‌دهند. برای عکس دوم، فایل محلی را در مسیر app/static/images/شناسه‌محصول/ بگذارید. تصاویر نمونهٔ قبلی catalog و cover.webp در ویترین نمایش داده نمی‌شوند. بدون عکس اختصاصی، تایپوگرافی و طرح خطی جای عکس را می‌گیرد. دسترسی به مرجع خارجی با ۴۰۳ بسته بود. چیدمان طبق شرح درخواست پیاده شد.

اجرای کامل با فرمان زیر 150 قبولی، صفر شکست، صفر خطا و صفر ردشده داشت. 23 تست واحد، 111 یکپارچه، 9 سیستم و 7 پذیرش. آزمون‌های مرورگر در Chromium 156 با Playwright اجرا شدند. Selenium Manager نتوانست درایور Chrome را دریافت کند. ابعاد موبایل در مرورگر شبیه‌سازی شد. تست ثبت سفارش با پرداخت آزمایشی انجام شد.

```bash
python -m pytest -q --junitxml=docs/test-reports/stage19.xml
```

[نتیجهٔ آزمون](test-reports/stage19.xml) · [مرورگر](test-reports/stage19-browser.json) · [دسکتاپ](test-reports/stage19-1440.png) · [موبایل](test-reports/stage19-360.png) · [دسکتاپ تاریک](test-reports/stage19-dark-1360.png) · [موبایل تاریک](test-reports/stage19-dark-390.png)

### شواهد تاریخی مرحلهٔ ۱۶

[نمای موبایل](test-reports/page390.jpg) · [نمای دسکتاپ](test-reports/page1360.jpg) · [دسته‌ها](test-reports/cat1360.jpg)

## مرحله 14

هویت مرجانی پوشه با وزیرمتن، هدر چسبان، فوتر اعتماد، حرکت سازگار با تنظیمات کاربر، بارگذاری جستجو، نشان جدید بر اساس چهار شناسه آخر، قوانین و حریم خصوصی. متن تعهدات پیش از فروش واقعی با سیاست فروشگاه تطبیق داده شود.

اجرای کامل با `python -m pytest -q --junitxml=docs/test-reports/stage14.xml` در Chromium و SQLite، 137 تست موفق بدون شکست یا رد شدن. [گزارش JUnit](test-reports/stage14.xml)

## مرحله 15

صفحه شروع در /products بدون فیلتر، با عکس تولیدشده، محصولات جدید، رتبه‌بندی فروش و نظرهای پایگاه داده، دستیار، پرسش‌ها و عضویت خبرنامه. ابتدا flask --app app upgrade-db را اجرا کنید. ایمیل در subscriber ذخیره می‌شود و ارسال گروهی متصل نیست. برای انتشار عمومی کد ۱۰٪، DISCOUNT_CODE و PUBLIC_OFFER_UNTIL (ثانیه یونیکس پایان کمپین) را همزمان تنظیم کنید. بدون مهلت، کد خصوصی می‌ماند. تست ساختار جدول‌ها برای subscriber به‌روز شد.

اجرای کامل با `python -m pytest -q --junitxml=docs/test-reports/stage15.xml` در Chromium و SQLite، 139 تست موفق بدون شکست یا رد شدن. [گزارش JUnit](test-reports/stage15.xml)

## مرحله 16

کاتالوگ نمونه با ۲۴۰ محصول در ۱۲ دسته و ۲۰ مدل در هر دسته. برای نصب یا ارتقا به ترتیب اجرا می‌شود.

```bash
python -m flask --app app upgrade-db
python -m flask --app app seed-catalog
```

دستور اول جدول‌های جدید را می‌سازد و دسته‌های متنی قبلی را ثبت می‌کند. دستور دوم به هر دستهٔ ثبت‌شده ۲۰ مدل نمونه می‌افزاید. کلید هر مدل در seed_entry ثبت می‌شود و اجرای دوباره مشخصات، قیمت یا موجودی قبلی را بازنویسی نمی‌کند. حذف محصول نمونه و اجرای مجدد باعث ساخت مجدد همان مدل می‌شود. برای فروشگاه واقعی از اجرای seed روی موجودی زنده پرهیز شود.

تصاویر app/static/images/catalog با هوش مصنوعی ساخته شده‌اند و نمونه‌اند. دسته‌های سفارشی از نزدیک‌ترین خانواده یا تصویر پیش‌فرض پیراهن استفاده می‌کنند. ادمین پیش از فروش واقعی عکس و مشخصات هر کالا را با موجودی واقعی تطبیق دهد و تصاویر نمونه را جایگزین کند.

در /admin/categories دو سطح دسته و زیردسته با رنگ، آیکون، ترتیب، تعداد مستقیم محصولات و وضعیت نمایش مدیریت می‌شود. حذف دستهٔ دارای کالا یا زیردسته مسدود است. در فرم محصول، اولین سایز پیشنهادی انتخاب می‌شود و بقیه در فهرست سایز در دسترس‌اند. هر ردیف محصول یک رنگ و اندازه دارد. برای تنوع‌های یک مدل نام و دسته را یکسان نگه دارید.

اجرای کامل با `python -m pytest -q --junitxml=docs/test-reports/stage16.xml` در Chromium و SQLite، 144 تست موفق بدون شکست یا رد شدن. [گزارش JUnit](test-reports/stage16.xml)


## سوابق تا پایان مرحلهٔ ۱۳

**۱۳۵ آزمون موفق، صفر شکست، صفر خطا و صفر ردشده** شامل ۲۳ واحد، ۱۰۱ یکپارچه، ۴ سیستم و ۷ پذیرش است. [مدارک و روند اجرا](test-reports/stage13.md) · [راهنمای انتشار](deploy-fa.md)

| مرحله | خروجی | PR |
|---|---|---|
| ۹ | مرور کاتالوگ، گالری، مدل‌ها، علاقه‌مندی، نظر، تخفیف و صفحات راهنما | [۹](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/9) |
| ۱۰ | گفتگوی مهمان و حساب، تاریخچه و صندوق ادمین با polling سه‌ثانیه‌ای | [۱۰](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/10) |
| ۱۱ | پیشنهاد موجودی فروشگاه، انتخاب مدل اختیاری، قوانین رنگ و تخمین سایز | [۱۱](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/11) |
| ۱۲ | تنظیمات تولید، امنیت، Docker، Actions و درخواست و تأیید زرین‌پال | [۱۲](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/12) |
| ۱۳ | هفت سناریوی مستقیم Playwright و گزارش تجمیعی | [۱۳](https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/13) |

## محدودهٔ ارزیابی و ریسک‌های انتشار

- تماس واقعی با مدل یا بانک و انتشار روی دامنه انجام نشده است. تراکنش‌های خرید مرورگر Mock هستند. تست زرین‌پال پاسخ درخواست و تأیید را شبیه‌سازی می‌کند. لغو یا بازنگشتن خریدار از بانک موجودی را رزرو نگه می‌دارد. رفع رزرو و بازپرداخت خودکار نیست. درخواست اولیهٔ بانک در قفل نوشتن SQLite انجام می‌شود.
- بدون کلید، راهنمای قانون‌محور فعال است. مدل فقط در انتخاب کالا دخالت دارد. تخمین اندازه جای جدول اختصاصی برند را نمی‌گیرد. فیلتر موضوع مبتنی بر کلیدواژه است. تاریخچهٔ چت استایل پس از بارگذاری مجدد باقی نمی‌ماند.
- علاقه‌مندی و دسترسی مهمان به نشست وابسته‌اند. پیام‌ها در بانک ذخیره می‌شوند. اعلان ادمین تا پاسخ یا تغییر وضعیت باقی می‌ماند. برای حجم زیاد، صفحه‌بندی گفتگو، سیاست حذف داده و محدودیت نرخ مشترک لازم است.
- عکس و محتوای تجاری واقعی، سیاست مرجوعی، مالیات و ارسال باید برای فروشگاه مقصد تعیین شوند. صفحات اطلاعاتی عمومی‌اند. ارزیابی موبایل با Chromium در عرض ۳۶۰ پیکسل انجام شد و پوشش همهٔ دستگاه‌ها یا ممیزی امنیتی نیست.

---

## آرشیو نسخه‌های پیشین

# گزارش نهایی تجمیعی فروشگاه پوشه

## معرفی و روش ساخت
فروشگاه آنلاین لباس ایرانی با Flask، SQLAlchemy و SQLite، رابط فارسی RTL، وزیرمتن محلی و قیمت صحیح تومان. کدنویسی، مستندسازی، طراحی، تست و آماده‌سازی کامیت‌ها در هفت مرحله توسط عامل AI و بدون ویرایش دستی کد انجام شد؛ انسان درخواست مراحل و ادغام PRها را انجام داده است. ادعای نتیجه تست تنها به شواهد اجرای واقعی محدود است.

## خلاصه مراحل
| مرحله | خروجی | شواهد تاریخی |
|---|---|---|
| ۱ | نیازمندی‌ها، داستان‌های کاربر، معماری، ER و اسکلت Flask/pytest. | تستی وجود نداشت؛ خروج اولیه pytest کد ۵ بود و قبولی محسوب نشد. |
| ۲ | کارخانه برنامه، تنظیمات، SQLAlchemy، SQLite و قیود مدل‌ها. | ۲۳ تست مدل و کارخانه موفق؛ منبع: stage-2.xml. |
| ۳ | ثبت‌نام و ورود scrypt، جستجو و فیلترها، صفحات RTL و ارتقای دیتابیس. | ۵۶ تست موفق: ۲۳ واحد و ۳۳ یکپارچه؛ منبع: stage-3.xml. |
| ۴ | سبد، checkout اتمیک، پرداخت Mock، تأیید و تاریخچه با مالکیت. | ۸۳ تست موفق: ۲۳ واحد و ۶۰ یکپارچه؛ منبع: stage-4.xml. |
| ۵ | پنل ادمین، مدیریت موجودی و سفارش، UI مینیمال، وزیرمتن و خطاهای فارسی. | ۱۱۵ تست موفق: ۲۳ واحد و ۹۲ یکپارچه؛ منبع: stage-5.xml. |
| ۶ | یک فرآیند System و سه سناریوی پذیرش روی سایت زنده؛ Selenium و fallback به Playwright. | ۱۱۹ تست موفق: ۲۳ واحد، ۹۲ یکپارچه، ۱ سیستم، ۳ پذیرش؛ منبع: stage-6.xml. |
| ۷ | README یکپارچه، اجرای دوباره کل suite و گزارش تجمیعی قابل بازتولید. | منبع تاریخی: stage-7.xml. |
| ۸ | آرشیو و خلاصهٔ دو تحقیق و نگاشت آن‌ها به مدیریت پروژه و تست‌های فروشگاه. | نتیجهٔ اجرای مرحلهٔ ۸ در stage-8.md ثبت می‌شود. |

منابع تاریخی در [test-reports](test-reports/) نگهداری می‌شوند؛ این اعداد به اجرای فعلی نسبت داده نشده‌اند.

## مرحلهٔ ۸ و تحقیقات تکمیلی

فایل‌های اصلی و خلاصه‌های فارسی دو تحقیق مینو اصلانی به مستندات فروشگاه اضافه شدند. نگاشت مدیریت پروژه از داستان‌های کاربر و شواهد Git و نگاشت تست از آزمون‌های موجود و اجرای واقعی استفاده می‌کند.

[خلاصهٔ Trello و Jira](research/trello-vs-jira.md) · [خلاصهٔ ابزارهای تست خودکار](research/test-automation-tools.md) · [نگاشت مدیریت پروژه](project-management.md) · [نگاشت ابزارهای تست](test-tools-mapping.md) · [گزارش اجرای مرحلهٔ ۸](test-reports/stage-8.md)

## اجرای نهایی مرحلهٔ ۸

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

[جزئیات اجرای مرحلهٔ ۸](test-reports/stage-8.md)

Unit شامل مدل‌ها، قیود، کارخانه و ماندگاری دیتابیس است. Integration شامل احراز هویت، کاتالوگ، سبد، پرداخت، rollback، خرید هم‌زمان و مجوز ادمین است. System فرآیند حساب‌دار ثبت‌نام تا جستجو، سبد، پرداخت Mock، تأیید، تاریخچه و سبد خالی را اجرا می‌کند. Acceptance شامل US-01 جستجو، US-02 افزودن/تغییر/حذف و US-03 تکمیل خرید با حالت خطا است.

تست‌های System و Acceptance روی سرور HTTP واقعی، پورت آزاد و فایل SQLite مستقل اجرا می‌شوند؛ فرم‌ها توسط مرورگر و CSRF واقعی ارسال می‌شوند. تغییر موجودی، snapshot سفارش و مبلغ در دیتابیس نیز بررسی می‌شوند. داده شخصی آزمون ساختگی است و هیچ اطلاعات کارت دریافت یا ذخیره نمی‌شود. پرداخت شبکه بانکی تست نشده است.

## Selenium و Playwright
در بررسی مرحله ۶ cache پیش‌فرض فقط‌خواندنی بود؛ مسیر موقت قابل نوشتن تنظیم شد. علت واقعی انتخاب backend در اجرای نهایی:
```text
NoSuchDriverException: Unable to obtain driver for chrome; For documentation on this error, please visit: https://www.selenium.dev/documentation/webdriver/troubleshooting/errors/driver_location
[2026-11-28T14:29:38Z ERROR selenium_manager::logger] error sending request for url (https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json)

    Caused by:
        0: client error (Connect)
        1: tunnel error: unsuccessful
```
فقط شکست startup Selenium باعث fallback می‌شود؛ assertion شکست‌خورده تغییر backend نمی‌دهد. اگر هر دو اجرا نشوند، error ثبت می‌شود، نه skip یا نتیجه ساختگی. نسخه‌ها و شمارش‌ها از metadata و XML همین اجرا استخراج شده‌اند.

## معماری و راه‌اندازی
کارخانه Flask، blueprintهای فروشگاه/سفارش/ادمین، شش مدل رابطه‌ای و مرز PaymentGateway، همراه با checkout تراکنشی SQLite استفاده می‌شوند. برای نصب، کلید نشست، upgrade-db، ثبت حساب و اعطای نقش CLI، [README](../README.md) را ببینید. تصاویر محصول محلی‌اند و وزیرمتن با مجوز OFL در مخزن قرار دارد.

## کامیت‌ها
تاریخچهٔ زیر تا کامیت مبنای اجرا از Git خوانده شد.

- `abb733c` — Initial commit
- `cc409f9` — docs: define Persian shop requirements and architecture
- `e0cb964` — chore: scaffold Flask project and testing directories
- `da7f8ae` — Merge pull request #1 from minooaslani137853-boop/chore/stage-1-project-foundation
- `468f086` — feat: add application factory and SQLite SQLAlchemy models
- `b114739` — test: verify model constraints and persist stage 2 results
- `80f9eed` — Merge pull request #2 from minooaslani137853-boop/feat/stage-2-models
- `5613279` — feat: add session authentication and Persian product catalog
- `4eaa785` — test: record stage 3 integration and regression results
- `a9aae8b` — Merge pull request #3 from minooaslani137853-boop/feat/stage-3-auth-products
- `8177e14` — feat: add stock-aware cart, atomic mock checkout and order history
- `61566ec` — test: record stage 4 checkout and concurrency validation
- `f138ba8` — Merge pull request #4 from minooaslani137853-boop/feat/stage-4-cart-orders
- `dceee17` — feat: add administrator management and responsive Persian storefront
- `481aa32` — test: verify admin authorization and record stage 5 UI validation
- `b7fd464` — Merge pull request #5 from minooaslani137853-boop/feat/stage-5-admin-ui
- `e8e26a3` — test: add live browser purchase and user story acceptance suites
- `2528241` — docs: publish actual stage 6 results for all test levels
- `cb01cd3` — Merge pull request #6 from minooaslani137853-boop/test/stage-6-browser-workflows
- `1545f4e` — docs: finalize project guide and reproducible aggregate reporting
- `6e83b00` — docs: record final aggregate report and actual full-suite results
- `072d114` — Merge pull request #7 from minooaslani137853-boop/docs/stage-7-final-report
- `8d01773` — docs: archive and summarize stage 8 research slides

## محدودیت‌های شناخته‌شده
- پرداخت فقط Mock است؛ زرین‌پال، callback و verify واقعی فعال نیستند. هیچ اطلاعات کارت دریافت یا ذخیره نمی‌شود.
- تماس درگاه واقعی نیازمند جریان pending/redirect/verify خارج از قفل SQLite و طراحی رزرو/انقضای موجودی است.
- لغو و بازپرداخت، ارسال واقعی، مالیات، تخفیف، آپلود تصویر و تنوع چندسایز/رنگ برای یک محصول وجود ندارند.
- تاریخچه مهمان به cookie همان سبد وابسته است؛ سفارش مهمان به حساب منتقل نمی‌شود.
- بازیابی رمز، تأیید ایمیل، محدودسازی تلاش ورود و ممیزی جامع امنیت پیاده‌سازی نشده‌اند.
- SQLite برای بار نوشتن بالا محدود است؛ جستجو در حافظه و بدون صفحه‌بندی برای کاتالوگ بزرگ نیازمند بازطراحی است.
- upgrade-db فقط ارتقاهای مشخص این پروژه را انجام می‌دهد؛ migration عمومی و قفل کامل وابستگی‌های گذرا وجود ندارند.
- repositories هنوز اسکلت است؛ بخشی از orchestration و ORM در routeهای سفارش قرار دارد.
- سرور توسعه و debug برای تولید مناسب نیستند؛ HTTPS، کلید پایدار، تنظیم cookie امن و استقرار WSGI جداگانه لازم‌اند.
- نتیجه Playwright به معنی موفقیت Selenium نیست؛ ابزار جایگزین و علت واقعی آن پایین ثبت شده‌اند.

## شواهد و بازتولید
گزارش‌ساز فایل‌های تاریخی مرحلهٔ ۶ را پس از اجرای fixture بازمی‌گرداند و کد خروج pytest را حفظ می‌کند. شواهد مرحلهٔ ۷ شامل XML، اطلاعات مرورگر و تصاویر `stage-7-test_*.png` است. قبولی آزمون‌ها فقط قابلیت‌های بررسی‌شده را اثبات می‌کند.

[نسخهٔ HTML گزارش تجمیعی](final-report.html) · [HTML مرحلهٔ ۷](test-reports/stage-7.html) · [JUnit XML مرحلهٔ ۷](test-reports/stage-7.xml) · [metadata مرورگر مرحلهٔ ۷](test-reports/stage-7-browser.json)
