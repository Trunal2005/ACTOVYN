"""Run real Chromium tests against both running loopback development servers."""
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

HOST = "http://localhost:5173"
OUTPUT = Path(__file__).resolve().parents[2] / "test-output" / "part-02" / "regression"


def shot(page, name):
    page.screenshot(path=OUTPUT / f"{name}.png", full_page=True, animations="disabled")


def assert_no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.getenv("ACTOVYN_CHROMIUM") or None,
            args=["--enable-unsafe-swiftshader"],
        )
        problems, external = [], []
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        context.on("weberror", lambda event: problems.append(str(event.error)))

        def require_loopback(route):
            url = urlsplit(route.request.url)
            if url.scheme in {"http", "https"} and url.hostname not in {"127.0.0.1", "localhost", "::1"}:
                external.append(route.request.url)
                route.abort()
            else:
                route.continue_()

        context.route("**/*", require_loopback)
        page = context.new_page()
        for width, height, label in [
            (1920, 1080, "desktop"), (1440, 900, "laptop"), (1366, 768, "compact-laptop"),
            (1280, 720, "small-laptop"), (768, 1024, "tablet"), (390, 844, "mobile"),
        ]:
            page.set_viewport_size({"width": width, "height": height})
            response = page.goto(HOST)
            assert response.ok
            expect(page.get_by_role("heading", level=1)).to_contain_text("Beyond answers.")
            expect(page.locator("canvas[data-triangles]")).to_have_count(1)
            assert_no_overflow(page)
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.fonts.check('16px Inter') && document.fonts.check('italic 16px Instrument')")
            if width >= 1280:
                assert page.evaluate("document.querySelector('.trust-row').getBoundingClientRect().bottom <= innerHeight + 1")
            shot(page, f"landing-{label}")
            if label == "mobile":
                page.get_by_role("button", name="Open navigation").click()
                page.get_by_role("button", name="Privacy").click()
                expect(page.get_by_role("dialog", name="Privacy")).to_be_visible()
                page.keyboard.press("Escape")
                expect(page.get_by_role("dialog")).to_have_count(0)
                expect(page.get_by_role("button", name="Privacy")).to_be_focused()
                page.keyboard.press("Escape")
                expect(page.get_by_role("button", name="Open navigation")).to_be_focused()

        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto(HOST)
        for label in ["Capabilities", "Documentation", "Privacy"]:
            page.get_by_role("button", name=label, exact=True).click()
            expect(page.get_by_role("dialog", name=label)).to_be_visible()
            page.get_by_role("button", name="Close dialog").click()
        page.get_by_role("button", name="Explore capabilities").click()
        expect(page.get_by_role("dialog", name="Capabilities")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.get_by_role("button", name="Explore capabilities")).to_be_focused()
        page.evaluate("document.documentElement.style.zoom = '1.25'")
        assert_no_overflow(page)
        expect(page.get_by_role("link", name="Launch workspace", exact=True)).to_be_visible()
        page.evaluate("document.documentElement.style.zoom = ''")

        page.get_by_role("link", name="Launch workspace", exact=True).click()
        expect(page).to_have_url(f"{HOST}/workspace")
        expect(page.get_by_role("heading", name="Workspace overview")).to_be_visible()
        expect(page.get_by_role("main").get_by_text("Backend connected", exact=True)).to_be_visible()
        assert_no_overflow(page)
        shot(page, "workspace")
        shot(page, "vyn-sleeping")
        page.get_by_role("button", name="Collapse sidebar").click()
        expect(page.get_by_role("button", name="Expand sidebar")).to_be_visible()
        shot(page, "sidebar-collapsed")
        page.get_by_role("button", name="Expand sidebar").click()
        page.get_by_role("textbox").fill("Prepare a local task draft")
        page.get_by_role("combobox", name="Draft context").select_option("meeting-flow")
        expect(page.get_by_role("combobox", name="Execution mode")).to_be_visible()
        page.reload()
        expect(page.get_by_role("textbox")).to_have_value("Prepare a local task draft")
        expect(page.get_by_role("combobox", name="Draft context")).to_have_value("meeting-flow")
        page.get_by_role("button", name="Wake VYN").click()
        expect(page.locator(".vyn-position")).to_have_attribute("data-state", "greeting")
        expect(page.get_by_role("region", name="VYN")).to_be_focused()
        shot(page, "vyn-awake")
        page.get_by_role("button", name="Explore MeetingFlow").click()
        expect(page.locator('[data-vyn-guide="meeting-flow"]')).to_have_attribute("data-vyn-highlighted", "true")
        expect(page.locator(".vyn-position")).to_have_attribute("data-state", "guiding")
        assert page.evaluate("""() => {
            const target = document.querySelector('[data-vyn-highlighted]').getBoundingClientRect();
            const panel = document.querySelector('.vyn-panel').getBoundingClientRect();
            return panel.right <= target.left || panel.left >= target.right ||
                panel.bottom <= target.top || panel.top >= target.bottom;
        }""")
        shot(page, "vyn-guiding")
        page.keyboard.press("Escape")
        expect(page.get_by_role("region", name="VYN")).to_have_count(0)
        expect(page.get_by_role("button", name="VYN guide")).to_be_focused()
        expect(page.locator(".vyn-position")).to_have_attribute("data-state", "idle")

        vyn = page.get_by_role("button", name="VYN guide")
        box = vyn.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move(0, 0, steps=8)
        expect(page.locator(".vyn-position")).to_have_attribute("data-state", "dragging")
        dragged = vyn.bounding_box()
        assert dragged["x"] >= 0 and dragged["y"] >= 0
        page.mouse.up()
        expect(page.locator(".vyn-position")).to_have_attribute("data-state", "idle")
        meeting = page.locator('[data-vyn-guide="meeting-flow"]')
        meeting.scroll_into_view_if_needed()
        box = vyn.bounding_box()
        drop = meeting.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move(drop["x"] + drop["width"] / 2, drop["y"] + drop["height"] / 2, steps=10)
        page.mouse.up()
        expect(meeting).to_have_attribute("data-vyn-highlighted", "true")
        page.get_by_role("button", name="Return to dock").click()
        expect(page.locator(".vyn-position")).to_have_attribute("data-state", "idle")
        page.get_by_role("link", name="Workspace settings").click()
        expect(page.get_by_role("heading", name="Settings")).to_be_visible()
        shot(page, "settings")
        page.get_by_role("checkbox", name="Autonomous exploration").uncheck()
        page.get_by_role("checkbox", name="Reduce motion", exact=False).check()
        expect(page.locator("html")).to_have_attribute("data-reduced", "true")
        page.get_by_role("button", name="Let VYN sleep").click()
        expect(page.get_by_role("button", name="Wake VYN")).to_be_visible()
        page.get_by_role("checkbox", name="Enable motion").uncheck()
        expect(page.locator("html")).to_have_attribute("data-reduced", "true")
        page.get_by_role("button", name="Restore VYN to dock").click()
        page.get_by_role("checkbox", name="Enable VYN").uncheck()
        expect(page.locator(".vyn-position")).to_have_count(0)
        page.reload()
        expect(page.get_by_role("checkbox", name="Enable VYN")).not_to_be_checked()
        expect(page.get_by_role("checkbox", name="Enable motion")).not_to_be_checked()
        expect(page.get_by_role("checkbox", name="Autonomous exploration")).not_to_be_checked()

        page.route("**/api/v1/health", lambda route: route.abort())
        page.goto(f"{HOST}/workspace")
        expect(page.get_by_role("main").get_by_text("Backend disconnected", exact=True)).to_be_visible()
        page.get_by_role("navigation", name="Workspace").get_by_role("link", name="GitHub Intelligence").click()
        expect(page.get_by_role("heading", name="GitHub Intelligence")).to_be_visible()
        expect(page.get_by_text("Import or refresh a repository", exact=True)).to_be_visible()
        page.get_by_role("navigation", name="Workspace").get_by_role("link", name="Smart AI Engine").click()
        expect(page.get_by_role("heading", name="Smart AI Engine")).to_be_visible()
        expect(page.get_by_role("button", name="Probe local runtime")).to_be_visible()
        shot(page, "module")

        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{HOST}/workspace")
        assert_no_overflow(page)
        page.get_by_role("button", name="Open workspace navigation").click()
        page.get_by_role("navigation", name="Workspace").get_by_role("link", name="Settings").click()
        expect(page.get_by_role("heading", name="Settings")).to_be_visible()
        expect(page.get_by_role("button", name="Open workspace navigation")).to_be_visible()

        static_page = context.new_page()
        static_page.emulate_media(reduced_motion="reduce")
        static_page.clock.install()
        static_page.add_init_script("localStorage.clear()")
        static_page.goto(f"{HOST}/workspace")
        expect(static_page.locator("html")).to_have_attribute("data-reduced", "true")
        static_page.get_by_role("button", name="Wake VYN").click()
        static_page.get_by_role("button", name="Show me around").click()
        expect(static_page.locator(".vyn-position")).to_have_attribute("data-state", "guiding")
        assert static_page.locator(".vyn-position").evaluate("(el) => el.getAnimations().length") == 0
        static_page.get_by_role("button", name="Return to dock").click()
        static_page.clock.run_for(20)
        static_page.clock.fast_forward(39_000)
        expect(static_page.get_by_role("button", name="Wake VYN")).to_be_visible()
        static_page.close()

        docs = context.new_page()
        docs.goto("http://127.0.0.1:8000/docs")
        expect(docs.get_by_text("/api/v1/health", exact=True)).to_be_visible()

        agent_page = context.new_page()
        agent_page.goto(f"{HOST}/workspace")
        instruction = "Prepare a local issue draft from my selected task."
        agent_page.locator("#command").fill(instruction)
        agent_page.get_by_label("Execution mode").select_option("agent")
        agent_page.get_by_role("button", name="Continue to Action Agent").click()
        expect(agent_page).to_have_url(f"{HOST}/workspace/action-agent")
        expect(agent_page.get_by_label("Instruction", exact=True)).to_have_value(instruction)
        expect(agent_page.get_by_role("button", name="Plan and preview")).to_be_disabled()

        assert not external, external
        assert not problems, problems
        browser.close()
    print("Passed: responsive widths, navigation/dialogs, VYN interactions and positions, settings, backend on/off, and loopback-only runtime.")


if __name__ == "__main__":
    run()
