"""Measure VYN's autonomous 3D motion before direct input."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

HOST = "http://localhost:5173"
ROOT = Path(__file__).resolve().parents[2] / "test-output" / "part-02"


def position(page):
    return page.locator(".vyn-position").evaluate(
        "(el) => {const {x,y} = el.getBoundingClientRect(); return [x,y]}"
    )


def motion_stats(page):
    return page.evaluate("""() => ({
        canvases: document.querySelectorAll('canvas').length,
        dockAnimations: document.querySelector('.vyn-position').getAnimations({subtree: true}).length,
        reduced: document.documentElement.dataset.reduced
    })""")


def page_context(browser, external, video=False):
    options = {"viewport": {"width": 1440, "height": 900}}
    if video:
        options.update(record_video_dir=ROOT / "videos", record_video_size={"width": 960, "height": 600})
    context = browser.new_context(**options)

    def local_only(route):
        address = urlsplit(route.request.url)
        if address.scheme in {"http", "https"} and address.hostname not in {"localhost", "127.0.0.1", "::1"}:
            external.append(route.request.url)
            route.abort()
        else:
            route.continue_()

    context.route("**/*", local_only)
    return context


def production_capture(browser, external):
    context = page_context(browser, external, video=True)
    page = context.new_page()
    page.add_init_script("""(() => {
        window.ACTOVYN_trace = [];
        const listener = new MutationObserver((changes) => {
            for (const change of changes) {
                const target = change.target;
                if (change.attributeName !== 'data-state' || !target.matches?.('.vyn-position')) continue;
                const {x,y} = target.getBoundingClientRect();
                window.ACTOVYN_trace.push({state: target.dataset.state, point: [x,y], at: performance.now()});
            }
        });
        listener.observe(document, {subtree: true, attributes: true, attributeFilter: ['data-state']});
    })()""")
    page.goto(f"{HOST}/workspace")
    actor = page.locator(".vyn-position")
    canvas = actor.locator("canvas[data-joints]")
    expect(actor).to_have_attribute("data-state", "sleeping")
    expect(canvas).to_have_count(1)
    home = position(page)
    start = canvas.get_attribute("data-joints")
    page.wait_for_function(
        "(sample) => document.querySelector('.vyn-position canvas').dataset.joints !== sample",
        arg=start,
    )
    second = canvas.get_attribute("data-joints")
    stats = motion_stats(page)
    # No mouse, keyboard or page-clock input before the character reaches its autonomous stop.
    page.wait_for_function("window.ACTOVYN_trace.some(entry => entry.state === 'observing')", timeout=49_000)
    observation = page.evaluate("window.ACTOVYN_trace.find(entry => entry.state === 'observing')")
    observed = round(observation["at"] / 1000, 2)
    away = observation["point"]
    assert 12 <= ((home[0] - away[0]) ** 2 + (home[1] - away[1]) ** 2) ** .5 <= 160
    page.screenshot(path=ROOT / "after" / "vyn-autonomous.png")
    page.wait_for_function("""(home) => {
        const el = document.querySelector('.vyn-position');
        const {x,y} = el.getBoundingClientRect();
        return Math.abs(x - home[0]) < .1 && Math.abs(y - home[1]) < .1
            && !['returning','exploring','hovering','observing'].includes(el.dataset.state);
    }""", arg=home)
    assert position(page) == home
    actor.get_by_role("button").click()
    page.get_by_role("button", name="Explore MeetingFlow").click()
    expect(actor).to_have_attribute("data-state", "guiding")
    page.screenshot(path=ROOT / "after" / "vyn-guiding.png")
    page.get_by_role("button", name="Return to dock").click()
    expect(actor).to_have_attribute("data-state", "idle")
    # Keep actual pointer capture, but give the test flick a deterministic gesture clock.
    page.evaluate("""() => {
        const start = performance.now();
        let count = 0;
        const stamp = (event) => Object.defineProperty(event, 'timeStamp', { value: start + count++ * 23 });
        const events = ['pointerdown', 'pointermove', 'pointerup'];
        events.forEach((name) => addEventListener(name, stamp, true));
        window.finishACTOVYNFlick = () => events.forEach((name) => removeEventListener(name, stamp, true));
    }""")
    start_box = actor.bounding_box()
    x = start_box["x"] + start_box["width"] / 2
    y = start_box["y"] + start_box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x - 55, y)
    page.mouse.move(x - 105, y)
    page.mouse.move(x - 155, y)
    page.mouse.up()
    page.evaluate("window.finishACTOVYNFlick()")
    page.wait_for_function("window.ACTOVYN_trace.some(entry => entry.state === 'tumbling')")
    thrown = position(page)
    assert 0 < thrown[0] < 1440 and 0 < thrown[1] < 900
    expect(actor).to_have_attribute("data-state", "idle", timeout=5_000)
    assert position(page) == home
    page.emulate_media(reduced_motion="reduce")
    expect(page.locator("html")).to_have_attribute("data-reduced", "true")
    assert actor.evaluate("(el) => el.getAnimations({subtree: true}).length") == 0
    actor.get_by_role("button").click()
    page.get_by_role("button", name="Show me around").click()
    expect(actor).to_have_attribute("data-state", "guiding")
    page.screenshot(path=ROOT / "after" / "vyn-reduced-motion.png")
    video = page.video
    context.close()
    video.save_as(ROOT / "videos" / "vyn-motion.webm")
    video.delete()
    return {
        "production_seconds_to_observation": observed, "sleep_joint_samples": [json.loads(start), json.loads(second)],
        "dock": home, "autonomous_stop": away, "throw_sample": thrown, "reduced_motion_animation_count": 0,
        "sleep_browser_observation": stats,
    }


def clock_checks(browser, external):
    context = page_context(browser, external)
    page = context.new_page()
    page.clock.install()
    page.add_init_script("Math.random = () => 0")
    page.goto(f"{HOST}/workspace")
    actor = page.locator(".vyn-position")
    expect(actor).to_have_attribute("data-state", "sleeping")
    page.get_by_role("textbox").focus()
    page.clock.fast_forward(24_000)
    expect(actor).to_have_attribute("data-state", "sleeping")
    page.get_by_role("textbox").blur()
    page.clock.fast_forward(6_100)
    expect(actor).to_have_attribute("data-state", "waking")
    page.clock.fast_forward(940)
    expect(actor).to_have_attribute("data-state", "exploring")
    actor.evaluate("""(el) => {
        const travel = el.getAnimations()[0];
        travel.pause();
        travel.currentTime = 165;
    }""")
    page.clock.run_for(40)
    page.wait_for_function("""() => {
        const rect = document.querySelector('.vyn-position').getBoundingClientRect();
        return document.elementFromPoint(rect.x + 44, rect.y + 74)?.closest('.vyn-character');
    }""")
    traveling = position(page)
    page.mouse.move(traveling[0] + 44, traveling[1] + 74)
    page.mouse.down()
    picked_up = position(page)
    page.mouse.move(picked_up[0] + 29, picked_up[1] + 66)
    expect(actor).to_have_attribute("data-state", "dragging")
    assert abs(position(page)[0] - picked_up[0]) < 24
    page.mouse.up()
    page.set_viewport_size({"width": 390, "height": 844})
    expect(actor).to_have_attribute("data-state", "idle")
    page.clock.run_for(50)
    page.wait_for_function("""() => {
        const rect = document.querySelector('.vyn-position').getBoundingClientRect();
        return rect.x > 0 && rect.right <= innerWidth;
    }""")
    resized = actor.bounding_box()
    assert resized["x"] > 0 and resized["x"] + resized["width"] <= 390

    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(f"{HOST}/workspace")
    page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', { configurable: true, value: true });
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    page.clock.fast_forward(45_000)
    expect(actor).to_have_attribute("data-state", "sleeping")
    expect(actor).to_have_attribute("data-visible", "false")
    page.evaluate("() => {delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))}")
    page.evaluate("""() => {
        const modal = document.createElement('dialog');
        modal.textContent = 'Modal interruption test';
        document.body.append(modal);
        modal.showModal();
    }""")
    expect(page.get_by_role("dialog")).to_be_visible()
    page.clock.fast_forward(45_000)
    expect(actor).to_have_attribute("data-state", "sleeping")
    page.evaluate("document.querySelector('dialog').close()")
    expect(page.get_by_role("dialog")).to_have_count(0)
    page.clock.fast_forward(6_500)
    expect(actor).to_have_attribute("data-state", "waking")
    context.close()


def run():
    for folder in ["after", "videos"]:
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("ACTOVYN_CHROMIUM") or None,
                                             args=["--enable-unsafe-swiftshader"])
        external = []
        clock_checks(browser, external)
        result = production_capture(browser, external)
        assert not external, external
        browser.close()
    summary = json.dumps(result, indent=2)
    (ROOT / "motion-measurements.json").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    run()
