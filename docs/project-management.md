# نگاشت تحقیق مدیریت پروژه به فروشگاه پوشه

فروشگاه پوشه عملاً با **پرامپت‌های مرحله‌ای و Pull Requestهای GitHub** مدیریت شد. در اجرای واقعی پروژه از Trello یا Jira استفاده نشد. این سند یک نگاشت پیشنهادی از مفاهیم تحقیق به کارهای ثبت‌شدهٔ پروژه است. [خلاصهٔ تحقیق Trello × Jira](research/trello-vs-jira.md)

## برد پیشنهادی Kanban

آماده‌سازی کار از Backlog به To Do می‌رسد. Doing به مرحلهٔ در حال اجرا، Review به مرحلهٔ آمادهٔ بازبینی Pull Request و Done به مرحلهٔ ادغام‌شده در `main` اختصاص دارد.

| Backlog | To Do | Doing | Review | Done |
|---|---|---|---|---|
| خالی | خالی | خالی | مرحلهٔ ۸، تحقیقات و مستندات تکمیلی | مرحله‌های ۱ تا ۷، به‌ترتیب کارت‌های جدول زیر |

### کارت‌های مراحل و شواهد Git

کامیت‌های جدول از شاخهٔ هر مرحله انتخاب شده‌اند و به کار انجام‌شده در همان کارت پیوند دارند.

| کارت | شاخهٔ Pull Request | کامیت‌های شاخه | Pull Request |
|---|---|---|---|
| ۱ · نیازمندی‌ها، معماری و اسکلت پروژه | `chore/stage-1-project-foundation` | [`cc409f9`][c1a]، [`e0cb964`][c1b] | [#1][pr1] |
| ۲ · کارخانهٔ برنامه، مدل‌ها و SQLite | `feat/stage-2-models` | [`468f086`][c2a]، [`b114739`][c2b] | [#2][pr2] |
| ۳ · احراز هویت و کاتالوگ | `feat/stage-3-auth-products` | [`5613279`][c3a]، [`4eaa785`][c3b] | [#3][pr3] |
| ۴ · سبد، ثبت سفارش و پرداخت شبیه‌سازی‌شده | `feat/stage-4-cart-orders` | [`8177e14`][c4a]، [`61566ec`][c4b] | [#4][pr4] |
| ۵ · پنل ادمین و رابط فارسی | `feat/stage-5-admin-ui` | [`dceee17`][c5a]، [`481aa32`][c5b] | [#5][pr5] |
| ۶ · آزمون‌های سیستم و پذیرش در مرورگر | `test/stage-6-browser-workflows` | [`e8e26a3`][c6a]، [`2528241`][c6b] | [#6][pr6] |
| ۷ · راهنمای پروژه و گزارش تجمیعی | `docs/stage-7-final-report` | [`1545f4e`][c7a]، [`6e83b00`][c7b] | [#7][pr7] |
| ۸ · تحقیقات، نگاشت‌ها و گزارش اجرای تست | `docs/stage-8-research` | [`8d01773`][c8a]، [`eefa77a`][c8b]، [`bf49e09`][c8c] | [#8][pr8] |

## Epicها و Storyهای پیشنهادی

شناسه‌های US-01 تا US-03 از سند داستان‌های کاربر آمده‌اند. حساب کاربری و ادمین در آن سند شناسهٔ مستقل ندارند. Storyهای پیشنهادی این دو Epic بر پایهٔ مسیر خریدِ دارای حساب و ارتباط مدیریت محصولات و سفارش‌ها با همان سناریوها نوشته شده‌اند. [داستان‌های کاربر](user-stories.md)

| Epic | Story پیشنهادی | ارتباط با شواهد پروژه |
|---|---|---|
| حساب کاربری | به‌عنوان مشتری می‌خواهم ثبت‌نام کنم و وارد حساب شوم تا خرید و سفارش‌های خود را پیگیری کنم. | جریان کامل حساب‌دار ذکرشده در سند داستان‌ها، مرتبط با US-03. ثبت‌نام و ورود در [مرحلهٔ ۳][pr3] و پیگیری سفارش در [تست سیستم](../tests/system/test_purchase_flow.py). |
| کاتالوگ | به‌عنوان مشتری می‌خواهم با نام یا توضیح جستجو کنم و فقط لباس‌های فعالِ منطبق را با قیمت تومان ببینم. | US-01 و [مرحلهٔ ۳][pr3]. |
| سبد خرید | به‌عنوان مشتری می‌خواهم تعداد دلخواه را در حد موجودی اضافه کنم، تعداد یا ردیف را تغییر دهم و مبلغ سبد خود را ببینم. | US-02 و [مرحلهٔ ۴][pr4]. |
| پرداخت | به‌عنوان مشتری می‌خواهم با اطلاعات معتبر گیرنده سفارش را ثبت کنم و پس از پرداخت شبیه‌سازی‌شده کد پیگیری بگیرم. موجودی کم و سبد خالی شود. | US-03 و [مرحلهٔ ۴][pr4]. |
| ادمین | به‌عنوان مدیر می‌خواهم محصول و موجودی را مدیریت کنم و سفارش ثبت‌شده را ببینم و وضعیت آن را به‌روزرسانی کنم. | Story تکمیلی برای داده‌های کاتالوگ در US-01 و سفارش حاصل از US-03. قابلیت‌ها در [مرحلهٔ ۵][pr5] و [تست‌های ادمین](../tests/integration/test_admin.py) ثبت شده‌اند. |

## انتخاب پیشنهادی برای این پروژه

**Trello** برای مقیاس فعلی این پروژهٔ دانشجویی مناسب‌تر است. جدول اسلاید ۱۵ یادگیری بسیار ساده، راه‌اندازی سریع و مدیریت بصری قوی را برای Trello ذکر می‌کند. هشت کارت مرحله‌ای و شواهد کامیت و Pull Request را می‌توان در یک برد سبک دید. قابلیت‌های پیشرفتهٔ Jira برای اسپرینت، Release، گردش‌کار و گزارش چابک زمانی کاربرد بیشتری پیدا می‌کنند که پروژه به برنامه‌ریزی اسپرینت یا هماهنگی چند تیم نیاز داشته باشد. [جدول مقایسهٔ تحقیق](research/trello-vs-jira.md#جدول-مقایسهٔ-اسلاید-۱۵)

[c1a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/cc409f974bf88789558b3fa836b5b0fd3057334c
[c1b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/e0cb964f359a7be8500c355b4df1bd496bb9cb74
[c2a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/468f086fc98ef296c06848c050dbdcce84f050c5
[c2b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/b1147399c9e9cf709af74b1c87cf55760074dbdc
[c3a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/5613279a9aa07332322684665207860d048f4e58
[c3b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/4eaa785d2ab954d6789fb143442ce7355b60eed5
[c4a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/8177e141228bf9232e26a80df987bc39ad1dafda
[c4b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/61566ec41ea5ca905912a46b9e8cd62da520754b
[c5a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/dceee17d5e6e22c77c37492689a52363f37fca16
[c5b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/481aa324253ddab2c41db35f09492b35e0d4e37d
[c6a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/e8e26a3b2ffef83d3df9d2ec680f3aaca5be1ea5
[c6b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/2528241995d30c81b5580597b4852ffbd4d6d739
[c7a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/1545f4e559904224dd72f779378c6b1c40c99b65
[c7b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/6e83b002b5ab28843d5cd6edd1fc74d6bc5e9645
[c8a]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/8d01773e37fcd081dba4a2e0e9c975e74e3652d0
[c8b]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/eefa77a8c3e319ef049c7b117eca2749aebff2f5
[c8c]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/commit/bf49e0924b851fba3d696e8bb892aa610d28a4b6
[pr1]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/1
[pr2]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/2
[pr3]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/3
[pr4]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/4
[pr5]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/5
[pr6]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/6
[pr7]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/7
[pr8]: https://github.com/minooaslani137853-boop/iranian-clothing-shop/pull/8
