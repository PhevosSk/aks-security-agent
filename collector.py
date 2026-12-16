"""Read-only, namespace-scoped Pod inventory and optional offline ARM projection."""
import argparse
import json
import re
import ssl
import urllib.parse
import urllib.request
from pathlib import Path
from audit import assess

SA = Path("/var/run/secrets/kubernetes.io/serviceaccount")
DNS = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$")

def name(value):
    if not isinstance(value, str) or not DNS.fullmatch(value):
        raise ValueError("invalid Kubernetes name")
    return value

def bool_or_none(value):
    return value if type(value) is bool else None

def required_resources(container, kind):
    values = container.get("resources", {}).get(kind, {})
    return all(isinstance(values.get(k), (str, int)) and str(values[k]) not in ("", "0", "0m", "0Mi")
               for k in ("cpu", "memory"))

def project_pods(pods, namespace):
    rows = []
    for pod in pods:
        meta, spec = pod["metadata"], pod["spec"]
        if meta.get("namespace") != namespace:
            raise ValueError("unexpected namespace")
        if spec.get("os", {}).get("name") == "windows":
            continue
        pod_name = name(meta["name"])
        inherited = spec.get("securityContext") or {}
        for container in spec.get("containers", []) + spec.get("initContainers", []):
            ctx = container.get("securityContext") or {}
            privileged = bool_or_none(ctx.get("privileged", False))
            escalation = bool_or_none(ctx.get("allowPrivilegeEscalation", True))
            if privileged is True:
                escalation = True
            rows.append({"pod": pod_name, "container": name(container["name"]),
                         "privileged": privileged,
                         "allowPrivilegeEscalation": escalation,
                         "runAsNonRoot": bool_or_none(ctx.get("runAsNonRoot", inherited.get("runAsNonRoot", False))),
                         "hostNetwork": bool_or_none(spec.get("hostNetwork", False)),
                         "requests": required_resources(container, "requests"),
                         "limits": required_resources(container, "limits")})
    return rows

def project_azure(data):
    props = data.get("properties", data)
    return {
        "privateCluster": bool_or_none((props.get("apiServerAccessProfile") or {}).get("enablePrivateCluster")),
        "localAccountsDisabled": bool_or_none(props.get("disableLocalAccounts")),
        "oidcEnabled": bool_or_none((props.get("oidcIssuerProfile") or {}).get("enabled")),
        "workloadIdentityEnabled": bool_or_none(((props.get("securityProfile") or {}).get("workloadIdentity") or {}).get("enabled")),
    }

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def list_pods(namespace):
    """Fixed in-cluster HTTPS endpoint. No arbitrary API paths or write verbs."""
    name(namespace)
    token = (SA / "token").read_text().strip()
    if not token:
        raise ValueError("missing service account token")
    context = ssl.create_default_context(cafile=str(SA / "ca.crt"))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=context), NoRedirect())
    base = "https://kubernetes.default.svc/api/v1/namespaces/" + namespace + "/pods"
    pods, cursor, seen = [], "", set()
    for _ in range(20):
        query = urllib.parse.urlencode({"limit": 100, **({"continue": cursor} if cursor else {})})
        req = urllib.request.Request(base + "?" + query,
              headers={"Authorization": "Bearer " + token, "Accept": "application/json"}, method="GET")
        with opener.open(req, timeout=15) as result:
            raw = result.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024:
            raise ValueError("API page exceeds limit")
        page = json.loads(raw)
        pods.extend(page["items"])
        cursor = page.get("metadata", {}).get("continue", "")
        if not cursor:
            return pods
        if cursor in seen:
            raise ValueError("repeated pagination cursor")
        seen.add(cursor)
    raise ValueError("inventory exceeds pagination budget")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--cluster", default="local-lab")
    parser.add_argument("--azure-json", type=Path, help="Optional trusted offline ARM JSON; no Azure call")
    args = parser.parse_args()
    # The collector cannot select a namespace different from its own in-cluster identity.
    if args.namespace != (SA / "namespace").read_text().strip():
        raise SystemExit("namespace mismatch")
    snapshot = {"scope": {"namespace": name(args.namespace), "cluster": name(args.cluster)},
                "workloads": project_pods(list_pods(args.namespace), args.namespace),
                "azure": project_azure(json.loads(args.azure_json.read_text())) if args.azure_json else {}}
    print(json.dumps(assess(snapshot), separators=(",", ":")))

if __name__ == "__main__":
    main()
