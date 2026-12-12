import copy,json,pathlib,unittest
from check_shadow import validate,suspicious,marker
class ShadowTests(unittest.TestCase):
    def setUp(self): self.p=json.loads(pathlib.Path("security/duathex-v2/policy.json").read_text())
    def reject(self,fn):
        p=copy.deepcopy(self.p); fn(p)
        with self.assertRaises(ValueError): validate(p,self.p["project"])
    def test_valid(self): validate(self.p,self.p["project"])
    def test_project(self): self.reject(lambda p:p.update(project="other"))
    def test_mode(self): self.reject(lambda p:p.update(mode="enforced"))
    def test_release(self): self.reject(lambda p:p.update(release_authorized=True))
    def test_evidence(self): self.reject(lambda p:p.update(evidence_status="verified"))
    def test_missing(self): self.reject(lambda p:p["layers"].pop("data_rules"))
    def test_empty(self): self.reject(lambda p:p["layers"].update(login_rules=[]))
    def test_blank(self): self.reject(lambda p:p["layers"].update(security_rules=[" "]))
    def test_threat(self): self.reject(lambda p:p["layers"]["threat_map"][0].update(status="confirmed"))
    def test_filenames(self):
        for p in [".env","nested/.env.local","x.key","id_ed25519","x.pfx"]: self.assertTrue(suspicious(p))
        for p in [".env.example","README.md","public.pem"]: self.assertFalse(suspicious(p))
    def test_key_marker(self):
        # Synthetic, deliberately not a valid key; construct in pieces to avoid self-detection.
        self.assertTrue(marker(b"-----BEGIN "+b"PRIVATE KEY-----\n"+b"A"*32))
    def test_public_marker(self): self.assertFalse(marker(b"-----BEGIN PUBLIC KEY-----\n"+b"A"*32))
    def test_documentation_marker(self): self.assertFalse(marker(b"-----BEGIN "+b"PRIVATE KEY-----\nExample only"))
if __name__=="__main__": unittest.main()
