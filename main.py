from playwright.sync_api import sync_playwright
from PIL import Image
import pytesseract
import time
import os
import requests

def save_file(url, filename):
    audio = requests.get(url)
    with open(filename, "wb") as f:
        f.write(audio.content)
        
def get_captcha_text(image_path):
    # Configure Tesseract to only detect digits
    custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'
    return pytesseract.image_to_string(Image.open(image_path), config=custom_config).strip()


def solve_captcha_with_ocr(page):
    print("[+] Getting CAPTCHA URL...")
    captcha_src = page.get_attribute("#captchaImg", "src")

    if captcha_src.startswith("/"):
        # Build full URL
        base = page.url.split("/com.api")[0]
        captcha_url = base + captcha_src
    else:
        captcha_url = captcha_src

    print(f"[+] CAPTCHA URL: {captcha_url}")

    # Download CAPTCHA image
    img_data = requests.get(captcha_url).content
    with open("captcha.png", "wb") as f:
        f.write(img_data)

    print("[+] Saved CAPTCHA to captcha.png")

    # Use OCR to read the image
    print("[+] Solving CAPTCHA with OCR...")
    captcha_text = get_captcha_text("captcha.png")

    print(f"[+] OCR Result: {captcha_text}")
    return captcha_text


def run_speechma(text, voice):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # set True after testing
        page = browser.new_page()
        
        print("[+] Opening Speechma...")
        page.goto("https://speechma.com")

        # Wait for site to load
        page.wait_for_timeout(3000)

        print("[+] Typing text...")
        page.fill("textarea#textInput", text)

        print("[+] Opening voice menu...")
        page.click(".voice-option")
        
        print("[+] waiting for CaptchaImg ...")
        page.wait_for_selector("#captchaImg", timeout=5000)

        # Solve CAPTCHA
        captcha_value = solve_captcha_with_ocr(page)
        
        # Fill CAPTCHA input
        page.fill("#captchaInput", captcha_value)
        print("[+] CAPTCHA filled successfully!")

        print("[+] Generating audio...")
        page.click("#convertButton")

        # page.wait_for_timeout(5000)
        page.wait_for_selector("button.download-btn", timeout=60000)

        print("[+] Waiting for audio element...")
        
        with page.expect_download() as download_info:
            page.click("button.download-btn")
            
        download = download_info.value
        file_path = download.path()
        
        print("[+] File downloaded:", file_path)
        download.save_as("output.mp3")
        print("[+] Saved as output.mp3")

        browser.close()


# TEST EXAMPLE
audio_url = run_speechma(
    text="Hello from automated browser TTS system!",
    voice="English / Female"
)

