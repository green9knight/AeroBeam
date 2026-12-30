from spar_sections import ANGLE_DESCRIPTIONS
from web_app import _get_defaults_response
import unittest
from pathlib import Path


class WebDefaultsTest(unittest.TestCase):
    def test_web_app_shows_version(self):
        html = Path("web/index.html").read_text(encoding="utf-8")
        self.assertIn("AeroBeam Web v1.2.4", html)
        self.assertEqual(_get_defaults_response()["version"], "1.2.4")

    def test_large_angle_is_available_to_web_defaults(self):
        # The web defaults endpoint builds directly from ANGLE_DESCRIPTIONS.
        # This guards against accidentally removing the large cap angles from
        # the browser quick-select data source.
        self.assertIn("2-1/2 x 2-1/2 x 3/8", ANGLE_DESCRIPTIONS)

    def test_spar_location_inputs_are_always_visible_in_web_html(self):
        html = Path("web/index.html").read_text(encoding="utf-8")
        self.assertIn('data-key="front_spar_percent"', html)
        self.assertIn('data-key="rear_spar_percent"', html)
        self.assertIn('Front spar x/c location', html)
        self.assertIn('Rear spar x/c location', html)

    def test_input_panel_uses_page_scroll_not_nested_scroll(self):
        html = Path("web/index.html").read_text(encoding="utf-8")
        css = Path("web/styles.css").read_text(encoding="utf-8")
        self.assertIn('class="method-status-details"', html)
        self.assertNotIn('class="method-status-details" open', html)
        self.assertNotIn("max-height: calc(100vh - 6.5rem)", css)
        self.assertIn("overflow: visible", css)

    def test_flanged_hole_suggestion_buttons_exist(self):
        html = Path("web/index.html").read_text(encoding="utf-8")
        js = Path("web/app.js").read_text(encoding="utf-8")
        self.assertIn("suggestFrontHolesBtn", html)
        self.assertIn("suggestRearHolesBtn", html)
        self.assertIn("suggestFlangedHoles", js)


if __name__ == "__main__":
    unittest.main()
