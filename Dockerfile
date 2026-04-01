# ═══════════════════════════════════════════════════════════════
#  Dockerfile — AI Video Generator API (Railway-Ready)
#  Python 3.11 + Google Chrome + webdriver-manager + FastAPI
# ═══════════════════════════════════════════════════════════════

FROM python:3.11-slim

# ── بيئة بدون تفاعل أثناء البناء
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# ── تثبيت Chrome + كل متطلباته في خطوة واحدة
RUN apt-get update && apt-get install -y \
    wget \
    curl \
    unzip \
    gnupg \
    ca-certificates \
    fonts-liberation \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libcairo2 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libglib2.0-0 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libpango-1.0-0 \
    libx11-6 \
    libx11-xcb1 \
    libxcb1 \
    libxcomposite1 \
    libxcursor1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxi6 \
    libxrandr2 \
    libxrender1 \
    libxss1 \
    libxtst6 \
    xdg-utils \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# ── تثبيت Google Chrome (ثابت، بدون تحميل chromedriver يدوياً)
RUN wget -q -O /tmp/chrome.deb \
    https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
    && apt-get update \
    && apt-get install -y /tmp/chrome.deb \
    && rm /tmp/chrome.deb \
    && rm -rf /var/lib/apt/lists/*

# ── التحقق من تثبيت Chrome
RUN google-chrome --version

# ── إعداد مجلد العمل
WORKDIR /app

# ── نسخ requirements أولاً (استفادة من Docker cache)
COPY requirements.txt .

# ── تثبيت مكتبات Python (webdriver-manager بيتكفل بـ chromedriver تلقائياً)
RUN pip install --no-cache-dir -r requirements.txt

# ── تحميل مسبق لـ ChromeDriver عند البناء (مش عند التشغيل)
RUN python -c "from webdriver_manager.chrome import ChromeDriverManager; ChromeDriverManager().install()"

# ── نسخ باقي الكود
COPY . .

# ── المنفذ — EXPOSE بدون قيمة ثابتة (Railway بتحدد $PORT)
EXPOSE 8000

# ══════════════════════════════════════════════════════════════
#  CMD بالـ SHELL FORM (مش exec form) عشان $PORT ينبسط صح
#  هذا هو السبب الرئيسي للفشل في المرة السابقة!
# ══════════════════════════════════════════════════════════════
CMD uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --timeout-keep-alive 300
