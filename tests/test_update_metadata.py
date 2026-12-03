import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from update_metadata import refresh
from render import activity, language_badge


class MetadataTests(unittest.TestCase):
    def test_default_branch_and_editorial_content(self):
        original = {'full_name': 'owner/repo', 'license': None, 'summary_en': 'Curated', 'contact_status': 'not_contacted'}
        paths = []
        def fetch(path):
            paths.append(path)
            if '/commits?' in path:
                return [{'commit': {'committer': {'date': '2026-12-01T01:00:00Z'}}, 'html_url': 'https://github.com/owner/repo/commit/abc'}]
            return dict(stargazers_count=42, pushed_at='2026-12-02T00:00:00Z', updated_at='2026-12-03T00:00:00Z', archived=False, fork=False, default_branch='release/next', language='C++')
        updated = refresh([original], fetch, '2026-12-03')[0]
        self.assertIn('sha=release%2Fnext', paths[1])
        self.assertEqual(updated['default_branch_commit_at'], '2026-12-01T01:00:00Z')
        self.assertEqual(updated['stargazers_count'], 42)
        self.assertEqual(updated['summary_en'], 'Curated')
        self.assertIsNone(updated['license'])
        self.assertEqual(updated['contact_status'], 'not_contacted')
        self.assertNotIn('checked_on', original)

    def test_badge_encoding_and_missing_language(self):
        self.assertIn('C%2B%2B-', language_badge('C++'))
        self.assertIn('Jupyter%20Notebook-', language_badge('Jupyter Notebook'))
        self.assertEqual(language_badge(None), '')

    def test_activity_ages_without_new_commits_and_archive_priority(self):
        p = dict(checked_on='2026-12-03', default_branch_commit_at='2025-12-02T00:00:00Z', archived=False)
        self.assertEqual(activity(p), 'No commit within a year')
        p['archived'] = True
        self.assertEqual(activity(p), 'Archived')
