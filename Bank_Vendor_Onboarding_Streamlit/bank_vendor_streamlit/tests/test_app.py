"""Runtime smoke tests; run after installing requirements."""
import unittest
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest=None

@unittest.skipIf(AppTest is None,'Streamlit not installed')
class AppSmokeTest(unittest.TestCase):
    def test_all_pages_and_controls(self):
        app=AppTest.from_file('app.py',default_timeout=30).run()
        self.assertEqual(len(app.exception),0)
        for page in ['Performance Simulation','Risk & Compliance','Cost Analysis','Scenarios','Weighted Scorecard','Model Assumptions','Vendor Assessment']:
            app.radio(key='page').set_value(page).run()
            self.assertEqual(len(app.exception),0,page)
        app.selectbox(key='complexity').set_value('Simple').run()
        self.assertEqual(len(app.exception),0)
        app.radio(key='page').set_value('Weighted Scorecard').run()
        app.slider(key='w_compliance').set_value(50).run()
        self.assertEqual(len(app.exception),0)
        app.radio(key='page').set_value('Vendor Assessment').run()
        app.radio(key='page').set_value('Weighted Scorecard').run()
        self.assertEqual(app.slider(key='w_compliance').value,50)
