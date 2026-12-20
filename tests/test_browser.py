# FogRoute AI
from contextlib import ExitStack
import os
import re
import tempfile
import threading
from unittest import TestCase
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from backend.local_server import ThreadingHTTPServer, LocalHandler


class BrowserTests(TestCase):
    def test_traveller_and_family(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, DB=d+"/test.db", TABLE="", MODEL_ID=""), \
                ThreadingHTTPServer(("127.0.0.1",0),LocalHandler) as server, sync_playwright() as pw, ExitStack() as cleanup:
            LocalHandler.log_message = lambda *args: None
            threading.Thread(target=server.serve_forever,daemon=True).start()
            cleanup.callback(server.shutdown)
            browser = pw.chromium.launch(channel="msedge")
            page = browser.new_page(viewport={"width":1280,"height":860})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}")
            expect(page.locator(".margin")).to_have_text("+185 min")
            expect(page.get_by_role("meter")).to_have_attribute("aria-valuenow","0")
            expect(page.locator(".timeline .finish")).to_contain_text(" · 20:00")
            expect(page.locator(".pin")).to_have_count(3)
            page.get_by_role("button",name="Patna details").click()
            expect(page.locator(".pin-info")).to_contain_text("ETA")
            page.get_by_role("button",name="Delhi details").press("Enter")
            expect(page.locator(".pin-info")).to_contain_text("Departure")
            page.select_option("#preference","buffer")
            expect(page.locator(".chosen")).to_contain_text("Night train")
            page.select_option("#preference","cheapest")
            expect(page.locator(".chosen")).to_contain_text("Original train")
            page.click("[data-mode=fog]")
            expect(page.locator(".chosen")).to_contain_text("Night train")
            page.select_option("#preference","fastest")
            expect(page.locator(".chosen")).to_contain_text("Intercity rail")
            page.click("[data-mode=clear]")
            expect(page.locator(".chosen")).to_contain_text("Original train")
            page.select_option("#preference","balanced")
            expect(page.locator("#options")).to_contain_text("Balanced ranking")
            page.click("#share")
            family = browser.new_page()
            family.goto(page.input_value("#link"))
            expect(family.locator("#family")).to_contain_text("Original train")
            page.click("dialog button")
            page.click("[data-mode=fog]")
            expect(page.locator(".margin")).to_have_text("-10 min")
            expect(page.get_by_role("meter")).to_have_attribute("aria-valuenow","100")
            expect(page.locator(".timeline li b")).to_have_text(
                [re.compile(".*"+t+"$") for t in ["13:45","14:00","14:10","15:45","21:20"]])
            expect(page.locator(".option").first).to_contain_text("Fastest")
            expect(page.locator(".option").last).to_contain_text("Cheapest")
            expect(page.locator(".mist")).to_have_count(1)
            self.assertLessEqual(page.locator(".option").last.bounding_box()["y"] +
                                 page.locator(".option").last.bounding_box()["height"],860)
            page.click("#explain")
            expect(page.locator("#why")).to_contain_text("10 min short")
            expect(page.locator("#why")).not_to_contain_text("Local rules")
            page.route("**/api/explain", lambda route: route.fulfill(
                json={"source":"Google Gemini tip", "text":"Check the departure board."}))
            page.click("#explain")
            expect(page.locator("#why")).to_have_text("Check the departure board.")
            page.click("[data-index='1']")
            expect(page.locator(".timeline .finish")).to_contain_text("03:10")
            expect(family.locator("#family")).to_contain_text("Night train",timeout=10000)
            for width in (320,360,390,768,960,1141,1280):
                page.set_viewport_size({"width":width,"height":800})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width)
            page.set_viewport_size({"width":360,"height":800})
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.select_option("[name=hub]","Kanpur")
            page.click("form button")
            expect(page.locator(".map")).to_contain_text("Kanpur")
            page.click("#stop")
            page.click("[data-mode=clear]")
            expect(page.locator(".margin")).to_have_text("+185 min")
            with patch("backend.journey.weather",return_value=(300,8,"test")):
                page.click("[data-mode=live]")
                expect(page.locator(".weather")).to_contain_text("300 m")
                page.locator(".option").last.locator("button").click()
                expect(page.locator("#options p")).to_contain_text("Night train")
                page.evaluate("update({...current})")
                expect(page.locator("#options p")).to_contain_text("Night train")
            with patch("backend.journey.weather",side_effect=TimeoutError):
                page.click("form button")
                expect(page.locator(".margin")).to_have_text("Unavailable")
            expect(page.locator(".risk")).to_have_text("Risk index unavailable")
            expect(page.get_by_role("meter")).to_have_count(0)
            self.assertFalse(errors)
            browser.close()
