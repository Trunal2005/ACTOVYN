"""Browser evidence for the real 3D character and local command flow."""
import json
import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2] / "test-output" / "part-02"
BASE = "http://localhost:5173"


def snapshot(page, filename, folder="after"):
    page.screenshot(path=ROOT / folder / f"{filename}.png", timeout=12_000)


def joints(page):
    return json.loads(page.locator("canvas[data-joints]").first.get_attribute("data-joints"))


def telemetry(page):
    canvas = page.locator("canvas[data-triangles]")
    stage = canvas.first.evaluate("(value) => ({...value.dataset})") if canvas.count() else {}
    try:
        gpu = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=4, check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        gpu = None
    return {"canvas": stage, "host_gpu_mib_and_percent": gpu}


def visual(page):
    performance = {}
    for width, height in [(1920, 1080), (1440, 900), (1366, 768), (1280, 720), (768, 1024), (390, 844)]:
        page.set_viewport_size({"width": width, "height": height})
        assert page.goto(BASE, wait_until="domcontentloaded").ok
        expect(page.get_by_role("heading", level=1)).to_contain_text("Your local AI.")
        expect(page.locator("canvas[data-triangles]")).to_have_count(1, timeout=10_000)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.evaluate("document.fonts.ready")
        if width >= 1280:
            assert page.locator(".agent-trust").evaluate("(el) => el.getBoundingClientRect().bottom <= innerHeight + 2")
        snapshot(page, f"landing-{width}")
        page.get_by_role("button", name="Documents", exact=True).click()
        expect(page.get_by_text("Find what matters")).to_be_visible()
        if width == 1440:
            snapshot(page, "hero-documents")
            page.wait_for_timeout(1200)
            performance["hero_balanced"] = telemetry(page)

    page.set_viewport_size({"width": 1440, "height": 900})
    assert page.goto(BASE + "/dev/vyn-lab").ok
    expect(page.locator("canvas[data-triangles]")).to_have_count(1)
    for name, label in [("Front", "front"), ("Left ¾", "three-quarter-left"), ("Right ¾", "three-quarter-right"),
                        ("Side", "side"), ("Rear", "rear")]:
        page.get_by_role("button", name=name, exact=True).click()
        page.wait_for_timeout(730)
        snapshot(page, label, "character")
    expect(page.locator("canvas")).to_have_attribute("data-engine", "three.js r183")
    page.get_by_role("button", name="Front", exact=True).click()
    page.get_by_label("Animation").select_option("sleeping")
    expect(page.locator("canvas")).to_have_attribute("data-act", "sleeping")
    rest = joints(page)
    snapshot(page, "sleeping", "character")
    page.get_by_label("Animation").select_option("walking")
    expect(page.locator("canvas")).to_have_attribute("data-act", "walking")
    step_a = joints(page)
    page.wait_for_function(
        "(earlier) => {const j = JSON.parse(document.querySelector('canvas').dataset.joints); return Math.abs(j[2]-earlier[2]) > .08 && Math.abs(j[4]-earlier[4]) > .08}",
        arg=step_a,
    )
    step_b = joints(page)
    assert abs(rest[0]) > .10
    snapshot(page, "walking", "character")
    performance["rig_joints"] = {"sleep": rest, "walk_a": step_a, "walk_b": step_b}

    assert page.goto(BASE + "/workspace").ok
    actor = page.locator(".vyn-position")
    expect(actor).to_have_attribute("data-state", "sleeping")
    expect(actor.locator("canvas[data-triangles]")).to_have_count(1)
    snapshot(page, "workspace")
    page.wait_for_timeout(1200)
    performance["workspace_balanced"] = telemetry(page)
    page.get_by_role("button", name="Wake VYN").click()
    expect(actor).to_have_attribute("data-state", "greeting")
    page.get_by_role("button", name="Explore MeetingFlow").click()
    expect(actor).to_have_attribute("data-state", "guiding")
    expect(page.locator('[data-vyn-guide="meeting-flow"]')).to_have_attribute("data-vyn-highlighted", "true")
    snapshot(page, "guiding", "character")
    page.get_by_role("button", name="Return to dock").click()
    expect(actor).to_have_attribute("data-state", "idle")
    return performance


def inference(page, performance):
    page.get_by_role("link", name="Workspace settings").click()
    expect(page.get_by_role("heading", name="Settings", exact=True)).to_be_visible()
    expect(page.get_by_role("combobox", name="Local model")).to_be_enabled(timeout=10_000)
    snapshot(page, "settings")
    page.get_by_role("navigation", name="Workspace").get_by_role("link", name="Overview").click()
    expect(page.get_by_text("Local model ·", exact=False).first).to_be_visible()
    actor = page.locator(".vyn-position")
    prompt = page.get_by_role("textbox", name="What would you like to accomplish?")
    prompt.fill("Explain in three short points what a Git commit is and why teams use commit messages.")
    page.get_by_role("button", name="Run command").click()
    expect(actor).to_have_attribute("data-ai-phase", "working", timeout=8500)
    expect(actor.locator("canvas")).to_have_attribute("data-quality", "low", timeout=5000)
    performance["during_inference_adaptive"] = telemetry(page)
    expect(page.locator(".command-output")).to_be_visible(timeout=100_000)
    assert len(page.locator(".command-output").inner_text().strip()) > 10
    snapshot(page, "actual-local-response")
    page.get_by_role("link", name="Workspace settings").click()
    page.get_by_role("checkbox", name="Resource-saving mode").check()
    page.get_by_role("navigation", name="Workspace").get_by_role("link", name="Overview").click()
    expect(actor.locator("canvas")).to_have_attribute("data-quality", "low")
    page.get_by_role("combobox", name="Execution mode").select_option("extract")
    page.get_by_role("textbox", name="What would you like to accomplish?").fill("Nina must review the budget by Tuesday.")
    page.get_by_role("button", name="Run command").click()
    expect(actor).to_have_attribute("data-ai-phase", "working", timeout=8500)
    performance["during_inference_low"] = telemetry(page)
    expect(page.locator(".result-items")).to_contain_text("Nina", timeout=100_000)
    expect(page.locator(".result-items")).to_contain_text("Tuesday")
    snapshot(page, "actual-structured-extraction")
    page.get_by_role("combobox", name="Execution mode").select_option("count")
    page.get_by_role("textbox", name="What would you like to accomplish?").fill("One two three four")
    page.get_by_role("button", name="Run command").click()
    expect(page.get_by_text("Deterministic result · word count")).to_be_visible()
    expect(page.locator(".command-result dd")).to_have_text("4")
    snapshot(page, "actual-deterministic-tool")
    page.get_by_role("link", name="Workspace settings").click()
    page.get_by_role("checkbox", name="Enable VYN").uncheck()
    expect(page.locator(".vyn-position")).to_have_count(0)
    performance["workspace_vyn_disabled"] = telemetry(page)


def run():
    for folder in ("after", "character", "videos", "measurements"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    external = []
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("ACTOVYN_CHROMIUM") or None,
                                             args=["--enable-unsafe-swiftshader"])
        context = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=ROOT / "videos",
                                      record_video_size={"width": 960, "height": 600})
        context.on("weberror", lambda event: errors.append(str(event.error)))

        def offline(route):
            target = urlsplit(route.request.url)
            if target.scheme in {"http", "https"} and target.hostname not in {"127.0.0.1", "localhost", "::1"}:
                external.append(route.request.url)
                route.abort()
            else:
                route.continue_()

        context.route("**/*", offline)
        page = context.new_page()
        data = visual(page)
        if os.environ.get("ACTOVYN_VISUAL_ONLY") != "1":
            inference(page, data)
        video = page.video
        context.close()
        video.save_as(ROOT / "videos" / ("character.webm" if os.environ.get("ACTOVYN_VISUAL_ONLY") == "1" else "part-02-browser.webm"))
        video.delete()
        browser.close()
    assert not external, external
    assert not errors, errors
    (ROOT / "measurements" / ("visual.json" if os.environ.get("ACTOVYN_VISUAL_ONLY") == "1" else "browser.json")).write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    run()
