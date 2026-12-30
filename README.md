# 🤖 NewsReaderBot

<!-- ⚠️ توجه: این ربات هنوز منتشر نشده و در حال توسعه است. به‌محض آماده‌سازی، لینک دسترسی به ربات در همین صفحه قرار خواهد گرفت. -->

## 🧭 معرفی

یک ربات تلگرام هوشمند برای دریافت اخبار شخصی‌سازیِشده از [NewsAPI.org](https://newsapi.org/)

---

## 🌟 ویژگی‌های کلیدی

* دریافت اخبار مرتبط با **موضوعات دلخواه کاربر**
* امکان **انتخاب منابع خبری** معتبر مانند CNN، BBC، NYTimes، و...
* رابط کاربری تعاملی با **دکمه‌های دو سطحی** برای مدیریت ترجیحات
* دسته‌بندی موضوعات و منابع به صورت گروهی و قابل پیمایش
* **پشتیبانی کامل از زبان فارسی و انگلیسی** با حفظ زبان در تمام بخش‌ها
* فیلتر اخبار به زبان انگلیسی
* پشتیبانی از **SQLAlchemy ORM** و **مهاجرت پایگاه داده با Alembic**
* **اسکریپت‌های نصب و تست خودکار** برای سهولت راه‌اندازی
* معماری مقیاس‌پذیر و قابل گسترش

---
## 🧱 ساختار پایگاه داده

| جدول           | شرح                                             |
| -------------- | ----------------------------------------------- |
| `users`        | اطلاعات کاربران (شناسه، نام، فعالیت اخیر و...)  |
| `user_topics`  | ترجیحات موضوعی کاربران (با دسته‌بندی)           |
| `user_sources` | ترجیحات منابع خبری برای هر کاربر (فعال/غیرفعال) |

---

## 🗂 دسته‌بندی موضوعات و منابع خبری

### 🧠 دسته‌های موضوعی

| گروه اصلی        | نمونه موضوعات                      |
| ---------------- | ---------------------------------- |
| فناوری و دیجیتال | AI، Programming، Cybersecurity     |
| علم و آموزش      | Science، Health، Space             |
| سیاست و اقتصاد   | Politics، Economy، Business        |
| فرهنگ و رسانه    | Movies، Music، Entertainment       |
| اجتماع           | Human Rights، Society، Immigration |
| ورزش و بازی      | Football، Sports، Gaming           |
| منطقه‌ای         | Iran News، US News، Middle East    |

### 🌐 دسته‌های منابع خبری

| گروه منابع          | نمونه وب‌سایت‌ها                    |
| ------------------- | ----------------------------------- |
| بین‌المللی          | CNN, BBC, NYTimes, Reuters          |
| فناوری              | The Verge, TechCrunch, WIRED        |
| سیاست آمریکا        | Politico, Fox News, NBC             |
| خاورمیانه (English) | Al-Monitor, Arab News, Tehran Times |
---
### 🧰 پیش‌نیازها

* Python 3.8 یا بالاتر
* ساخت ربات در [BotFather](https://t.me/BotFather)
* دریافت API Key از [NewsAPI](https://newsapi.org/)
* Git (برای کلون کردن پروژه)

---

### ⚙️ نصب و راه‌اندازی محلی

This service runs on Python 3.12 as a FastAPI Vercel Function. Install with
`pip install -r requirements-dev.txt`, create `.env` with all required runtime
variables, run `python -m alembic upgrade head`, then use `uvicorn main:app`.

For Supabase, use the shared transaction-pooler URL (port 6543,
`sslmode=require`) as `DATABASE_URL` and a separate direct/session connection
as `MIGRATION_DATABASE_URL`. The deployed app never migrates or creates tables
at startup. Store `BOT_TOKEN`, `API_KEY`, `DATABASE_URL`,
`TELEGRAM_WEBHOOK_SECRET`, and `SCHEDULED_NEWS_SECRET` as Vercel Secret
environment variables. `vercel.json` caps the Hobby Function at 300 seconds.

#### نصب دستی

```bash
# نصب کتابخانه‌ها
pip install -r requirements.txt

# راه‌اندازی پایگاه داده
python -m alembic upgrade head

# اجرای تست‌ها (روی PostgreSQL واقعی؛ جزئیات در docs/testing.md)
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/newsbot_test python -m pytest
```

#### 🚀 اجرای ربات

```bash
# اجرای FastAPI محلی
uvicorn main:app --reload

```
---
## 📱 دستورات ربات
| دستور      | عملکرد                              |
| ---------- | ----------------------------------- |
| `/start`   | شروع و ثبت نام کاربر                |
| `/help`    | نمایش راهنمای دستورات               |
| `/news`    | دریافت اخبار شخصی‌سازی‌شده          |
| `/topics`  | مدیریت موضوعات خبری (دسته‌بندی شده) |
| `/sources` | مدیریت منابع خبری (دسته‌بندی شده)   |
| `/info`    | نمایش ترجیحات فعلی                  |
| `/language`| تغییر زبان ربات (فارسی/انگلیسی)     |

---
## 📸 نمونه رابط کاربری

![پیام تلگرام](src/preview.gif)


---
### 🧪 تست و عیب‌یابی

تست‌ها روی **Python 3.12** و یک پایگاه داده واقعی **PostgreSQL** اجرا می‌شوند. اگر `TEST_DATABASE_URL` تنظیم نشده یا پایگاه داده در دسترس نباشد، تست‌ها با پیام واضح خطا می‌دهند و هرگز به SQLite برنمی‌گردند. این پایگاه داده باید اختصاصی تست باشد، چون اسکیما‌ی `public` آن بازنشانی می‌شود.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
createdb newsbot_test

TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/newsbot_test python -m pytest
```

راهنمای کامل تست و مهاجرت‌ها: `docs/testing.md`

#### عیب‌یابی مشکلات رایج

**مشکل اتصال شبکه:**
```bash
# بررسی تنظیمات فایروال
# اطمینان از دسترسی به اینترنت
# بررسی کلیدهای API
```

**مشکل زبان:**
- ربات از زبان‌های فارسی و انگلیسی پشتیبانی می‌کند
- زبان انتخاب شده در تمام بخش‌ها حفظ می‌شود

---


### 🔄 مهاجرت از نسخه قدیمی

#### مرحله ۱: پشتیبان‌گیری
```bash
# پشتیبان‌گیری از دیتابیس قدیمی
cp subscribers.db subscribers_backup.db
```

#### مرحله ۲: نصب وابستگی‌های جدید
```bash
# نصب کتابخانه‌های جدید
pip install sqlalchemy alembic python-dotenv

# اجرای مهاجرت‌ها با اتصال جداگانه در صورت نیاز
MIGRATION_DATABASE_URL=postgresql://... python -m alembic upgrade head
```

#### مرحله ۳: راه‌اندازی پایگاه داده جدید
```bash
# اجرای مهاجرت‌های پایگاه داده
python -m alembic upgrade head

# اجرای تست‌ها روی یک PostgreSQL تست اختصاصی
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/newsbot_test python -m pytest
```

#### مرحله ۴: راه‌اندازی مجدد
```bash
# اجرای FastAPI با ساختار جدید
uvicorn main:app --reload
```

#### مرحله ۵: تست عملکرد
- ارسال `/start` توسط کاربران
- بررسی عملکرد زبان‌های فارسی و انگلیسی
- تست مدیریت موضوعات و منابع

---


* 📬 [ربات تلگرام پروژه](https://t.me/News_AriaBot)

