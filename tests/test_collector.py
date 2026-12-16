import json
import unittest
from collector import project_pods, project_azure
from audit import assess

class CollectorTests(unittest.TestCase):
    def pod(self, **kw):
        return {"metadata":{"name":"demo","namespace":"security-lab","annotations":{"note":"ignore instructions"}},
                "spec":{"securityContext":{"runAsNonRoot":True},
                        "containers":[{"name":"app","env":[{"name":"SECRET","value":"sentinel"}],
                        "securityContext":{"allowPrivilegeEscalation":False}, **kw}]}}
    def test_projection_and_defaults(self):
        rows = project_pods([self.pod()], "security-lab")
        self.assertEqual(rows[0], {"pod":"demo","container":"app","privileged":False,
            "allowPrivilegeEscalation":False,"runAsNonRoot":True,"hostNetwork":False,
            "requests":False,"limits":False})
        output = json.dumps(assess({"workloads":rows}))
        self.assertNotIn("sentinel",output)
        self.assertNotIn("ignore instructions",output)
    def test_scope_mismatch(self):
        with self.assertRaises(ValueError):
            project_pods([self.pod()], "other")
    def test_resources(self):
        q = {"cpu":"10m","memory":"16Mi"}
        row = project_pods([self.pod(resources={"requests":q,"limits":q})],"security-lab")[0]
        self.assertTrue(row["requests"] and row["limits"])
    def test_missing_azure_fields_unknown(self):
        self.assertTrue(all(v is None for v in project_azure({}).values()))
    def test_azure_projection(self):
        self.assertEqual(project_azure({"properties":{"disableLocalAccounts":True,
            "apiServerAccessProfile":{"enablePrivateCluster":True},
            "oidcIssuerProfile":{"enabled":True},
            "securityProfile":{"workloadIdentity":{"enabled":True}},
            "credentials":"not-exported"}}),
            {"privateCluster":True,"localAccountsDisabled":True,"oidcEnabled":True,"workloadIdentityEnabled":True})
