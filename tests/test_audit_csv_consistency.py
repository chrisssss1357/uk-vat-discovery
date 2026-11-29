import csv
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))
import audit_csv_consistency as a

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name)
        self.sample={'CompanyNumber':'00000001','CompanyName':'TEST LTD'}
        self.row=dict.fromkeys(a.DECISION_FIELDS,'')
        self.row.update(self.sample, VATCandidate='GB424154087', HMRCValidity='valid', CompanyIdentityStatus='confirmed', VerificationStatus='verified', ChecksumStatus='valid', HMRCReturnedName='TEST LTD', EvidenceReference='test')
        for n in a.NAMES[:3]: self.write(n,list(self.sample),[self.sample])
        self.write(a.NAMES[3],sorted(a.RAW_FIELDS),[])
        self.write(a.NAMES[4],sorted(a.FILTER_FIELDS),[])
        self.version('v1',[self.row]); self.version('v2',[self.row])
    def write(self,n,fields,rows):
        with (self.p/n).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    def version(self,v,rows):
        for role in a.ROLES:
            self.write(f'vat_{role}_{v}.csv',sorted(a.DECISION_FIELDS),[r for r in rows if role!='hmrc_verifications' or r['HMRCValidity'] in a.CHECKED])
    def run_audit(self): return a.audit(self.p,1)
    def test_clean_and_dedup(self):
        e,w,_,m=self.run_audit(); self.assertEqual(e,[]); self.assertEqual(w,[]); self.assertEqual(m['verified_companies'],1); self.assertEqual(m['unique_verified_pairs'],1); self.assertEqual(m['hmrc_checked_pairs'],1)
    def test_missing_file(self):
        (self.p/a.NAMES[0]).unlink(); self.assertTrue(self.run_audit()[0])
    def test_duplicate(self):
        self.version('v1',[self.row,self.row]); self.assertTrue(self.run_audit()[0])
    def test_queue_difference(self):
        self.write('vat_verification_queue_v1.csv',sorted(a.DECISION_FIELDS),[]); self.assertTrue(self.run_audit()[0])
    def test_checksum(self):
        self.assertTrue(a.checksum('GB424154087')); self.assertFalse(a.checksum('GB424154088')); self.version('v1',[dict(self.row,ChecksumStatus='invalid')]); self.assertTrue(self.run_audit()[0])
    def test_offline_rejection(self):
        r=dict(self.row,HMRCValidity='not_checked',CompanyIdentityStatus='not_checked',VerificationStatus='rejected'); self.version('v1',[r]); self.version('v2',[r]); e,w,_,m=self.run_audit(); self.assertFalse(e); self.assertEqual(m['offline_rejected_pairs'],1); self.assertEqual(m['hmrc_checked_pairs'],0)
    def test_not_found(self):
        r=dict(self.row,VATCandidate='',HMRCValidity='not_checked',CompanyIdentityStatus='not_applicable',VerificationStatus='not_found',ChecksumStatus=''); self.version('v1',[r]); self.version('v2',[r]); e,w,_,m=self.run_audit(); self.assertFalse(e); self.assertEqual(m['unique_candidate_pairs'],0)
    def test_invalid_verified(self):
        self.version('v1',[dict(self.row,HMRCValidity='invalid')]); self.assertTrue(self.run_audit()[0])
    def test_not_found_verified_warning(self):
        r=dict(self.row,VATCandidate='',HMRCValidity='not_checked',CompanyIdentityStatus='not_applicable',VerificationStatus='not_found',ChecksumStatus=''); self.version('v1',[r]); self.assertTrue(any('Verified and not_found' in w for w in self.run_audit()[1]))
    def test_read_only(self):
        before={p.name:p.read_bytes() for p in self.p.iterdir()}; self.run_audit(); self.assertEqual(before,{p.name:p.read_bytes() for p in self.p.iterdir()})
    def test_global_verified_details(self):
        # Verific deduplicarea aceleiasi asocieri din V1 si V2.
        errors, warnings, _, metrics = self.run_audit()

        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

        details = metrics['verified_details']

        self.assertEqual(len(details), 1)
        self.assertEqual(details[0]['CompanyNumber'], '00000001')
        self.assertEqual(details[0]['CompanyName'], 'TEST LTD')
        self.assertEqual(details[0]['VATCandidate'], 'GB424154087')
        self.assertEqual(details[0]['Versions'], ['V1', 'V2'])

    def test_verified_only_v2(self):
        # Verific identificarea confirmarilor exclusive versiunii V2.
        self.version('v1', [])

        errors, _, _, metrics = self.run_audit()

        self.assertEqual(errors, [])
        self.assertEqual(metrics['verified_only_v1'], 0)
        self.assertEqual(metrics['verified_only_v2'], 1)
        self.assertEqual(metrics['common_verified_pairs'], 0)
        self.assertEqual(
            metrics['verified_details'][0]['Versions'],
            ['V2']
        )

    def test_verified_only_v1(self):
        # Verific identificarea confirmarilor exclusive versiunii V1.
        self.version('v2', [])

        errors, _, _, metrics = self.run_audit()

        self.assertEqual(errors, [])
        self.assertEqual(metrics['verified_only_v1'], 1)
        self.assertEqual(metrics['verified_only_v2'], 0)
        self.assertEqual(metrics['common_verified_pairs'], 0)

    def test_invalid_identity_excluded_from_verified_details(self):
        # Exclud asocierile cu identitate neconfirmata.
        row = dict(
            self.row,
            CompanyIdentityStatus='identity_mismatch'
        )

        self.version('v1', [row])
        self.version('v2', [row])

        errors, _, _, metrics = self.run_audit()

        self.assertTrue(errors)
        self.assertEqual(metrics['verified_details'], [])
        self.assertEqual(metrics['verified_companies'], 0)

    def test_discovery_stages(self):
        # Retin etapele de descoperire din ambele versiuni.
        self.version(
            'v1',
            [dict(self.row, DiscoveryStage='stage_v1')]
        )

        self.version(
            'v2',
            [dict(self.row, DiscoveryStage='stage_v2')]
        )

        errors, _, _, metrics = self.run_audit()

        self.assertEqual(errors, [])

        self.assertEqual(
            metrics['v1_discovery_stages'],
            {'stage_v1': 1}
        )

        self.assertEqual(
            metrics['v2_discovery_stages'],
            {'stage_v2': 1}
        )

        self.assertEqual(
            metrics['verified_details'][0]['DiscoveryStages'],
            ['stage_v1', 'stage_v2']
        )

    def test_not_found_excluded_from_verified_details(self):
        # Verific ca absenta unui candidat nu produce o confirmare.
        row = dict(
            self.row,
            VATCandidate='',
            HMRCValidity='not_checked',
            CompanyIdentityStatus='not_applicable',
            VerificationStatus='not_found',
            ChecksumStatus=''
        )

        self.version('v1', [row])
        self.version('v2', [row])

        errors, _, _, metrics = self.run_audit()

        self.assertEqual(errors, [])
        self.assertEqual(metrics['verified_details'], [])
        self.assertEqual(metrics['verified_companies'], 0)

if __name__=='__main__': unittest.main()