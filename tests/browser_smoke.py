"""Exercise the published tool at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import json
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "example-tool")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/#receipt=3150&from=1935&to=2008")
                expect(page.locator("#dollar-amount")).to_have_value("3.15")
                expect(page.locator("#dollar-from")).to_have_value("1935")
                expect(page.locator("#dollar-to")).to_have_value("2008")
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/")
                page.reload()
                page.wait_for_selector("#content:visible")
                page.locator("#dollar-from option[value='1914']").wait_for(state="attached")
                page.select_option("#dollar-from","1914")
                page.select_option("#dollar-to","1914")
                expect(page.locator("#dollar-result")).to_have_text("$100.00")
                page.select_option("#dollar-to","latest")
                assert "monthly CPI" in page.locator("#dollar-explanation").inner_text()
                data=json.loads((ROOT/"web/data/dollars.json").read_text())
                last=data["latest_month"]["Canada"]["date"]
                expect(page.locator("#status")).to_contain_text("to " + last)
                expect(page.locator("#to")).to_have_value(last)
                expect(page.locator("#rent-to")).to_have_value(last)
                expect(page.locator("#dollar-explanation")).to_contain_text(last)
                if last[5:]!="12":
                    assert page.locator("#dollar-to option[value='"+last[:4]+"']").count()==0
                page.locator("#dollar-amount").fill("-1")
                assert page.locator("#dollar-export").is_disabled()
                page.locator("#dollar-amount").fill("4000000")
                with page.expect_download():page.click("#dollar-export")
                page.select_option("#dollar-geo", "Iqaluit, Nunavut")
                expect(page.locator("#dollar-from option").first).to_have_value("2003")
                expect(page.locator("#dollar-result")).not_to_have_text("—")
                page.select_option("#geo", "Whitehorse, Yukon")
                expect(page.locator("#weightnote")).to_contain_text("Whitehorse")
                expect(page.locator("#rent-a")).to_have_value("v41691051")
                page.click('[data-pair="v41692932,v41692890"]')
                expect(page.locator("#rent-results h3").first).to_contain_text("Vancouver")
                expect(page.locator("#rent-results h3").last).to_contain_text("Toronto")
                page.click('[data-years="5"]')
                assert page.locator("#rent-chart path").count() == 2
                assert page.locator("#rent-table tbody tr").count() == 61
                with page.expect_download():
                    page.click("#rent-download")
                page.click("#rent-rank-title")
                page.locator("#rent-rank button").filter(has_text="Calgary").click()
                expect(page.locator("#rent-b")).to_have_value("v41692926")
                page.goto(page.locator("#rent-share").get_attribute("href"))
                expect(page.locator("#rent-b")).to_have_value("v41692926")
                page.click("#rent-common")
                expect(page.locator("#rent-from")).to_have_value("1971-01")
                page.click('[data-pair="v41692497,v41691052"]')
                expect(page.locator("#rent-rank-title")).to_contain_text("Rent across")
                expect(page.locator("#rent-results a").first).to_have_attribute("href", re.compile(".*1D26%2C2D81.*"))
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/?rentA=v41692860&rentB=v41691548#rental-inflation")
                expect(page.locator("#rent-status")).to_contain_text("measures differ")
                # Published January 2015 to January 2020 values for each distinct rental measure.
                page.locator("#rent-to").fill("2020-01")
                rental = page.locator("#rent-results .big")
                expect(rental.first).to_have_text("+9.6%")
                expect(rental.last).to_have_text("+8.0%")
                assert "20150101%2C20200101" in page.locator("#rent-results a").first.get_attribute("href")
                page.locator("#rent-from").fill("1971-01")
                expect(rental.last).to_have_text("Unavailable")
                expect(rental.first).to_have_text("+251.1%")
                page.locator("#rent-to").fill("1971-01")
                expect(rental.first).to_have_text("0.0%")
                page.locator("#rent-from").fill("2015-01")
                expect(page.locator("#rent-results")).to_be_hidden()
                page.locator("#rent-to").fill("2025-01")
                page.select_option("#geo","British Columbia")
                page.select_option("#from","2025-10")
                page.select_option("#to","2026-10")
                for i in range(8):
                    page.locator(f"#weight-{i}").fill("1" if i == 0 else "0")
                assert "2.37%" in page.locator("#cards .big").first.inner_text()
                assert "2.51%" in page.locator("#cards .big").last.inner_text()
                with page.expect_download():
                    page.click("#download")
                page.locator("#published").click()
                assert page.locator("#parts tbody tr").count()==8
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                assert not errors, errors
                # Exercise the direct search landing page in a fresh browser context.
                case_page = browser.new_page(viewport={'width': 390, 'height': 844})
                case_page.route('https://**/*', lambda route: route.abort())
                case_page.goto(f'http://127.0.0.1:{server.server_port}/example-tool/1970-dollars.html')
                case_page.wait_for_function("() => {const q=s=>document.querySelector(s);return q('#dollar-from').value==='1970' && q('#dollar-explanation').textContent.includes('1970');}")
                assert case_page.locator('link[rel="canonical"]').get_attribute('href') == 'https://coolcode.ca/inflation-basket/1970-dollars.html'
                assert case_page.locator('h1').inner_text() in case_page.title()
                assert case_page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                # Compare matching national periods and verify the published INPC bulletin.
                page.locator('a[href="./mexico/"]').click()
                page.wait_for_selector('#mx-rate:visible')
                assert page.locator('link[rel="canonical"]').get_attribute('href') == 'https://coolcode.ca/inflation-basket/mexico/'
                page.goto(f'http://127.0.0.1:{server.server_port}/example-tool/mexico/?from=2025-11&to=2026-11')
                expect(page.locator('#mx-rate')).to_have_text('+3.88%')
                expect(page.locator('#ca-rate')).to_have_text('+2.36%')
                expect(page.locator('#history tbody tr')).to_have_count(13)
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.screenshot(path=str(screenshots / 'mexico-mobile.png'), full_page=True)
                page.select_option('#from', '2026-10')
                expect(page.locator('#mx-rate')).to_have_text('+0.78%')
                assert page.locator('#share').get_attribute('href') == '?from=2026-10&to=2026-11'
                with page.expect_download() as download:
                    page.click('#download')
                csv_data = download.value.path().read_text()
                assert '148.176' in csv_data and 'INEGI' in csv_data and len(csv_data.splitlines()) == 3
                page.select_option('#to', '2026-09')
                expect(page.locator('#results')).to_be_hidden()
                expect(page.locator('#status')).to_contain_text('ending month')
                page.set_viewport_size({"width": 1280, "height": 850})
                page.locator('[data-years="5"]').click()
                expect(page.locator('#history tbody tr')).to_have_count(61)
                page.screenshot(path=str(screenshots / 'mexico-desktop.png'), full_page=True)
                assert not errors, errors
                failed_check = json.loads((ROOT / "dist/mexico/shared.json").read_text())
                failed_check["check"]["status"] = "rejected"
                page.route("**/mexico/shared.json", lambda route: route.fulfill(json=failed_check))
                page.reload()
                expect(page.locator("#warning")).to_contain_text("latest INEGI check failed")
                expect(page.locator("#mx-rate")).to_have_text("+3.88%")
                assert not errors, errors
                browser.close()
            print("Browser checks passed: project subpath, published values, filters and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
