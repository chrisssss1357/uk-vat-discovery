import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

P = Path(__file__).resolve().parent.parent / 'data' / 'processed'
VERSIONS = ('v1', 'v2')
ROLES = ('verification_queue', 'verification_consolidated', 'hmrc_verifications')
NAMES = ['sample_300_companies.csv', 'sample_300_companies_enriched.csv',
         'vat_candidates_v1.csv', 'vat_candidates_v2.csv', 'vat_candidates_v2_filtered.csv'] + [
             f'vat_{role}_{v}.csv' for v in VERSIONS for role in ROLES]
CHECKED = {'valid', 'invalid'}
UNCHECKED = {'', 'not_checked'}
DECISION_FIELDS = set('CompanyNumber CompanyName VATCandidate HMRCValidity HMRCReturnedName CompanyIdentityStatus VerificationStatus VerificationMethod VerificationDate EvidenceReference ReviewNotes DiscoveryStage ChecksumStatus Postcode'.split())
RAW_FIELDS = set('CompanyNumber VATCandidate AttemptID SourceURL CompanyNumberMatch'.split())
FILTER_FIELDS = set('CompanyNumber VATCandidate ChecksumStatus AssociationStatus EvidenceCount MatchingEvidenceCount MismatchingEvidenceCount UnknownEvidenceCount DistinctURLCount'.split())


def key(row):
    return row['CompanyNumber'], row['VATCandidate']


def checksum(vat):
    # Recalculez checksum-ul independent de valoarea declarata.
    if not re.fullmatch(r'GB[0-9]{9}', vat):
        return False
    total = sum(int(d) * w for d, w in zip(vat[2:9], range(8, 1, -1)))
    return int(vat[-2:]) in ((-total) % 97, (-total - 55) % 97)


def status_ok(r):
    s, h, i = (r[x] for x in ('VerificationStatus', 'HMRCValidity', 'CompanyIdentityStatus'))
    unresolved = {'', 'not_checked', 'not_confirmed', 'ambiguous', 'identity_review_required'}
    if s == 'verified': return h == 'valid' and i == 'confirmed'
    if s == 'identity_mismatch': return h == 'valid' and i == 'identity_mismatch'
    if s == 'rejected': return (h == 'invalid' and i == 'not_applicable') or (h in UNCHECKED and i in unresolved | {'not_applicable', 'identity_mismatch'})
    if s == 'requires_review': return h in UNCHECKED | {'valid'} and i in unresolved
    if s in {'not_found', 'not_checked'}: return h in UNCHECKED and i in {'', 'not_checked', 'not_applicable'}
    return False


def audit(path=P, sample_size=300):
    # Colectez erorile fara sa modific fisierele.
    errors, warnings, info = [], [], []
    metrics = {}
    def check(ok, msg):
        if not ok: errors.append(msg)
    def warn(ok, msg):
        if not ok: warnings.append(msg)
    data = {}
    check(set(NAMES) == {p.name for p in path.glob('*.csv')}, 'Unexpected or missing active CSVs')
    for n in NAMES:
        required = DECISION_FIELDS if n.startswith(('vat_verification_', 'vat_hmrc_')) else RAW_FIELDS if n == NAMES[3] else FILTER_FIELDS if n == NAMES[4] else {'CompanyNumber', 'CompanyName'}
        try:
            with (path / n).open(encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f, strict=True)
                fields = reader.fieldnames or []
                rows = list(reader)
            if not required <= set(fields) or len(fields) != len(set(fields)) or any(not x for x in fields):
                errors.append(f'{n}: missing or duplicate columns: {sorted(required-set(fields))}')
                continue
            if any(None in r or None in r.values() for r in rows):
                errors.append(f'{n}: malformed rows')
                continue
            data[n] = (fields, rows)
        except (OSError, UnicodeError, csv.Error) as exc:
            errors.append(f'{n}: {exc}')
    if len(data) != len(NAMES):
        return errors, warnings, info, metrics
    metrics['rows'] = {n: len(rows) for n, (_, rows) in data.items()}
    sample = {r['CompanyNumber']: r for r in data[NAMES[0]][1]}
    enriched = {r['CompanyNumber']: r for r in data[NAMES[1]][1]}
    check(len(sample) == len(enriched) == len(data[NAMES[0]][1]) == len(data[NAMES[1]][1]) == sample_size and sample.keys() == enriched.keys() and '' not in sample, 'Sample inconsistency')
    for n, (_, rows) in data.items():
        for r in rows:
            c = r['CompanyNumber']
            check(c in sample, f'{n}: outside sample {c}')
            if c in sample:
                for field, sf in [('CompanyName','CompanyName'), ('Postcode','RegAddress.PostCode'), ('RegAddress.PostCode','RegAddress.PostCode')]:
                    if r.get(field) and sample[c].get(sf):
                        warn(r[field].strip().upper() == sample[c][sf].strip().upper(), f'{n}: {c} {field} differs from sample')
    raw = defaultdict(list)
    evidence = set()
    for r in data[NAMES[3]][1]:
        k = key(r); raw[k].append(r)
        e = (k, r['AttemptID'], r['SourceURL'])
        check(e not in evidence, f'V2 duplicate evidence {e}')
        evidence.add(e)
    filtered = set()
    for r in data[NAMES[4]][1]:
        k = key(r)
        check(k not in filtered and k in raw, f'Filtered V2 inconsistent {k}')
        filtered.add(k)
        check(r['ChecksumStatus'] == ('valid' if checksum(k[1]) else 'invalid'), f'Filtered checksum conflict {k}')
        try:
            total, match, mismatch, unknown, urls = [int(r[x]) for x in ('EvidenceCount','MatchingEvidenceCount','MismatchingEvidenceCount','UnknownEvidenceCount','DistinctURLCount')]
            counts = Counter(x['CompanyNumberMatch'] for x in raw[k])
            check(total > 0 and min(match,mismatch,unknown,urls)>=0 and total==match+mismatch+unknown and total<=len(raw[k]) and urls<=total and all(n<=counts[s] for s,n in [('match',match),('mismatch',mismatch),('unknown',unknown)]), f'Filtered evidence counts {k}')
            expected = 'conflicting_evidence' if match and mismatch else 'company_number_match' if match else 'company_number_mismatch' if mismatch else 'requires_review'
            check(r['AssociationStatus']==expected, f'Filtered association conflict {k}')
        except ValueError:
            errors.append(f'Filtered nonnumeric evidence counts {k}')
    allrows, byvat, company_status, verified = defaultdict(list), defaultdict(list), defaultdict(set), defaultdict(set)
    version_pairs = {}
    verified_details = {}
    for v in VERSIONS:
        f, rows = data[f'vat_verification_consolidated_{v}.csv']
        d = {key(r):r for r in rows}
        check(len(d)==len(rows), f'{v}: duplicate consolidated keys')
        metrics[v+'_statuses'] = dict(Counter(r['VerificationStatus'] for r in rows))
        metrics[v + '_discovery_stages'] = dict(
            Counter(
                r['DiscoveryStage'] or 'unspecified'
                for r in rows
            )
        )
        version_pairs[v] = set()
        for role in ('verification_queue','hmrc_verifications'):
            g, rr = data[f'vat_{role}_{v}.csv']
            expected = {k:r for k,r in d.items() if role=='verification_queue' or r['HMRCValidity'] in CHECKED}
            check(f==g and len(rr)==len(expected) and {key(r):r for r in rr}==expected, f'{v}: {role} differs')
        for k,r in d.items():
            c, vat = k; s=r['VerificationStatus']; h=r['HMRCValidity']
            allrows[k].append(r); company_status[c].add(s)
            check(status_ok(r), f'{v}: incompatible statuses {k}')
            check(not vat if s=='not_found' else bool(re.fullmatch(r'GB[0-9]{9}',vat)), f'{v}: VAT format/status {k}')
            declared=r['ChecksumStatus']
            if vat and declared in CHECKED:
                check(declared==('valid' if checksum(vat) else 'invalid'), f'{v}: checksum conflict {k}')
            elif declared not in UNCHECKED | CHECKED:
                warnings.append(f'{v}: unknown checksum label {k}: {declared}')
            if h in CHECKED:
                byvat[vat].append(r)
                warn(bool(r['EvidenceReference'] or r['ReviewNotes']), f'{v}: missing HMRC evidence {k}')
                if h=='valid': warn(bool(r['HMRCReturnedName']), f'{v}: missing HMRC name {k}')
            if s=='rejected' and h in UNCHECKED:
                warn(bool(r['ReviewNotes'] or r['EvidenceReference']), f'{v}: undocumented offline rejection {k}')
            # Retin numai asocierile confirmate prin HMRC si identitate.
            if s == 'verified' and h == 'valid' and r['CompanyIdentityStatus'] == 'confirmed':
                verified[c].add(vat)
                version_pairs[v].add(k)

                if k not in verified_details:
                    verified_details[k] = {
                        'CompanyNumber': c,
                        'CompanyName': sample.get(c, {}).get(
                            'CompanyName', r['CompanyName']
                        ),
                        'VATCandidate': vat,
                        'Versions': set(),
                        'DiscoveryStages': set(),
                    }

                verified_details[k]['Versions'].add(v.upper())

                verified_details[k]['DiscoveryStages'].add(
                    r['DiscoveryStage'] or 'unspecified'
                )
    # Semnalez conflictele fara sa aleg automat o decizie.
    for k, rr in allrows.items():
        if len({r['HMRCValidity'] for r in rr if r['HMRCValidity'] in CHECKED})>1:
            errors.append(f'Conflicting HMRC results for pair {k}')
        if len({r['VerificationStatus'] for r in rr})>1:
            warnings.append(f'Cross-version status difference {k}')
    for vat, rr in byvat.items():
        if len({r['HMRCValidity'] for r in rr})>1:
            warnings.append(f'Conflicting HMRC results for VAT {vat}: {sorted({(r["VerificationDate"],r["HMRCValidity"]) for r in rr})}')
    owners=defaultdict(set)
    for c, vats in verified.items():
        warn(len(vats)==1, f'Multiple verified VATs {c}')
        for vat in vats: owners[vat].add(c)
        warn('not_found' not in company_status[c], f'Verified and not_found {c}')
    for vat, cs in owners.items(): warn(len(cs)==1, f'Shared verified VAT {vat}: {sorted(cs)}')
    check(set(company_status)==set(sample), 'Missing verification coverage')
    a,b=version_pairs['v1'],version_pairs['v2']
    metrics.update(sample_size=len(sample), represented_companies=len(company_status), unique_candidate_pairs=sum(bool(k[1]) for k in allrows), distinct_vats=len({k[1] for k in allrows if k[1]}), hmrc_checked_pairs=sum(any(r['HMRCValidity'] in CHECKED for r in rr) for rr in allrows.values()), offline_rejected_pairs=sum(any(r['VerificationStatus']=='rejected' and r['HMRCValidity'] in UNCHECKED for r in rr) for rr in allrows.values()), verified_pairs_v1=len(a), verified_pairs_v2=len(b), common_verified_pairs=len(a&b), unique_verified_pairs=len(a|b), verified_companies=len(verified), companies_with_unresolved_candidates=sum(bool(s & {'requires_review','not_checked'}) for s in company_status.values()), confirmed_discovery_rate_pct=round(100*len(verified)/len(sample),2) if sample else 0)
    # Calculez diferentele dintre rezultatele confirmate in cele doua versiuni.
    metrics['verified_only_v1'] = len(a - b)
    metrics['verified_only_v2'] = len(b - a)
    # Retin companiile pentru care am mai multe numere VAT confirmate.
    metrics['multiple_verified_vats'] = {
        company: sorted(vats)
        for company, vats in sorted(verified.items())
        if len(vats) > 1
    }
    # Retin numerele VAT confirmate pentru mai multe companii.
    metrics['shared_verified_vats'] = {
        vat: sorted(companies)
        for vat, companies in sorted(owners.items())
        if len(companies) > 1
    }
    # Construiesc lista globala deduplicata exclusiv in memorie.
    metrics['verified_details'] = [
        {
            'CompanyNumber': details['CompanyNumber'],
            'CompanyName': details['CompanyName'],
            'VATCandidate': details['VATCandidate'],
            'Versions': sorted(details['Versions']),
            'DiscoveryStages': sorted(details['DiscoveryStages']),
        }
        for _, details in sorted(verified_details.items())
    ]
    info.append('Historical extraction retained; no replay synchronization.')
    info.append('Coverage means representation, not exhaustive investigation.')
    return errors,warnings,info,metrics


def main():
    # Execut auditul structural, semantic si global.
    errors, warnings, info, metrics = audit()

    print("=== GLOBAL VAT AUDIT ===")

    # Afisez numarul de inregistrari din fisierele active.
    print("\n=== ACTIVE CSV FILES ===")

    for filename, count in metrics.get('rows', {}).items():
        print(f"{filename}: {count}")

    # Afisez distributia statusurilor si etapelor de descoperire.
    for version in VERSIONS:
        print(f"\n=== RESULTS {version.upper()} ===")

        print(
            "Verification statuses:",
            metrics.get(f'{version}_statuses', {})
        )

        print(
            "Discovery stages:",
            metrics.get(f'{version}_discovery_stages', {})
        )

    # Afisez lista globala a asocierilor confirmate.
    print("\n=== VERIFIED COMPANY-VAT PAIRS ===")

    details = metrics.get('verified_details', [])

    for index, row in enumerate(details, start=1):
        versions = ", ".join(row['Versions'])
        stages = ", ".join(row['DiscoveryStages'])

        print(
            f"{index:03d} | "
            f"{row['CompanyNumber']} | "
            f"{row['CompanyName']} | "
            f"{row['VATCandidate']} | "
            f"{versions} | "
            f"{stages}"
        )

    # Afisez indicatorii globali fara sa repet datele detaliate.
    print("\n=== GLOBAL METRICS ===")

    excluded = {
        'rows',
        'v1_statuses',
        'v2_statuses',
        'v1_discovery_stages',
        'v2_discovery_stages',
        'verified_details',
        'multiple_verified_vats',
        'shared_verified_vats',
    }

    for name, value in metrics.items():
        if name not in excluded:
            print(f"{name}: {value}")

    # Afisez companiile cu mai multe numere VAT confirmate.
    print("\n=== MULTIPLE VERIFIED VATS ===")

    multiple = metrics.get('multiple_verified_vats', {})

    if multiple:
        for company, vats in multiple.items():
            print(company, ", ".join(vats))
    else:
        print("None" if 'multiple_verified_vats' in metrics else "Unavailable")

    # Afisez numerele VAT confirmate pentru mai multe companii.
    print("\n=== SHARED VERIFIED VATS ===")

    shared = metrics.get('shared_verified_vats', {})

    if shared:
        for vat, companies in shared.items():
            print(vat, ", ".join(companies))
    else:
        print("None" if 'shared_verified_vats' in metrics else "Unavailable")

    # Afisez toate problemele identificate de audit.
    print("\n=== FINAL AUDIT SUMMARY ===")

    for label, items in (
        ('Errors', errors),
        ('Warnings', warnings),
        ('Info', info),
    ):
        print(f"{label}: {len(items)}")

        for item in items:
            print(item)

    if errors:
        print("Audit result: FAIL")
        print("Discovery metrics are provisional.")
    elif warnings:
        print("Audit result: PASS WITH WARNINGS")
    else:
        print("Audit result: PASS")

    print("Brave API requests: 0")
    print("HTTP requests: 0")
    print("CSV files modified: 0")
    print("Additional CSV files generated: 0")

    # Returnez un cod diferit de zero daca identific erori.
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())