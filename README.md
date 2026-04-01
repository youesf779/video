# 🎬 AI Video Generator API — Railway Edition

> توليد فيديوهات AI بـ **Google Veo** و **Seedance 2.0** عبر veoaifree.com

---

## ⚠️ سبب فشل النسخة الأولى (وكيف تم الحل)

| المشكلة | السبب | الحل |
|---------|-------|------|
| Healthcheck فشل | CMD في exec form لا يقرأ `$PORT` | تحويله لـ shell form |
| `$PORT` is not valid | Railway بتحدد PORT ديناميكياً | `${PORT:-8000}` في shell form |
| Healthcheck timeout | Chrome يحتاج وقت للتهيئة | رفع timeout إلى 300 ثانية |
| ChromeDriver mismatch | تحميل يدوي غير موثوق | `webdriver-manager` يتكفل تلقائياً |
| تعارض railway.json | startCommand يتعارض مع Dockerfile CMD | حذف startCommand من railway.json |

---

## 📁 هيكل المشروع

```
video_api/
├── main.py           # FastAPI — endpoints + job system
├── worker.py         # Selenium — منطق توليد الفيديو
├── requirements.txt  # Python deps
├── Dockerfile        # Chrome + ChromeDriver + FastAPI
├── railway.json      # إعدادات Railway
├── .gitignore
└── README.md
```

---

## 🚀 النشر على Railway (خطوة بخطوة)

### الخطوة 1: ارفع على GitHub

```bash
git init
git add .
git commit -m "AI Video API - Railway Ready"
git branch -M main
git remote add origin https://github.com/USERNAME/REPO.git
git push -u origin main
```

### الخطوة 2: أنشئ مشروع جديد

1. افتح [railway.com](https://railway.com)
2. **New Project** → **Deploy from GitHub repo**
3. اختر الـ repo
4. Railway هيكتشف الـ `Dockerfile` تلقائياً

### الخطوة 3: انتظر البناء

> ⏳ **أول build هيأخذ 8-12 دقيقة** (Chrome ~130MB)
> من المرة الجاية هيكون أسرع بكتير بسبب Docker cache

### الخطوة 4: احصل على الـ URL العام

Settings → Networking → **Generate Domain**

---

## 📡 الـ Endpoints

### `GET /health`
```json
{"status": "ok"}
```

### `GET /`
التوثيق الكامل بتنسيق JSON

### `POST /veo`
```bash
curl -X POST https://YOUR-APP.up.railway.app/veo \
  -H "Content-Type: application/json" \
  -d '{"prompt": "A dragon flying over mountains", "ratio": "16:9"}'
```
**Response:**
```json
{
  "job_id": "abc-123-...",
  "status": "pending",
  "model": "Google Veo AI",
  "ratio": "16:9",
  "poll_url": "/status/abc-123-..."
}
```

### `POST /seedance`
```bash
curl -X POST https://YOUR-APP.up.railway.app/seedance \
  -H "Content-Type: application/json" \
  -d '{"prompt": "A cat dancing in the rain", "ratio": "9:16"}'
```

### `GET /status/{job_id}`
```bash
curl https://YOUR-APP.up.railway.app/status/abc-123-...
```

| status | المعنى |
|--------|--------|
| `pending` | في الطابور |
| `processing` | Chrome شغّال ويولّد |
| `done` | ✅ الفيديو جاهز في `video_url` |
| `failed` | ❌ راجع `error` |

**عند الانتهاء:**
```json
{
  "job_id": "abc-123-...",
  "status": "done",
  "video_url": "https://example.com/video.mp4",
  "error": null
}
```

### `GET /jobs`
قائمة بكل الوظائف الحالية

---

## ⚙️ الأبعاد

| ratio | وصف |
|-------|-----|
| `9:16` | Portrait عمودي (الافتراضي، أسرع) |
| `16:9` | Landscape أفقي |

---

## 🔄 سير العمل الصحيح

```
1. POST /veo   →  job_id فوراً
2. انتظر 10 ثانية
3. GET /status/job_id  →  processing
4. انتظر 10 ثانية مرة أخرى...
5. GET /status/job_id  →  done + video_url  🎉
```

---

## 🛠️ استكشاف الأخطاء

| الخطأ | الحل |
|-------|------|
| Healthcheck failed | تأكد أن `/health` endpoint موجود ويرد بـ 200 |
| `$PORT is not valid` | تأكد CMD في shell form وليس exec array |
| Chrome crashes | زد RAM في Railway (محتاج ~512MB على الأقل) |
| ChromeDriver mismatch | webdriver-manager بيحل ده تلقائياً |
| Build فشل (Chrome download) | أعد الـ deploy، ممكن كان في مشكلة مؤقتة في الشبكة |
