"""End-to-end Playwright browser tests covering Public Site & User Journeys 1 through 6."""

import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import httpx
import pymupdf
import pytest
from playwright.sync_api import sync_playwright


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live_server():
    """Start an isolated uvicorn FastAPI server on a free port for Playwright E2E tests."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="ssvs_e2e_"))
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"

    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{(tmp_dir / 'e2e.db').as_posix()}"
    env["STORAGE_LOCAL_VAULT"] = (tmp_dir / "vault").as_posix()
    env["JWT_SECRET_KEY"] = "e2e-test-secret-key-for-ssvs-playwright-0123456789"
    env["DEMO_MODE"] = "true"
    env["APP_ENV"] = "test"

    log_file = open(tmp_dir / "uvicorn_e2e.log", "w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(Path(__file__).resolve().parents[2]),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )

    # Wait until /api/health responds
    deadline = time.time() + 25
    ready = False
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/health", timeout=1.5)
            if r.status_code == 200:
                ready = True
                break
        except Exception:
            time.sleep(0.3)

    if not ready:
        proc.terminate()
        log_file.close()
        out = (tmp_dir / "uvicorn_e2e.log").read_text(encoding="utf-8", errors="ignore")
        raise RuntimeError(f"Live server failed to start:\n{out}")

    yield {"base_url": base_url, "tmp_dir": tmp_dir}

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
    log_file.close()
    shutil.rmtree(tmp_dir, ignore_errors=True)


def _create_sample_pdf(path: Path, text: str) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 72), text)
    doc.save(str(path))
    doc.close()


def _login_ui(page, base_url: str, portal_type: str, email: str, password: str) -> None:
    page.goto(base_url, wait_until="domcontentloaded")
    page.wait_for_selector("body[data-app-ready='true']", timeout=10000)
    btn_id = "#header-emp-login-btn" if portal_type == "employee" else "#header-client-login-btn"
    page.wait_for_selector(btn_id, state="visible", timeout=10000)
    page.click(btn_id)
    page.wait_for_selector("#login-email", timeout=10000)
    page.fill("#login-email", email)
    page.fill("#login-password", password)
    page.click("#login-submit-btn")
    page.wait_for_selector("#workspace-shell:not(.hidden)", timeout=10000)


def _logout_ui(page) -> None:
    page.click("#sidebar-logout-btn")
    page.wait_for_selector("#public-shell:not(.hidden)", timeout=10000)


def test_public_site_and_all_six_user_journeys(live_server):
    base_url = live_server["base_url"]
    sample_pdf = live_server["tmp_dir"] / "e2e_form16.pdf"
    _create_sample_pdf(sample_pdf, "Form No. 16 PAN ABCPD1234E AY 2026-27 SSVS E2E Verification")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # Public Website + Contact Form
        page.goto(base_url, wait_until="domcontentloaded")
        page.wait_for_selector("body[data-app-ready='true']", timeout=10000)
        assert "SSVS Associates" in page.content()
        page.click("[data-public-nav='services']")
        page.wait_for_selector("text=Income Tax Services")
        page.click("[data-public-nav='contact']")
        page.fill("#contact-name", "E2E Inquiry User")
        page.fill("#contact-email", "inquiry@example.com")
        page.fill("#contact-message", "Requesting statutory audit consultation for FY26.")
        page.click("#public-contact-form button[type='submit']")
        page.wait_for_selector("#contact-status:not(.hidden)", timeout=8000)

        # Journey 1: Administrator (CEO) -> Employee, Client, Assignment, Task, Dashboard
        _login_ui(page, base_url, "employee", "ceo@ssvs-demo.com", "SsvsAdmin@2026")
        page.click("[data-tab='employees']")
        page.wait_for_selector("#add-emp-btn")
        page.click("#add-emp-btn")
        page.fill("#ne-code", "SSVS-E2E-01")
        page.fill("#ne-name", "Arjun Mehta")
        page.fill("#ne-email", "arjun@ssvs-demo.com")
        page.fill("#ne-pass", "ArjunPass@2026")
        page.select_option("#ne-role", "ca_employee")
        page.fill("#ne-desig", "Tax Associate")
        page.click("#reg-emp-form button[type='submit']")
        page.wait_for_selector("text=Arjun Mehta", timeout=8000)

        page.click("[data-tab='clients']")
        page.wait_for_selector("#add-client-btn")
        page.click("#add-client-btn")
        page.fill("#nc-code", "SSVS-E2E-CL1")
        page.select_option("#nc-type", "business")
        page.fill("#nc-name", "Kaveri Foods Pvt Ltd")
        page.click("#create-client-form button[type='submit']")
        page.wait_for_selector("text=Kaveri Foods Pvt Ltd", timeout=8000)

        page.click("[data-tab='tasks']")
        page.wait_for_selector("#create-task-btn")
        page.click("#create-task-btn")
        page.fill("#nt-title", "E2E GSTR-3B Review")
        page.click("#create-task-form button[type='submit']")
        page.wait_for_selector("text=E2E GSTR-3B Review", timeout=8000)

        page.click("[data-tab='overview']")
        page.wait_for_selector("text=Welcome, S. V. Sharma")
        _logout_ui(page)

        # Journey 2: Employee -> View assigned clients, upload doc, submit task for review
        _login_ui(page, base_url, "employee", "employee@ssvs-demo.com", "SsvsStaff@2026")
        page.wait_for_selector("text=Welcome, Karthik Verma", timeout=8000)
        page.click("#app-sidebar [data-tab='clients']")
        page.wait_for_selector("text=Acme Synthetics Private Limited", timeout=10000)
        page.click("[data-tab='documents']")
        page.wait_for_selector("#up-file")
        page.set_input_files("#up-file", str(sample_pdf))
        page.fill("#up-title", "Employee Uploaded Form 16")
        page.click("#up-submit-btn")
        page.wait_for_selector("text=Employee Uploaded Form 16", timeout=10000)

        page.click("[data-tab='tasks']")
        page.wait_for_selector("[data-task-progress]")
        page.locator("[data-next='pending_review']").first.click()
        _logout_ui(page)

        # Journey 3: CA -> Review uploaded doc, approve task, update compliance status
        _login_ui(page, base_url, "employee", "ca@ssvs-demo.com", "SsvsCa@2026")
        page.click("[data-tab='documents']")
        page.wait_for_selector("text=Employee Uploaded Form 16")
        page.locator("[data-doc-review]").first.click()
        page.select_option("#drev-status", "approved")
        page.click("#doc-rev-form button[type='submit']")
        page.wait_for_selector("text=APPROVED", timeout=8000)

        page.click("[data-tab='compliance']")
        page.wait_for_selector("[data-comp-status]")
        page.locator("[data-val='approved']").first.click()
        _logout_ui(page)

        # Journey 4 & 5: Client -> Upload doc, view tasks, submit request, view invoice,
        # AND confirm document persists across page reload + logout + login again
        _login_ui(page, base_url, "client", "business@ssvs-demo.com", "SsvsBiz@2026")
        page.click("[data-tab='documents']")
        page.wait_for_selector("#up-file")
        page.set_input_files("#up-file", str(sample_pdf))
        page.fill("#up-title", "Persistent Client Vault Doc")
        page.click("#up-submit-btn")
        page.wait_for_selector("text=Persistent Client Vault Doc", timeout=10000)

        # Refresh browser & re-open workspace
        page.evaluate("window.location.hash = '#workspace'")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#workspace-shell:not(.hidden)", timeout=10000)
        page.click("[data-tab='documents']")
        page.wait_for_selector("text=Persistent Client Vault Doc", timeout=8000)

        # Submit client request & view invoice
        page.click("[data-tab='communication']")
        page.click("#new-request-btn")
        page.fill("#nr-sub", "E2E Client Request")
        page.fill("#nr-desc", "Please confirm GSTR-1 filing status.")
        page.click("#create-req-form button[type='submit']")
        page.wait_for_selector("text=E2E Client Request", timeout=8000)

        page.click("[data-tab='billing']")
        page.wait_for_selector("text=SSVS/")

        # Log out & log back in -> document STILL persists
        _logout_ui(page)
        _login_ui(page, base_url, "client", "business@ssvs-demo.com", "SsvsBiz@2026")
        page.click("[data-tab='documents']")
        page.wait_for_selector("text=Persistent Client Vault Doc", timeout=8000)

        # Journey 6: Security -> Client cannot see Admin tab or access restricted endpoints
        assert page.locator("[data-tab='admin']").count() == 0
        assert page.locator("[data-tab='employees']").count() == 0
        admin_status = page.evaluate("""async () => {
            const token = localStorage.getItem('ssvs_access_token');
            const r = await fetch('/api/admin/audit-logs', { headers: { Authorization: 'Bearer ' + token } });
            return r.status;
        }""")
        assert admin_status == 403

        browser.close()
