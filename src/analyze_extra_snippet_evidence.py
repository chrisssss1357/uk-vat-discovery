import csv
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from validation.uk_vat_checksum import validate_uk_vat_checksum

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / 'data' / 'processed'
VAT_PATTERN = re.compile(
    r'(?<![A-Za-z0-9])(?:GB[\s.\-]*)?'
    r'(\d{3}[\s.\-]*\d{4}[\s.\-]*\d{2})(?![A-Za-z0-9])', re.I
)


def read_csv(name):
    with (PROCESSED / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def main():
    # Incarc esantionul si perechile deja cunoscute.
    sample = {r['CompanyNumber']: r for r in read_csv('sample_300_companies_enriched.csv')}
    if len(sample) != 300:
        raise ValueError('Esantionul nu contine 300 de identificatori distincti.')
    known = set()
    for name in ('vat_candidates_v1.csv', 'vat_candidates_v2.csv',
                 'vat_candidates_v2_filtered.csv', 'vat_verification_consolidated_v1.csv',
                 'vat_verification_consolidated_v2.csv'):
        for r in read_csv(name):
            vat = re.sub(r'[^0-9]', '', r['VATCandidate'])
            if len(vat) == 9:
                known.add((r['CompanyNumber'], 'GB' + vat))
    evidence = defaultdict(set)
    counts = Counter()
    errors = []
    # Parcurg numai raspunsurile de productie, fara acces la retea.
    for stage, folder in [('V1', 'brave_responses'), ('V2', 'brave_responses_v2')]:
        directory = ROOT / 'data' / 'raw' / folder
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        for path in sorted(directory.glob('*.json')):
            counts[stage + '_files'] += 1
            try:
                company, attempt = path.stem.split('_', 1)
                if company not in sample:
                    raise ValueError('CompanyNumber absent din esantion')
                data = json.loads(path.read_text(encoding='utf-8-sig'))
                results = data.get('web', {}).get('results', [])
                if not isinstance(results, list):
                    raise ValueError('web.results nu este lista')
                has_snippets = False
                for result in results:
                    snippets = result.get('extra_snippets', [])
                    if not isinstance(snippets, list):
                        raise ValueError('extra_snippets nu este lista')
                    for index, snippet in enumerate(snippets):
                        if not isinstance(snippet, str):
                            raise ValueError('snippet nu este text')
                        has_snippets = True
                        counts['snippets'] += 1
                        text = html.unescape(snippet)
                        for match in VAT_PATTERN.finditer(text):
                            vat = 'GB' + re.sub(r'\D', '', match.group(1))
                            evidence[(company, vat)].add((stage, path.name, str(result.get('url', '')), str(result.get('title', '')), index, text))
                counts[stage + '_with_snippets'] += int(has_snippets)
            except (ValueError, TypeError, AttributeError, OSError) as exc:
                errors.append((str(path), str(exc)))
    # Separ perechile noi de cele cunoscute si pastrez toate dovezile distincte.
    groups = defaultdict(list)
    for pair in sorted(evidence):
        category = ('known' if pair in known else 'new') + ('_checksum_valid' if validate_uk_vat_checksum(pair[1]) else '_checksum_invalid')
        groups[category].append(pair)
    print('=== ANALIZA EXTRA_SNIPPETS ===')
    for key, value in sorted(counts.items()):
        print(f'{key}: {value}')
    for category in ('new_checksum_valid', 'new_checksum_invalid', 'known_checksum_valid', 'known_checksum_invalid'):
        pairs = groups[category]
        print(f'{category}: {len(pairs)} pairs; {len({p[0] for p in pairs})} companies')
    print('Total unique pairs:', len(evidence))
    print('Total distinct evidence:', sum(map(len, evidence.values())))
    print('Errors:', len(errors))
    for error in errors:
        print('ERROR:', *error)
    if errors:
        raise SystemExit('Analiza incompleta; rezolv erorile inainte de interpretare.')
    print('\n=== CANDIDATI NOI CU CHECKSUM VALID ===')
    for company, vat in groups['new_checksum_valid']:
        print(f'\n{company} | {sample[company]["CompanyName"]} | {vat}')
        for stage, filename, url, title, index, snippet in sorted(evidence[(company, vat)]):
            print(f'  {stage} | {filename} | extra_snippets[{index}]\n  URL: {url}\n  TITLE: {title}\n  TEXT: {snippet}')
    # Identific statusul actual al fiecarei perechi, cu prioritate pentru V2.
    statuses = {}
    verified = set()
    for name in ('vat_verification_consolidated_v1.csv', 'vat_verification_consolidated_v2.csv'):
        for row in read_csv(name):
            company = row['CompanyNumber']
            vat = re.sub(r'[^0-9]', '', row['VATCandidate'])
            status = row['VerificationStatus']
            if status == 'verified':
                verified.add(company)
            if len(vat) == 9:
                statuses[(company, 'GB' + vat)] = status
    selected = [p for p in groups['known_checksum_valid'] if p[0] not in verified]
    print('\n=== DOVEZI PENTRU COMPANII FARA VAT CONFIRMAT ===')
    print('Pairs:', len(selected))
    print('Companies:', len({p[0] for p in selected}))
    print('Statuses:', dict(Counter(statuses.get(p, 'not_in_verification') for p in selected)))
    for company, vat in selected:
        print(f'\n{company} | {sample[company]["CompanyName"]} | {vat} | {statuses.get((company, vat), "not_in_verification")}')
        for stage, filename, url, title, index, snippet in sorted(evidence[(company, vat)]):
            print(f'  {stage} | {filename} | extra_snippets[{index}]\n  URL: {url}\n  TITLE: {title}\n  TEXT: {snippet}')
    print('\nAPI requests: 0; CSV changes: 0')


if __name__ == '__main__':
    main()