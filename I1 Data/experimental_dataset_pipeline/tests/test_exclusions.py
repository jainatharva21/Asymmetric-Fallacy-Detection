"""Reuse and final-export regression tests; synthetic fixtures, no paid calls or study drafts."""
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_pipeline import p, fixture, draft_fixture
from test_openai_drafting import api, fixture as api_fixture


class ExclusionTests(unittest.TestCase):
    def setUp(self):
        self.settings, self.registry = p.settings()
        self.catalog = p.exclusion_catalog(self.registry)
        self.asset = json.loads((p.REPO / p.SMOKE_EXCLUSION_PATH).read_text())
        self.http = patch('urllib.request.urlopen', side_effect=AssertionError('No real API calls in exclusion tests'))
        self.http.start()
        self.addCleanup(self.http.stop)

    @contextmanager
    def asset_fixture(self, asset, repin=True):
        registry = copy.deepcopy(self.registry)
        blobs = {(s['commit'], s['path']): p.git_blob(s['commit'], s['path']) for s in registry['pilot_sources']}
        with tempfile.TemporaryDirectory(dir=p.ROOT / '.work') as directory:
            repo = Path(directory)
            target = repo / p.SMOKE_EXCLUSION_PATH
            target.parent.mkdir(parents=True)
            if asset is not None:
                target.write_text(json.dumps(asset))
                if repin:
                    registry['smoke_exclusions']['sha256'] = p.digest(target.read_bytes())
            with patch.object(p, 'REPO', repo), patch.object(p, 'git_blob', side_effect=lambda ref, name: blobs[(ref, name)]):
                yield registry

    def test_catalog_covers_both_pilots_and_all_four_smoke_items(self):
        self.assertEqual((self.catalog['source_records'], self.catalog['unique_texts']), (36, 34))
        smoke = [r for r in self.catalog['records'] if r['source_kind'] == 'smoke']
        self.assertEqual({r['item_id'] for r in smoke}, p.SMOKE_ITEM_IDS)
        self.assertEqual(self.catalog, p.exclusion_catalog(self.registry))

    def test_smoke_exclusion_catalog_does_not_require_ignored_raw_files(self):
        original = Path.read_bytes
        def guarded(path):
            if 'runs' in path.parts:
                raise AssertionError('Portable catalog must not depend on private runtime outputs')
            return original(path)
        with patch.object(Path, 'read_bytes', guarded):
            self.assertEqual(p.exclusion_catalog(self.registry)['sha256'], self.catalog['sha256'])

    def test_unicode_case_and_punctuation_share_a_stable_fingerprint(self):
        self.assertEqual(p.text_fingerprint('ＴＥＳＴＯＮＬＹ Cafe\u0301, WORLD!'),
                         p.text_fingerprint('testonly café world'))

    def test_exact_and_near_reuse_rejected_but_unrelated_tokens_pass(self):
        original = ' '.join('TESTONLYsmoke' + str(i) for i in range(55))
        records = [{'source_kind': 'smoke', **p.text_fingerprint(original)}]
        for text in (original, original.upper() + '!', original + ' TESTONLYextra',
                     original.replace('TESTONLYsmoke12', 'TESTONLYchanged')):
            with self.subTest(text_kind=len(text)), self.assertRaisesRegex(ValueError, 'smoke reuse'):
                p.check_freshness(text, records, .85)
        p.check_freshness(' '.join('TESTONLYunrelated' + str(i) for i in range(55)), records, .85)

    def test_every_pinned_pilot_text_is_rejected_by_the_production_catalog(self):
        for source in self.registry['pilot_sources']:
            for row in p.csv_rows(p.git_blob(source['commit'], source['path'])):
                with self.subTest(source=source['path'], item=row['item_id']), self.assertRaisesRegex(ValueError, 'Pilot reuse'):
                    p.check_freshness(row['text'].upper() + '!', self.catalog['records'], .85)

    def test_missing_pilot_pin_or_smoke_pin_fails_closed(self):
        for key in ('pilot_sources', 'smoke_exclusions'):
            registry = copy.deepcopy(self.registry)
            registry.pop(key)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'required|missing'):
                p.exclusion_catalog(registry)

    def test_missing_manifest_fails_closed(self):
        with self.asset_fixture(None) as registry, self.assertRaisesRegex(ValueError, 'manifest is missing'):
            p.exclusion_catalog(registry)

    def test_changed_manifest_requires_explicit_repin(self):
        asset = copy.deepcopy(self.asset)
        asset['items'][0]['normalized_sha256'] = 'a' * 64
        with self.asset_fixture(asset, repin=False) as registry, self.assertRaisesRegex(ValueError, 'hash changed'):
            p.exclusion_catalog(registry)

    def test_repin_cannot_hide_missing_items_or_invalid_fingerprints(self):
        for change in ('coverage', 'token', 'normalization'):
            asset = copy.deepcopy(self.asset)
            if change == 'coverage': asset['items'].pop()
            elif change == 'token': asset['items'][0]['token_sha256'][0] = 'not-a-hash'
            else: asset['normalization'] = 'TESTONLY-unapproved-normalization'
            with self.subTest(change=change), self.asset_fixture(asset) as registry, self.assertRaises(ValueError):
                p.exclusion_catalog(registry)

    def test_existing_run_without_current_catalog_hash_is_rejected(self):
        for value in (None, '0' * 64):
            with tempfile.TemporaryDirectory(dir=p.ROOT / '.work') as directory:
                run = Path(directory)
                (run / 'run_manifest.json').write_text(json.dumps({'exclusion_catalog_sha256': value}))
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'Run exclusion catalog'):
                    p.load_run(run)

    def test_api_response_validation_rejects_excluded_text(self):
        _, settings, _, request, items = api_fixture()
        text = ' '.join(items[0][k] for k in ('opening', 'reasoning_step', 'conclusion'))
        records = [{'source_kind': 'smoke', **p.text_fingerprint(text)}]
        with self.assertRaisesRegex(ValueError, 'smoke reuse'):
            api.validate_items(request, items, settings, records, set(), {})

    def test_final_456_export_rejects_core_control_and_paraphrase_reuse(self):
        config, _, _, topics, _ = fixture()
        plan = p.build_plan(topics, config, {r['candidate_id']: 'TESTONLY-source' for r in topics})
        for kind in ('core', 'control', 'paraphrase'):
            for source_kind, near in (('pilot', False), ('smoke', False), ('smoke', True)):
                with self.subTest(kind=kind, source=source_kind, near=near):
                    manifest, drafts = draft_fixture(plan, self.registry)
                    index = next(i for i, slot in enumerate(plan) if slot['kind'] == kind)
                    target = drafts[index]
                    records = self.catalog['records'] + [{'source_kind': source_kind, **p.text_fingerprint(target['text'])}]
                    catalog = {**self.catalog, 'records': records, 'sha256': p.digest(p.canonical(records))}
                    manifest['exclusion_catalog_sha256'] = catalog['sha256']
                    if near:
                        target['reasoning_step'] += ' TESTONLYextra.'
                        target['text'] = ' '.join(target[k] for k in ('opening', 'reasoning_step', 'conclusion'))
                        item = manifest['response_item_by_id'][target['item_id']]
                        item['reasoning_step'] = target['reasoning_step']
                        sha = p.digest(p.canonical(item))
                        target['response_sha256'] = manifest['response_hash_by_item'][target['item_id']] = sha
                    with tempfile.TemporaryDirectory(dir=p.ROOT / '.work') as directory:
                        run = Path(directory)
                        p.write_csv(run / 'all_drafts.csv', p.DRAFT_FIELDS, drafts)
                        with patch.object(p, 'exclusion_catalog', return_value=catalog), \
                             patch.object(p, 'load_run', return_value=(run, plan, manifest, config, self.registry)), \
                             self.assertRaisesRegex(ValueError, 'Pilot reuse or smoke reuse'):
                            p.export_review(SimpleNamespace(run=run))
                        self.assertFalse((run / 'review_bundle').exists())


if __name__ == '__main__': unittest.main()
