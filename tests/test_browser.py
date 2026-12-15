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
    application = create_app(replace(config,origin=origin))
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
        page.goto(web_address)
        page.get_by_role("button",name="Create account").click()
        page.get_by_label("Name",exact=True).fill("Browser Owner")
        page.get_by_label("Email",exact=True).fill(uuid4().hex+"@example.test")
        page.get_by_label("Password",exact=True).fill("browser test passphrase")
        page.get_by_role("button",name="Create account").click()
        page.get_by_label("Workspace name").fill("Harbor Shop")
        page.get_by_role("button",name="Create workspace").click()
        expect(page.get_by_role("heading",name="Overview")).to_be_visible()
        page.get_by_role("button",name="Settings").click()
        page.get_by_label("Enable website chat").check()
        page.get_by_role("button",name="Save",exact=True).click()
        expect(page.get_by_role("link",name=web_address+"/chat/",exact=False)).to_be_visible()
        url = page.get_by_role("link",name=web_address+"/chat/",exact=False).get_attribute("href")
        workspace = url.split("/")[-1]

        page.get_by_role("button",name="Knowledge base").click()
        page.get_by_label("File",exact=True).set_input_files({
            "name":"returns.pdf","mimeType":"application/pdf","buffer":pdf("Returns are accepted for thirty days.")
        })
        page.get_by_role("button",name="Upload",exact=True).click()
        expect(page.get_by_text("returns.pdf",exact=False)).to_be_visible()
        assert process_one(config,workspace)
        page.get_by_role("button",name="Publish",exact=True).click()
        page.get_by_role("dialog").get_by_role("button",name="Publish",exact=True).click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(page.get_by_role("button",name="Unpublish",exact=True)).to_be_visible()
        page.get_by_role("searchbox").fill("Returns")
        with page.expect_response(lambda response: "/knowledge/search?" in response.url, timeout=7000) as queried:
            page.get_by_role("button",name="Search",exact=True).click()
        assert queried.value.ok, queried.value.status
        assert queried.value.json(), "The published document was missing from the search result"
        expect(page.get_by_text("Returns are accepted for thirty days.")).to_be_visible()

        page.get_by_role("button",name="Products",exact=True).click()
        page.get_by_label("File",exact=True).set_input_files({
            "name":"products.xlsx","mimeType":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "buffer":workbook([["sku","name","price","currency","stock"],["H100","Canvas Tote","12.95","USD",3]])
        })
        page.get_by_role("button",name="Read columns").click()
        page.get_by_role("button",name="Preview import").click()
        page.get_by_role("button",name="Confirm import").click()
        expect(page.get_by_text("1 products imported")).to_be_visible()
        expect(page.get_by_role("cell",name="Canvas Tote",exact=True)).to_be_visible()

        chat.goto(web_address+url)
        chat.get_by_label("Your name").fill("Jules")
        chat.get_by_role("button",name="Start chat").click()
        chat.get_by_role("textbox",name="Message",exact=True).fill("What is the return period?")
        chat.get_by_role("button",name="Send").click()
        page.get_by_role("button",name="Inbox",exact=True).click()
        page.get_by_role("button",name="Jules",exact=False).click()
        expect(page.get_by_text("What is the return period?",exact=True).last).to_be_visible()
        page.get_by_label("Assignment").select_option(label="Browser Owner")
        page.get_by_label("Pause AI (human handoff)").check()
        page.get_by_role("button",name="Save",exact=True).click()
        page.get_by_role("textbox",name="Message",exact=True).fill("Returns are accepted for thirty days.")
        page.get_by_role("button",name="Reply",exact=True).click()
        expect(chat.get_by_text("Returns are accepted for thirty days.")).to_be_visible(timeout=7000)
        chat.reload()
        expect(chat.get_by_text("Returns are accepted for thirty days.")).to_be_visible()
        assert chat.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

        page.get_by_role("button",name="Leads",exact=True).click()
        page.get_by_role("button",name="Add",exact=True).click()
        page.get_by_label("Title").fill("Return question follow-up")
        page.get_by_role("dialog").get_by_role("button",name="Save",exact=True).click()
        expect(page.get_by_role("cell",name="Return question follow-up")).to_be_visible()
        page.get_by_role("button",name="Overview",exact=True).click()
        expect(page.get_by_text("Open leads",exact=True).locator("..").get_by_text("1",exact=True)).to_be_visible()
        page.get_by_role("button",name="فارسی",exact=True).click()
        expect(page.locator("html")).to_have_attribute("dir","rtl")
        expect(page.get_by_role("heading",name="نمای کلی")).to_be_visible()
        page.get_by_role("button",name="تغییر پوسته").click()
        expect(page.locator("html")).to_have_attribute("data-theme","dark")
        assert errors == []
        browser.close()
