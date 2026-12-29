"""Uji hasil build melalui Vite preview dan API lokal. Lihat README.md."""
import os
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect

URL = os.getenv("RISTIE_URL", "http://127.0.0.1:4173/")
API = "**/api/predict"
expect.set_options(timeout=15000)


def check(browser, width, height):
    page = browser.new_page(viewport=dict(width=width, height=height),
                            reduced_motion="reduce")
    errors, urls, posts = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def observe(request):
        urls.append(request.url)
        if request.url.endswith("/api/predict") and request.method == "POST":
            posts.append(request.post_data_json)

    page.on("request", observe)
    loc = page.locator
    result = loc(".result .value")
    submit = loc("form .predict")
    alert = loc(".result [role=alert]")

    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width

    def fail(route):
        route.fulfill(status=503, content_type="application/json", body="{}")

    page.goto(URL)
    expect(result).to_contain_text("2.234,55")
    expect(loc(".wt3 canvas")).to_be_visible()
    layout()
    assert not any("Evaluasi-" in u or "uji-5f" in u for u in urls)
    if width <= 390:
        assert not any("/Chart-" in u for u in urls)
        page.evaluate("scrollTo(0,document.body.scrollHeight)")
    expect(loc(".wt6-curve canvas")).to_be_visible()
    assert len(posts) == 1
    print(width, "awal, turbin, kurva OK", flush=True)
    for selector, bad, good in [("#speed", "25,1", "8,3"), ("#wt-direction", "361", "254")]:
        loc(selector).fill(bad)
        expect(submit).to_be_disabled()
        loc(selector).fill(good)
    expect(result).to_contain_text("2.234,55")
    expect(loc(".result .pending")).to_contain_text("belum diperbarui")
    assert len(posts) == 1
    submit.click()
    expect(result).to_contain_text("1.517,91")
    assert posts[1] == dict(kecepatan=8.3, arah=254, bulan=5)
    loc("nav button:last-of-type").click()
    stats = loc(".wt6-stats")
    expect(stats).to_contain_text("98,05")
    layout()
    loc(".wt6-seg button:last-child").click()
    expect(stats).to_contain_text("146,24")
    loc("nav button:first-child").click()
    expect(result).to_contain_text("1.517,91")
    assert len(posts) == 2
    print(width, "validasi, submit, evaluasi OK", flush=True)
    loc("#speed").fill("10")
    loc("#wt-direction").fill("90")
    loc("form select").select_option("12")
    page.route(API, fail, times=1)
    submit.click()
    expect(alert).to_contain_text("hasil terakhir")
    assert alert.inner_text().count("hasil terakhir") == 1
    expect(result).to_contain_text("1.517,91")
    submit.click()
    expect(result).to_contain_text("2.432,95")
    expect(alert).to_have_count(0)
    loc(".reset").click()
    expect(result).to_contain_text("2.234,55")
    expect(loc("form select")).to_have_value("5")
    assert len(posts) == 5
    page.route(API, fail, times=1)
    page.reload()
    expect(alert).to_be_visible()
    expect(result).to_have_count(0)
    expect(loc(".wt6-curve")).to_have_count(0)
    expect(alert).not_to_contain_text("hasil terakhir")
    submit.click()
    expect(result).to_contain_text("2.234,55")
    assert not any(u.split("?")[0].endswith((".joblib", ".bin", "forest-5f.gz")) for u in urls)
    assert not errors, errors
    print(width, "503, pemulihan, bulan, reset OK", flush=True)
    page.close()


if __name__ == "__main__":
    if urlparse(URL).hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Gunakan alamat Vite preview lokal untuk RISTIE_URL.")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("RISTIE_CHROMIUM"),
            args=["--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader",
                  "--ignore-gpu-blocklist", "--disable-accelerated-2d-canvas"])
        for size in [(1366, 768), (390, 844), (320, 600)]:
            check(browser, *size)
        browser.close()
