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


class LanguageTests(TestCase):
    def test_hindi_and_english(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, DB=d+"/test.db", TABLE="", MODEL_ID="", GEMINI_PARAMETER=""), \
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
            page.select_option("#language","hi")
            expect(page.locator("html")).to_have_attribute("lang","hi")
            expect(page.locator("#share")).to_contain_text("साझा करें")
            page.reload()
            expect(page.locator("h1")).to_have_text("यात्रा की योजना")
            page.select_option("#preference","cheapest")
            page.click("[data-mode=fog]")
            expect(page.locator(".chosen")).to_contain_text("रात की ट्रेन")
            expect(page.locator(".margin")).to_have_text("-10 मिनट")
            expect(page.locator(".risk")).to_contain_text("अधिक जोखिम")
            expect(page.locator(".timeline")).to_contain_text("14:10")
            page.get_by_role("button",name="पटना का विवरण").click()
            expect(page.locator(".pin-info")).to_contain_text("03:10")
            requests = []
            page.on("request",lambda req: requests.append(req.url))
            page.click("#explain")
            expect(page.locator("#why")).to_contain_text("₹150 की बचत")
            page.select_option("#language","en")
            expect(page.locator("#why")).to_contain_text("saves")
            expect(page.locator(".chosen")).to_contain_text("Night train")
            page.select_option("#language","hi")
            self.assertEqual(len(requests),1)
            for width in (320,360,390,768,960,1141,1280):
                page.set_viewport_size({"width":width,"height":800})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width)
            page.click("#share")
            expect(page.locator("dialog")).to_contain_text("परिवार")
            family = browser.new_page()
            family.goto(page.input_value("#link"))
            expect(family.locator("#family")).to_contain_text("रात की ट्रेन")
            family.select_option("#language","en")
            expect(family.locator("#family")).to_contain_text("Night train")
            page.click("dialog button")
            page.select_option("#preference","fastest")
            expect(family.locator("#family")).to_contain_text("Intercity rail",timeout=10000)
            page.click("#stop")
            with patch("backend.journey.weather",side_effect=TimeoutError):
                page.click("[data-mode=live]")
                expect(page.locator(".margin")).to_have_text("उपलब्ध नहीं")
                expect(page.locator(".risk")).to_contain_text("उपलब्ध नहीं")
            self.assertFalse(errors)
            browser.close()
