"""Acceptance tests for the redesigned shared publishing surface."""
from pathlib import Path
import unittest
import importlib.util
import json
import sys
from html import unescape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))

class EditorialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT/'scripts/render_editorial.py'
        spec = importlib.util.spec_from_file_location('render_editorial', path)
        cls.renderer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.renderer)

    def test_home_has_semantic_editorial_shell_and_working_destinations(self):
        html = (ROOT/'index.html').read_text(encoding='utf-8')
        self.assertIn('class="editorial', html)
        self.assertIn('id="main-content"', html)
        self.assertEqual(html.count('<h1'), 1)
        for target in ['/investigations/', '/evidence/', '/analysis/', '/contact/', '/search/', '/learn/']:
            self.assertIn('href="'+target+'"', html)
            self.assertTrue((ROOT/target.strip('/')/'index.html').exists(), target)
        self.assertIn('/assets/css/editorial.css', html)

    def test_learning_entry_is_indexable_and_separate_from_client_app(self):
        page = ROOT/'learn/index.html'
        self.assertTrue(page.is_file())
        html = page.read_text(encoding='utf-8')
        self.assertEqual(html.count('<h1'), 1)
        self.assertIn('rel="canonical"', html)
        self.assertNotIn('DEMO-P-', html)
        sitemap = (ROOT/'sitemap.xml').read_text(encoding='utf-8')
        self.assertIn('https://www.insightgaps.com/learn/', sitemap)
        for hidden in ('/investigations/the-impunity-machine/detailed/',
                       '/investigations/the-impunity-machine/tracker/',
                       '/trust/corrections/', '/trust/methodology/'):
            self.assertNotIn('https://www.insightgaps.com' + hidden, sitemap)

    def test_report_renderer_preserves_chapter_content_without_javascript(self):
        report = json.loads((ROOT/'editorial/reports/blood-routes.json').read_text(encoding='utf-8'))
        html = self.renderer.render_report(report)
        narrative = unescape(html).replace('&#39;', "'")
        for chapter in report['chapters']:
            self.assertIn(f'id="chapter-{chapter["id"]}"', html)
            for paragraph in chapter['paragraphs']:
                self.assertIn(paragraph, narrative)
        self.assertNotIn('display:none', html)
        self.assertIn('chapter-navigation', html)

    def test_report_renderer_keeps_sources_and_corrections_visible(self):
        report = json.loads((ROOT/'editorial/reports/the-lead-belt.json').read_text(encoding='utf-8'))
        html = self.renderer.render_report(report)
        for chapter in report['chapters']:
            for source in chapter['sources']:
                self.assertIn(f'href="{source["url"]}"', html)
        for correction in report['corrections']:
            self.assertIn(correction['text'], html)
        self.assertIn('what this report cannot establish', html.lower())

    def test_public_report_hides_internal_editing_notes_and_shows_reader_caveats(self):
        report = json.loads((ROOT/'editorial/reports/the-impunity-machine.json').read_text(encoding='utf-8'))
        html = self.renderer.render_report(report)
        self.assertNotIn('Open editorial reconciliation', html)
        self.assertNotIn("legacy page", html.lower())
        self.assertIn('Open questions', html)
        self.assertIn('seven independent measurements of the conviction rate', html.lower())
        self.assertNotIn('14,000', html)

    def test_public_report_does_not_render_internal_editorial_audit_notes(self):
        for slug in ('blood-routes','the-impunity-machine','the-lead-belt','the-missing-variable'):
            report=json.loads((ROOT/'editorial/reports'/f'{slug}.json').read_text(encoding='utf-8'))
            html=self.renderer.render_report(report)
            self.assertNotIn('Open editorial reconciliation',html)
        self.assertNotIn('Prior draft conflict',html)
        self.assertNotIn('Measurement count conflict:',html)
        self.assertNotIn('ORACLE',html)

    def test_synthesis_is_noindex_and_labelled(self):
        report = json.loads((ROOT/'editorial/reports/the-missing-variable.json').read_text(encoding='utf-8'))
        html = self.renderer.render_report(report)
        self.assertIn('noindex, nofollow', html)
        self.assertIn('interpretive synthesis', html.lower())
        narrative = "\n".join(p for chapter in report['chapters'] for p in chapter['paragraphs'])
        self.assertNotIn('ORACLE', narrative)
        self.assertNotIn('Nusrat', narrative)

    def test_search_index_uses_only_approved_public_routes(self):
        spec=importlib.util.spec_from_file_location('build_search',ROOT/'scripts/build_search.py')
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        from tempfile import NamedTemporaryFile
        with NamedTemporaryFile(dir=Path.home()/'AppData/Local/hermes/cache/scratch',suffix='.json',delete=False) as f:
            target=Path(f.name)
        self.addCleanup(lambda: target.unlink(missing_ok=True))
        _,records=mod.build(ROOT,target)
        urls={r['url'] for r in records}
        self.assertIn('/investigations/blood-routes/',urls)
        self.assertNotIn('/investigations/the-missing-variable/',urls)
        self.assertFalse(any('property-preservation' in u for u in urls))
        text=target.read_text(encoding='utf-8')
        for forbidden in (
            'cases.json', 'leads.json', 'monthly.json', 'DEMO-P-',
            'BD-INV-002_Master_Evidence_File.xlsx',
            'BD-INV-003_LeadBelt_MasterDataset_v5.csv',
            'PP-ANA-001_PropertyPreservation_MasterDataset.xlsx',
        ):
            self.assertNotIn(forbidden, text)

if __name__ == '__main__':
    unittest.main()
