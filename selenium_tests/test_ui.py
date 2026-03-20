"""
Selenium UI tests for DUT Port Manager.

Run locally:
    pip install selenium webdriver-manager
    python -m pytest selenium_tests/ -v

Run inside Docker:
    docker compose up -d
    docker compose exec ui_tests pytest -v
"""
import json
import os
import tempfile
import time
import unittest
import urllib.request
import urllib.error

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = os.getenv("BASE_URL", "http://localhost:5173")
TIMEOUT  = 20

# ── Sample JSON payloads (match the example in ImportPanel.jsx) ──────────────

DUT_CONFIG = {
    "ports_groups": [
        {
            "id": 1, "ports_number": 4,
            "ports_1600G_enabled": [0, 0, 0, 0],
            "ports_800G_enabled":  [0, 0, 0, 1],
            "ports_400G_enabled":  [0, 1, 1, 1],
            "ports_200G_enabled":  [0, 1, 1, 1],
            "ports_100G_enabled":  [1, 1, 1, 1],
        },
        {
            "id": 2, "ports_number": 2,
            "ports_1600G_enabled": [1, 1],
            "ports_800G_enabled":  [0, 1],
            "ports_400G_enabled":  [1, 0],
            "ports_200G_enabled":  [0, 0],
            "ports_100G_enabled":  [0, 0],
        },
    ],
    "stand_alone_ports": [
        {"id": 3, "speed": 1600},
        {"id": 4, "speed": 200},
    ],
}

LINK_DIST = {
    "1": ["ports_groups[0].ports_number[0]", "ports_groups[0].ports_number[2]", "stand_alone_ports[0]"],
    "2": ["ports_groups[0].ports_number[1]", "ports_groups[0].ports_number[3]"],
    "3": ["ports_groups[1].ports_number[0]"],
    "4": ["ports_groups[1].ports_number[1]", "stand_alone_ports[1]"],
}


# ── Shared utilities ─────────────────────────────────────────────────────────

def _api(method, path, data=None):
    """JSON API call via urllib. Returns parsed body or None on error."""
    url = f"{BASE_URL}{path}"
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(
        url, data=body, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except (urllib.error.HTTPError, urllib.error.URLError, Exception):
        return None


def cleanup_all_duts():
    """Delete every DUT via the API so tests start with a clean DB."""
    duts = _api("GET", "/api/duts") or []
    for dut in duts:
        _api("DELETE", f"/api/duts/{dut['id']}")


def create_dut_via_api():
    """Create the standard test DUT via the API. Returns the DUT ID."""
    result = _api("POST", "/api/duts", {
        "dut_config": DUT_CONFIG,
        "link_distribution": LINK_DIST,
    })
    return result["id"]


def make_driver() -> webdriver.Chrome:
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1400,900")
    chrome_bin = os.getenv("CHROME_BIN")
    driver_path = os.getenv("CHROMEDRIVER_PATH")

    if chrome_bin:
        opts.binary_location = chrome_bin

    service = Service(driver_path) if driver_path else Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=opts)


def write_json(data: dict) -> str:
    """Write a dict to a temp .json file and return its absolute path."""
    tf = tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    )
    json.dump(data, tf)
    tf.flush()
    tf.close()
    return tf.name


def upload_and_import(driver, wait, config_path, dist_path):
    """Upload both JSON files and click Import DUT; wait for a DUT card.
    Makes file inputs visible first for Docker headless Chromium compatibility.
    """
    inputs = wait.until(
        lambda d: d.find_elements(By.CSS_SELECTOR, "input[type='file']")
    )
    assert len(inputs) >= 2, "Expected at least 2 file inputs"

    for inp in inputs[:2]:
        driver.execute_script(
            "arguments[0].style.display='block';"
            "arguments[0].style.visibility='visible';"
            "arguments[0].style.opacity='1';",
            inp,
        )
    time.sleep(0.3)

    inputs[0].send_keys(config_path)
    time.sleep(1.0)

    inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
    for inp in inputs[:2]:
        driver.execute_script(
            "arguments[0].style.display='block';"
            "arguments[0].style.visibility='visible';"
            "arguments[0].style.opacity='1';",
            inp,
        )
    inputs[1].send_keys(dist_path)
    time.sleep(1.0)

    btn = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(., 'Import DUT')]")
        )
    )
    btn.click()

    wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//button[contains(., 'Remove')]")
        )
    )


class TestPageLoad(unittest.TestCase):
    """Basic smoke tests – page structure present on load."""

    @classmethod
    def setUpClass(cls):
        cleanup_all_duts()
        cls.driver = make_driver()
        cls.wait   = WebDriverWait(cls.driver, TIMEOUT)
        cls.driver.get(BASE_URL)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def test_01_title_in_header(self):
        """Page header should contain 'DUT Port Manager'."""
        header = self.wait.until(
            EC.presence_of_element_located((By.TAG_NAME, "header"))
        )
        self.assertIn("DUT Port Manager", header.text)

    def test_02_refresh_button_present(self):
        """Refresh button should be visible in the header."""
        btn = self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Refresh')]")
            )
        )
        self.assertTrue(btn.is_displayed())

    def test_03_dut_count_badge_present(self):
        """DUT count badge (e.g. '0 DUTs loaded') should be visible."""
        badge = self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[contains(.,'DUT') and contains(.,'loaded')]")
            )
        )
        self.assertTrue(badge.is_displayed())

    def test_04_import_panel_present(self):
        """'Import New DUT' panel header should be visible."""
        panel = self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'Import New DUT')]")
            )
        )
        self.assertTrue(panel.is_displayed())

    def test_05_two_file_drop_zones_present(self):
        """Both 'DUT Configuration' and 'Link Distribution' drop-zones should render."""
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'DUT Configuration')]")
            )
        )
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'Link Distribution')]")
            )
        )

    def test_06_import_button_disabled_without_files(self):
        """'Import DUT' button should be disabled when no files are selected."""
        btn = self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Import DUT')]")
            )
        )
        self.assertTrue(
            btn.get_attribute("disabled") is not None
            or not btn.is_enabled(),
            "Import DUT button should be disabled before files are chosen",
        )

    def test_07_empty_state_shown(self):
        """'No DUTs loaded' empty-state message should appear when list is empty."""
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'No DUTs loaded')]")
            )
        )

    def test_08_download_examples_link_present(self):
        """'Download example JSONs' link should be visible in the import panel."""
        link = self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Download example JSONs')]")
            )
        )
        self.assertTrue(link.is_displayed())


class TestImportAndDeleteDUT(unittest.TestCase):
    """Full round-trip: import a DUT via file upload, then delete it."""

    @classmethod
    def setUpClass(cls):
        cleanup_all_duts()
        cls.driver      = make_driver()
        cls.wait        = WebDriverWait(cls.driver, TIMEOUT)
        cls.config_file = write_json(DUT_CONFIG)
        cls.dist_file   = write_json(LINK_DIST)
        cls.driver.get(BASE_URL)
        cls.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'Import New DUT')]")
            )
        )
        upload_and_import(cls.driver, cls.wait, cls.config_file, cls.dist_file)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        os.unlink(cls.config_file)
        os.unlink(cls.dist_file)

    # ── tests ─────────────────────────────────────────────────────────────────

    def test_10_import_button_enabled_after_files(self):
        """Import DUT button should become enabled once both files are staged."""
        self.driver.refresh()
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'Import New DUT')]")
            )
        )
        inputs = self.wait.until(
            lambda d: d.find_elements(By.CSS_SELECTOR, "input[type='file']")
        )
        self.assertGreaterEqual(len(inputs), 2)
        for inp in inputs[:2]:
            self.driver.execute_script(
                "arguments[0].style.display='block';"
                "arguments[0].style.visibility='visible';",
                inp,
            )
        time.sleep(0.3)
        inputs[0].send_keys(self.config_file)
        time.sleep(1.0)
        inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
        for inp in inputs[:2]:
            self.driver.execute_script(
                "arguments[0].style.display='block';"
                "arguments[0].style.visibility='visible';",
                inp,
            )
        inputs[1].send_keys(self.dist_file)
        time.sleep(1.0)
        btn = self.wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(., 'Import DUT')]")
            )
        )
        self.assertTrue(btn.is_enabled())
        self.driver.refresh()
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'Import New DUT')]")
            )
        )

    def test_11_import_creates_dut_card(self):
        """A DUT card should be present (imported during setUpClass)."""
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Remove')]")
            )
        )

    def test_12_dut_count_increments(self):
        """DUT count badge should show at least 1 DUT after import."""
        badge = self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[contains(.,'DUT') and contains(.,'loaded')]")
            )
        )
        count_text = badge.text.strip()
        nums = [t for t in count_text.split() if t.isdigit()]
        self.assertTrue(nums, f"No numeric count found in badge: {count_text!r}")
        self.assertGreaterEqual(int(nums[0]), 1)

    def test_13_groups_section_visible(self):
        """Ports Groups section header should be visible inside the DUT card."""
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'PORTS GROUPS') or contains(text(),'Ports Groups')]")
            )
        )

    def test_14_standalone_ports_section_visible(self):
        """Stand-Alone Ports section should appear for the imported DUT."""
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'Stand-Alone') or contains(text(),'STAND-ALONE')]")
            )
        )

    def test_15_link_distribution_section_visible(self):
        """Link Distribution section should appear for the imported DUT."""
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(),'Link Distribution') or contains(text(),'LINK DISTRIBUTION')]")
            )
        )

    def test_16_group_headers_present(self):
        """Group #1 and Group #2 headers should appear in the DUT card."""
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(.,'Group #1')]")
            )
        )
        self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(.,'Group #2')]")
            )
        )

    def test_17_remove_button_present(self):
        """Each DUT card should have a Remove button."""
        btn = self.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Remove')]")
            )
        )
        self.assertTrue(btn.is_displayed())

    def test_18_refresh_button_reloads_duts(self):
        """Clicking Refresh should keep DUT cards visible (data re-fetched)."""
        before_count = len(
            self.driver.find_elements(
                By.XPATH,
                "//button[contains(., 'Remove')]"
            )
        )
        self.driver.find_element(
            By.XPATH, "//button[contains(., 'Refresh')]"
        ).click()
        time.sleep(2.0)
        after_count = len(
            self.driver.find_elements(
                By.XPATH,
                "//button[contains(., 'Remove')]"
            )
        )
        self.assertEqual(before_count, after_count)

    def test_19_delete_dut_removes_card(self):
        """Clicking Remove on a DUT card should remove it from the page."""
        remove_btns = self.wait.until(
            lambda d: d.find_elements(By.XPATH, "//button[contains(., 'Remove')]")
        )
        self.assertGreater(len(remove_btns), 0)
        remove_btns[0].click()
        self.wait.until(
            lambda d: (
                len(d.find_elements(By.XPATH, "//button[contains(., 'Remove')]"))
                < len(remove_btns)
                or len(d.find_elements(By.XPATH, "//*[contains(text(),'No DUTs loaded')]")) > 0
            )
        )


class TestPortManagement(unittest.TestCase):
    """
    Test suite for dynamic port add/remove via clickable speed badges.

    Uses the API to create a single clean DUT (not file upload) so the
    tests focus purely on port interaction logic.

    Initial link loads (single DUT, no runtime ports):
      Link 1 = 1.6T  (SA Port 3)
      Link 2 = —     (no active ports)
      Link 3 = —     (no active ports)
      Link 4 = 200G  (SA Port 4)
    """

    @classmethod
    def setUpClass(cls):
        cleanup_all_duts()
        cls.dut_id = create_dut_via_api()
        cls.driver = make_driver()
        cls.wait   = WebDriverWait(cls.driver, TIMEOUT)
        cls.driver.get(BASE_URL)
        cls.wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[contains(., 'Remove')]")
            )
        )

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        cleanup_all_duts()

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _link_load_now(self, link_num: int) -> str:
        """Return the currently displayed load text for Link #<link_num>."""
        try:
            return self.driver.find_element(
                By.XPATH,
                f"//span[normalize-space(.)='Link #{link_num}']"
                f"/../following-sibling::div"
                f"//span[contains(@class,'font-bold')]",
            ).text.strip()
        except Exception:
            return ""

    def _wait_for_link_load(self, link_num: int, expected: str, timeout: int = 10):
        """Block until Link #<link_num> displays the *expected* load text."""
        WebDriverWait(self.driver, timeout).until(
            lambda _: self._link_load_now(link_num) == expected,
            message=(
                f"Link #{link_num} load did not become '{expected}' "
                f"(actual: '{self._link_load_now(link_num)}')"
            ),
        )

    def _click_port_badge(self, port_label: str, speed_text: str):
        """Click a speed badge inside the port slot identified by port_label.
        Uses presence_of_element_located + JS visibility override because
        the badge container uses 'hidden sm:flex' which may not activate in
        headless Chromium in Docker (media-query not triggered).
        """
        xpath = (
            f"//span[normalize-space(.)='{port_label}']"
            f"/ancestor::div[contains(@class,'rounded-lg')][1]"
            f"//button[normalize-space(.)='{speed_text}']"
        )
        badge = self.wait.until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )
        self.driver.execute_script(
            "arguments[0].parentElement.style.display = 'flex';", badge
        )
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", badge
        )
        time.sleep(0.3)
        self.driver.execute_script("arguments[0].click();", badge)
        time.sleep(1.0)

    # ── Tests ─────────────────────────────────────────────────────────────────

    def test_20_initial_sa_link_loads_shown(self):
        """SA ports must contribute their fixed speed to the initial link loads."""
        self.assertEqual(self._link_load_now(1), "1.6T")
        self.assertEqual(self._link_load_now(4), "200G")

    def test_21_initial_empty_links_show_dash(self):
        """Links with no active ports display '—'."""
        self.assertEqual(self._link_load_now(2), "\u2014")
        self.assertEqual(self._link_load_now(3), "\u2014")

    def test_22_clicking_speed_badge_activates_port_and_updates_load(self):
        """Clicking the 400G badge on P1 activates it and updates Link 2."""
        self._click_port_badge("P1", "400G")
        self._wait_for_link_load(2, "400G")

    def test_23_active_speed_tag_appears_on_port_label(self):
        """After activation a coloured speed tag appears in the port label."""
        active_tag = self.wait.until(EC.presence_of_element_located((
            By.XPATH,
            "//span[normalize-space(.)='P1']"
            "/following-sibling::span[normalize-space(.)='400G']",
        )))
        self.assertTrue(active_tag.is_displayed())

    def test_24_clicking_active_badge_deactivates_port(self):
        """Clicking the active 400G badge deactivates it and restores Link 2."""
        self._click_port_badge("P1", "400G")
        self._wait_for_link_load(2, "\u2014")

    def test_25_two_ports_on_same_link_accumulate_load(self):
        """P1 (400G) + P3 (100G) on Link 2 → combined load of 500G."""
        self._click_port_badge("P1", "400G")
        self._click_port_badge("P3", "100G")
        self._wait_for_link_load(2, "500G")
        self._click_port_badge("P1", "400G")
        self._click_port_badge("P3", "100G")
        self._wait_for_link_load(2, "\u2014")

    def test_26_adding_to_occupied_slot_shows_error_modal(self):
        """Trying to change speed on an occupied slot shows an error modal."""
        self._click_port_badge("P1", "400G")
        self._wait_for_link_load(2, "400G")
        self._click_port_badge("P1", "200G")
        modal_header = self.wait.until(EC.presence_of_element_located((
            By.XPATH,
            "//div[contains(@class,'fixed') and contains(@class,'inset-0')]"
            "//span[normalize-space(.)='Error']",
        )))
        self.assertTrue(modal_header.is_displayed())
        self.wait.until(EC.element_to_be_clickable((
            By.XPATH, "//button[normalize-space(.)='Close']",
        ))).click()
        time.sleep(0.5)
        self._click_port_badge("P1", "400G")
        self._wait_for_link_load(2, "\u2014")

    def test_27_error_modal_shows_human_readable_message(self):
        """Error modal body is readable and not '[object Object]'."""
        self._click_port_badge("P1", "400G")
        self._wait_for_link_load(2, "400G")
        self._click_port_badge("P1", "200G")
        body_para = self.wait.until(EC.presence_of_element_located((
            By.XPATH,
            "//div[contains(@class,'fixed') and contains(@class,'inset-0')]"
            "//div[contains(@class,'py-5')]//p",
        )))
        error_text = body_para.text.strip()
        self.assertNotEqual(error_text, "")
        self.assertNotIn("[object Object]", error_text)
        self.assertGreater(len(error_text), 10)
        self.wait.until(EC.element_to_be_clickable((
            By.XPATH, "//button[normalize-space(.)='Close']",
        ))).click()
        time.sleep(0.5)
        self._click_port_badge("P1", "400G")
        self._wait_for_link_load(2, "\u2014")


if __name__ == "__main__":
    unittest.main(verbosity=2)
