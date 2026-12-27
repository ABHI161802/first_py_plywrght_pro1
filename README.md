# TutorialsNinja Playwright Test Framework

This is the repaired version of your uploaded `playwright_rep` project. It keeps
your existing Page Object Model, test cases, test data and utility modules.

## 1. Open the project

Extract the ZIP and open the `playwright_rep` folder in PyCharm.

## 2. Create/activate your virtual environment (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
playwright install chromium
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Run tests

Headless (recommended default):
```powershell
pytest
```

Visible browser:
```powershell
pytest --headed
```

Run only login tests:
```powershell
pytest tests/test_login.py
```

Run all sanity tests:
```powershell
pytest -m sanity
```

Run regression-marked tests:
```powershell
pytest -m regression
```

Run a different browser:
```powershell
pytest --browser=firefox
```
Install that browser first with `playwright install firefox`.

## 4. Reports and debugging artifacts

- HTML report: `reports/myreport.html`
- Allure raw results: `reports/allure-results/`
- Screenshots: `reports/screenshots/`
- Traces: `reports/traces/`
- Videos: `reports/videos/` (videos are retained on failure by default)

Open the HTML report in a browser. To create an Allure HTML report, install
Allure Commandline separately and run:
```powershell
allure serve reports/allure-results
```

## 5. Important notes

- This framework uses **synchronous Playwright**. Keep tests as normal `def`
  functions and use `playwright.sync_api`; do not mix `async def` / `await`
  with these fixtures.
- The fixture normalizes browser values returned as strings or lists.
- Browser, context and Playwright are closed through managed cleanup, including
  when a test fails during setup.
- Allure is optional at runtime; screenshot/trace collection still works if
  `allure-pytest` is not installed.
- `config.py` contains sample login credentials from the source project.
  Replace them with a real test account before expecting the valid-login test
  to pass. Do not commit real credentials to Git.
- The website is a public demo and can change or be unavailable. A test failure
  caused by website behavior or demo credentials is separate from fixture setup.

## 6. GitHub Actions

A workflow is included at `.github/workflows/pytest.yml`. It installs Chromium
and runs the suite headlessly on pushes and pull requests.


## Valid login test troubleshooting

The public TutorialsNinja demo site is shared; sample accounts can be changed, reset,
or disabled. A passing browser setup does not guarantee that the configured account
is still valid. The valid-login test now uses Playwright auto-waiting and reports the
site's login error if credentials are rejected.

Set an active account in PowerShell (do not commit real credentials):

```powershell
$env:TUTORIALSNINJA_EMAIL = "your-active-demo-email@example.com"
$env:TUTORIALSNINJA_PASSWORD = "your-demo-password"
pytest tests/test_login.py::test_valid_user_login -v
```

If the site rejects the account, use a currently working test account. The test
cannot make an invalid or disabled account log in successfully.
