"""
worker.py
منطق Selenium — بيستخدم webdriver-manager لتحميل ChromeDriver تلقائياً
"""

import os
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


# ─────────────────────────────────────────────
#  Chrome Options للسيرفر (headless دائماً)
# ─────────────────────────────────────────────
def get_chrome_options() -> Options:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-infobars")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--remote-debugging-port=9222")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    return options


def clean_ads(driver):
    selectors = [
        "iframe[id^='google_ads_iframe']", ".adsbygoogle", "#dismiss-button",
        ".pigeon-widget-prompt", ".modal-backdrop", ".modal-open",
        "div[class*='popup']", "div[class*='overlay']", "div[id*='google_ads']"
    ]
    for s in selectors:
        try:
            driver.execute_script(
                f"document.querySelectorAll('{s}').forEach(e => e.remove());"
            )
        except Exception:
            pass


def toggle_settings(driver):
    try:
        driver.execute_script("""
            var btn = document.querySelector(
                'div.cursor-pointer i.fa-sliders, div.cursor-pointer svg, .settings-icon'
            );
            if (!btn) {
                var divs = document.querySelectorAll('div.cursor-pointer');
                for (var d of divs) {
                    if (d.innerHTML.includes('svg') || d.innerHTML.includes('i')) {
                        btn = d; break;
                    }
                }
            }
            if (btn) btn.click();
        """)
    except Exception:
        pass


def set_aspect_ratio(driver, ratio: str) -> bool:
    if ratio == "9:16":
        return True   # الافتراضي — تخطى

    toggle_settings(driver)
    time.sleep(1.5)

    result = driver.execute_script("""
        var keywords = ['16:9', 'landscape'];
        for (var sel of document.querySelectorAll('select')) {
            for (var i = 0; i < sel.options.length; i++) {
                var t = sel.options[i].text.toLowerCase();
                var v = (sel.options[i].value || '').toLowerCase();
                for (var kw of keywords) {
                    if (t.includes(kw) || v.includes(kw)) {
                        sel.value = sel.options[i].value;
                        sel.selectedIndex = i;
                        sel.dispatchEvent(new Event('change', {bubbles:true}));
                        sel.dispatchEvent(new Event('input',  {bubbles:true}));
                        return 'ok:' + sel.options[i].text;
                    }
                }
            }
        }
        return null;
    """)

    toggle_settings(driver)
    time.sleep(1)
    return bool(result)


# ─────────────────────────────────────────────
#  الدالة الرئيسية
# ─────────────────────────────────────────────
def run_video_job(model: str, prompt: str, ratio: str = "9:16") -> dict:
    urls = {
        "veo":      "https://veoaifree.com/veo-video-generator/",
        "seedance": "https://veoaifree.com/seedance-2-0-video-generator-free/"
    }

    url = urls.get(model)
    if not url:
        return {"success": False, "error": f"Unknown model: {model}"}

    options = get_chrome_options()

    try:
        # webdriver-manager بيجيب chromedriver المتوافق تلقائياً
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    except Exception as e:
        return {"success": False, "error": f"Chrome start failed: {str(e)}"}

    wait = WebDriverWait(driver, 30)

    try:
        driver.get(url)
        time.sleep(2)
        clean_ads(driver)
        set_aspect_ratio(driver, ratio)

        # كتابة البرومبت
        try:
            textarea = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "textarea[id*='textarea'], #fn__include_textarea")
                )
            )
        except Exception:
            return {"success": False, "error": "Textarea not found on page"}

        driver.execute_script("arguments[0].scrollIntoView(true);", textarea)
        time.sleep(0.5)
        driver.execute_script("arguments[0].value = arguments[1];", textarea, prompt)
        driver.execute_script(
            "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));", textarea
        )

        # الضغط على Generate
        try:
            btn = driver.find_element(By.CSS_SELECTOR, "button[id*='generate'], #generate_it")
            driver.execute_script("arguments[0].click();", btn)
        except Exception:
            return {"success": False, "error": "Generate button not found"}

        # الانتظار 4 دقائق
        start = time.time()
        while (time.time() - start) < 240:
            clean_ads(driver)

            for v in driver.find_elements(By.TAG_NAME, "video"):
                src = v.get_attribute("src") or ""
                if src.startswith("http") and "blob" not in src:
                    return {"success": True, "video_url": src}

            for a in driver.find_elements(By.XPATH, "//a[contains(@href,'.mp4')]"):
                href = a.get_attribute("href") or ""
                if href:
                    return {"success": True, "video_url": href}

            time.sleep(10)

        return {"success": False, "error": "Timeout: video not generated in 4 minutes"}

    except Exception as e:
        return {"success": False, "error": str(e)}

    finally:
        try:
            driver.quit()
        except Exception:
            pass
