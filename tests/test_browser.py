import os
import socket
import threading
import time
from dataclasses import replace
from uuid import uuid4

import pytest
import uvicorn

from crm.serve import create_app
from crm.worker import process_one
from test_workflows import pdf, workbook


@pytest.fixture
def web_address(config):
    if not os.getenv("CRM_BROWSER"):
        pytest.skip("Set CRM_BROWSER=chromium or msedge to enable browser end-to-end tests")
    address = socket.socket()
    address.bind(("127.0.0.1",0))
    origin = "http://127.0.0.1:" + str(address.getsockname()[1])
    application = create_app(replace(config,origin=origin,telegram_token_key="a"*64))
    def fake_provider(bot, method, data=None):
        if method == "getMe": return {"id":bot.id,"is_bot":True,"username":"browser_test_bot"}
        if method == "getWebhookInfo": return {"url":""}
        raise AssertionError(method)
    application.state.telegram_provider = fake_provider
    server = uvicorn.Server(uvicorn.Config(application, log_level="warning"))
    thread = threading.Thread(target=server.run, kwargs={"sockets":[address]}, daemon=True)
    thread.start()
    try:
        expiry = time.monotonic()+10
        while not server.started and thread.is_alive() and time.monotonic()<expiry:
            time.sleep(0.03)
        assert server.started, "Test HTTP server did not start"
        yield origin
    finally:
        server.should_exit = True
        thread.join(10)
        address.close()


def test_browser_core_workflow(config, web_address):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as playwright:
        channel = os.environ["CRM_BROWSER"]
        browser = playwright.chromium.launch(headless=True,channel=channel if channel!="chromium" else None)
        owner = browser.new_context(viewport={"width":1280,"height":840},color_scheme="light")
        visitor = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
        page = owner.new_page()
        chat = visitor.new_page()
        errors = []
        for current in (page,chat):
            current.on("pageerror",lambda error: errors.append(str(error)))
        page.add_init_script("localStorage.setItem('crm.language', 'en')")
        page.goto(web_address)
        expect(page.locator("html")).to_have_attribute("dir","rtl")
        page.get_by_role("button",name="ساخت حساب").click()
        page.get_by_label("نام",exact=True).fill("Browser Owner")
        page.get_by_label("ایمیل",exact=True).fill(uuid4().hex+"@example.test")
        page.get_by_label("رمز عبور",exact=True).fill("browser test passphrase")
        page.get_by_role("button",name="ساخت حساب").click()
        page.get_by_label("نام فضای کاری").fill("Harbor Shop")
        page.get_by_role("button",name="ایجاد فضای کاری").click()
        expect(page.get_by_role("heading",name="داشبورد")).to_be_visible()
        page.get_by_role("button",name="اتصال سرویس‌ها").click()
        token = page.locator("input[name=token]")
        expect(token).to_have_attribute("type","password")
        token.fill("414:synthetic-browser-telegram-token")
        page.get_by_role("button",name="نمایش توکن").click()
        expect(token).to_have_attribute("type","text")
        page.get_by_role("button",name="مخفی‌کردن توکن").click()
        expect(token).to_have_attribute("type","password")
        page.get_by_role("button",name="اتصال",exact=True).click()
        expect(page.get_by_text("@browser_test_bot",exact=True)).to_be_visible()
        expect(page.locator("input[name=token]")).to_have_value("")
        page.get_by_role("button",name="تنظیمات").click()
        page.get_by_label("فعال‌کردن گفتگوی وب").check()
        page.get_by_role("button",name="ذخیره",exact=True).click()
        expect(page.get_by_role("link",name=web_address+"/chat/",exact=False)).to_be_visible()
        url = page.get_by_role("link",name=web_address+"/chat/",exact=False).get_attribute("href")
        workspace = url.split("/")[-1]

        page.get_by_role("button",name="پایگاه دانش").click()
        page.get_by_label("فایل",exact=True).set_input_files({
            "name":"returns.pdf","mimeType":"application/pdf","buffer":pdf("Returns are accepted for thirty days.")
        })
        page.get_by_role("button",name="Upload",exact=True).click()
        expect(page.get_by_text("returns.pdf",exact=False)).to_be_visible()
        assert process_one(config,workspace)
        page.get_by_role("button",name="انتشار",exact=True).click()
        page.get_by_role("dialog").get_by_role("button",name="انتشار",exact=True).click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(page.get_by_role("button",name="لغو انتشار",exact=True)).to_be_visible()
        page.get_by_role("searchbox").fill("Returns")
        with page.expect_response(lambda response: "/knowledge/search?" in response.url, timeout=7000) as queried:
            page.get_by_role("button",name="جستجو",exact=True).click()
        assert queried.value.ok, queried.value.status
        assert queried.value.json(), "The published document was missing from the search result"
        expect(page.get_by_text("Returns are accepted for thirty days.")).to_be_visible()

        page.get_by_role("button",name="محصولات",exact=True).click()
        page.get_by_label("فایل",exact=True).set_input_files({
            "name":"products.xlsx","mimeType":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "buffer":workbook([["sku","name","price","currency","stock"],["H100","Canvas Tote","12.95","USD",3]])
        })
        page.get_by_role("button",name="خواندن ستون‌ها").click()
        page.get_by_role("button",name="پیش‌نمایش Import").click()
        page.get_by_role("button",name="تأیید Import").click()
        expect(page.get_by_text("۱ محصول Import شد")).to_be_visible()
        expect(page.get_by_role("cell",name="Canvas Tote",exact=True)).to_be_visible()

        chat.goto(web_address+url)
        chat.get_by_label("نام شما").fill("Jules")
        chat.get_by_role("button",name="شروع گفتگو").click()
        chat.get_by_role("textbox",name="پیام",exact=True).fill("What is the return period?")
        chat.get_by_role("button",name="ارسال").click()
        page.get_by_role("button",name="Inbox",exact=True).click()
        page.get_by_role("button",name="Jules",exact=False).click()
        expect(page.get_by_text("What is the return period?",exact=True).last).to_be_visible()
        page.get_by_label("مسئول").select_option(label="Browser Owner")
        page.get_by_label("توقف AI (ارجاع به کارشناس)").check()
        page.get_by_role("button",name="ذخیره",exact=True).click()
        page.get_by_role("textbox",name="پیام",exact=True).fill("Returns are accepted for thirty days.")
        page.get_by_role("button",name="پاسخ",exact=True).click()
        expect(chat.get_by_text("Returns are accepted for thirty days.")).to_be_visible(timeout=7000)
        chat.reload()
        expect(chat.get_by_text("Returns are accepted for thirty days.")).to_be_visible()
        assert chat.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

        page.get_by_role("button",name="Leadها",exact=True).click()
        page.get_by_role("button",name="افزودن",exact=True).click()
        page.get_by_label("عنوان").fill("Return question follow-up")
        page.get_by_role("dialog").get_by_role("button",name="ذخیره",exact=True).click()
        expect(page.get_by_role("cell",name="Return question follow-up")).to_be_visible()
        page.get_by_role("button",name="داشبورد",exact=True).click()
        expect(page.get_by_text("Leadهای باز",exact=True).locator("..").get_by_text("۱",exact=True)).to_be_visible()
        expect(page.get_by_role("button",name="English",exact=True)).to_have_count(0)
        expect(page.locator("html")).to_have_attribute("lang","fa")
        expect(page.locator("html")).to_have_attribute("dir","rtl")
        expect(page.get_by_role("heading",name="داشبورد")).to_be_visible()
        page.get_by_role("button",name="تغییر تم").click()
        expect(page.locator("html")).to_have_attribute("data-theme","dark")
        assert errors == []
        browser.close()
