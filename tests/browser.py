"""Local smoke test. Requires both apps running. Uses a separate temporary workspace for writes."""

import os, secrets, subprocess, sys, tempfile, time
import httpx, pymupdf
from dotenv import dotenv_values
from playwright.sync_api import sync_playwright, expect


def login(page, key):
    page.get_by_placeholder("Workspace key").fill(key)
    page.get_by_text("Sign in", exact=True).click()
    expect(page.locator(".list button").first).to_be_visible()


def flow(page, keys):
    page.goto("http://127.0.0.1:8011/ui/")
    login(page, keys["ANALYST_TOKEN"])
    page.locator("summary").first.click()
    page.get_by_placeholder("Company name").fill("Test GmbH")
    page.locator("input[name=skills]").fill("ISO 27001, Cloud")
    page.get_by_text("Save profile").click()
    expect(page.get_by_text("Profile saved")).to_be_visible()
    with pymupdf.open() as pdf:
        for line in ("Unlimited liability.", "Der Anbieter muss ISO 27001 nachweisen."):
            pdf.new_page().insert_text((50, 50), line)
        page.locator("input[type=file]").set_input_files(
            {"name": "spec.pdf", "mimeType": "application/pdf", "buffer": pdf.tobytes()}
        )
    page.locator("input[name=q]").fill("ISO 27001")
    if os.getenv("RECORD_DEMO"):
        page.locator("input[name=semantic]").uncheck()
    page.get_by_text("Find evidence").click()
    expect(page.get_by_text("Source passages", exact=False)).to_be_visible(
        timeout=120000
    )
    page.get_by_text("Source passages", exact=False).click()
    expect(page.get_by_text("spec.pdf · p. 2").first).to_be_visible()
    page.get_by_text("Assess tender").click()
    expect(page.get_by_text("Hold for evidence")).to_be_visible(timeout=15000)
    page.locator("select[name=status0]").select_option("met")
    page.get_by_placeholder("Company evidence reference").fill(
        "Synthetic certificate 42"
    )
    page.get_by_text("Reassess with evidence").click()
    expect(page.get_by_text("Potentially eligible", exact=False)).to_be_visible(
        timeout=15000
    )
    page.get_by_text("Sign out").click()
    login(page, keys["REVIEWER_TOKEN"])
    page.get_by_placeholder("Review rationale").fill("Need insurance evidence")
    page.get_by_text("Record decision").click()
    expect(page.get_by_text("Decision · revise", exact=False)).to_be_visible()
    print("PDF, retrieval, assessment, reviewer decision passed", flush=True)


def main():
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as folder:
        browser = pw.chromium.launch(slow_mo=400 if os.getenv("RECORD_DEMO") else 0)
        page = browser.new_page()
        page.on("pageerror", lambda error: print(error))
        page.goto("http://127.0.0.1:8008/ui/")
        page.get_by_label("Tender keyword").fill("Cloud")
        page.get_by_text("Search", exact=True).click()
        expect(page.get_by_text("Cloud hosting for schools")).to_be_visible()
        page.goto("http://127.0.0.1:8010/ui/")
        login(page, dotenv_values("ops/private.env")["ANALYST_TOKEN"])
        print("Demo and live private browser passed", flush=True)
        env = dict(
            os.environ,
            ANALYST_TOKEN=secrets.token_hex(24),
            REVIEWER_TOKEN=secrets.token_hex(24),
            DATABASE_URL="sqlite:///" + folder + "/test.db",
            PYTHON_DOTENV_DISABLED="1",
            HF_HUB_OFFLINE="1",
            QDRANT_URL="http://127.0.0.1:6339",
            PILOT_DATA=folder,
            PILOT_COLLECTION="test_" + secrets.token_hex(6),
        )
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], env=env, check=True
        )
        children = []
        try:
            for args in [
                ["backend.worker"],
                ["uvicorn", "backend.private:app", "--port", "8011"],
            ]:
                children.append(
                    subprocess.Popen([sys.executable, "-m", *args], env=env)
                )
            for _ in range(60):
                try:
                    httpx.get("http://127.0.0.1:8011/health").raise_for_status()
                    break
                except httpx.ConnectError:
                    time.sleep(0.25)
            httpx.post(
                "http://127.0.0.1:8011/tenders",
                headers={"Authorization": "Bearer " + env["ANALYST_TOKEN"]},
                json={"title": "Cloud"},
            ).raise_for_status()
            if os.getenv("RECORD_DEMO"):
                context = browser.new_context(
                    record_video_dir=folder,
                    record_video_size={"width": 1280, "height": 800},
                    viewport={"width": 1280, "height": 800},
                )
                page = context.new_page()
            flow(page, env)
            if os.getenv("RECORD_DEMO"):
                page.wait_for_timeout(1600)
                context.close()
                page.video.save_as("storage/tenderpilot-demo.webm")
        finally:
            for proc in children:
                proc.terminate()
                proc.wait(timeout=15)
            httpx.delete(env["QDRANT_URL"] + "/collections/" + env["PILOT_COLLECTION"])
            browser.close()


if __name__ == "__main__":
    main()
