import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))
import extract_vat_candidates_v2 as v2


class TestV2(unittest.TestCase):
    def run_fixture(self, results, existing=False):
        # Izolez toate caile de intrare si iesire.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            q = dict(CompanyNumber='02978741', CompanyName='Example', SearchQuery='test', Strategy='name', Postcode='')
            a = dict(q, AttemptID='1', Status='success')
            for name, row in [('q.csv', q), ('a.csv', a)]:
                with (root / name).open('w', newline='', encoding='utf-8') as f:
                    w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader(); w.writerow(row)
            (root / '02978741_1.json').write_text(json.dumps({'web': {'results': results}}))
            out = root / 'out.csv'
            if existing:
                out.write_text('protected')
            with patch.multiple(v2, QUERIES_PATH=root/'q.csv', ATTEMPTS_PATH=root/'a.csv', RESPONSE_DIR=root, OUTPUT_PATH=out, REPORT_PATH=root/'report.json'), redirect_stdout(StringIO()):
                if existing:
                    with self.assertRaises(FileExistsError): v2.main()
                    self.assertEqual(out.read_text(), 'protected')
                    return []
                v2.main()
            return v2.read_csv(out)

    def test_formats(self):
        for t in ['GB638026737','638026737','GB638 026 737','GB638-026-737','GB638-0267-37']:
            with self.subTest(t=t): self.assertEqual(set(v2.extract_vats(t)), {'GB638026737'})

    def test_lengths(self):
        for t in ['12345678','1234567890','02978741']:
            self.assertEqual(v2.extract_vats(t), {})

    def test_snippet_only(self):
        r, = self.run_fixture([{'extra_snippets':['VAT GB638026737']}])
        self.assertEqual(r['FoundIn'], 'extra_snippets[0]')
        self.assertIn('VAT GB638026737', r['SourceDescription'])

    def test_missing_empty(self):
        for r in [{}, {'extra_snippets':[]}]: self.assertEqual(self.run_fixture([r]), [])

    def test_invalid(self):
        for s in ['bad', None, [42]]:
            with self.assertRaises(ValueError): self.run_fixture([{'extra_snippets':s}])

    def test_multiple_and_dedup(self):
        rows = self.run_fixture([{'title':'GB638026737','description':'GB638026737','url':'https://example.org/VATNumber/GB638026737','extra_snippets':['GB638026737','GB987654321']}])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['FoundIn'], 'title|description|url|extra_snippets[0]')

    def test_cross_field(self):
        r, = self.run_fixture([{'description':'Company Number: 02978741','extra_snippets':['GB638026737']}])
        self.assertEqual(r['AssociationStatus'], 'requires_review')

    def test_local_identity(self):
        for n, expected in [('02978741','company_number_match'),('12345678','identity_mismatch_candidate')]:
            r, = self.run_fixture([{'extra_snippets':[f'VAT GB638026737; Company Number: {n}']}])
            self.assertEqual(r['AssociationStatus'], expected)

    def test_conflicting_numbers(self):
        r, = self.run_fixture([{'description':'VAT GB638026737; Company Number: 02978741','extra_snippets':['Company Number: 12345678']}])
        self.assertEqual(r['AssociationStatus'], 'requires_review')

    def test_multiple_vats_one_number(self):
        rows = self.run_fixture([{'description':'GB638026737 and GB987654321; Company Number: 02978741'}])
        self.assertEqual({r['AssociationStatus'] for r in rows}, {'requires_review'})

    def test_duplicate_results(self):
        rows = self.run_fixture([{'url':'https://example.org','title':'GB638026737'}, {'url':'https://example.org','extra_snippets':['GB638026737 additional evidence']}])
        self.assertEqual(len(rows), 1)
        self.assertIn('additional evidence', rows[0]['SourceDescription'])

    def test_protection(self):
        self.run_fixture([], existing=True)

if __name__ == '__main__':
    unittest.main()