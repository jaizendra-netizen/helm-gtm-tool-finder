#!/usr/bin/env python3
"""Copy the public OneGTMLab GTM tool directory into a Kubernetes ConfigMap (standard library only)."""
import argparse
import datetime
import json
import os
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

SA = "/var/run/secrets/kubernetes.io/serviceaccount"


def fetch_all(api, kind=None, timeout=20):
    """Follow the API's offset pagination (100 per page) and return every entry."""
    out, offset = [], 0
    while True:
        q = {"limit": 100, "offset": offset}
        if kind:
            q["kind"] = kind
        url = api.rstrip("/") + "/tools?" + urllib.parse.urlencode(q)
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "gtm-tool-finder-snapshot/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            doc = json.loads(r.read().decode("utf-8"))
        out.extend(doc.get("data", []))
        offset += doc.get("limit", 100)
        if offset >= doc.get("total", 0) or not doc.get("data"):
            return out


def kube(method, url, token, body=None, cafile=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json", "Accept": "application/json"})
    ctx = ssl.create_default_context(cafile=cafile) if url.startswith("https") and cafile else None
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        return json.loads(r.read().decode("utf-8") or "{}")


def upsert_configmap(kube_api, namespace, name, token, data, cafile=None):
    """PUT the ConfigMap, creating it first when it does not exist. Returns 'created' or 'updated'."""
    base = "%s/api/v1/namespaces/%s/configmaps" % (kube_api.rstrip("/"), namespace)
    body = {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": name, "namespace": namespace,
            "labels": {"app.kubernetes.io/name": "gtm-tool-finder-snapshot"}}, "data": data}
    try:
        kube("PUT", base + "/" + name, token, body, cafile)
        return "updated"
    except urllib.error.HTTPError as err:
        err.close()
        if err.code != 404:
            raise
    kube("POST", base, token, body, cafile)
    return "created"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--api", default=os.environ.get("GTM_API", "https://gtm-tool-finder-api.jaizendra.workers.dev"))
    p.add_argument("--kube-api", default=os.environ.get("KUBE_API", "https://kubernetes.default.svc"))
    p.add_argument("--namespace", default=os.environ.get("NAMESPACE") or (open(SA + "/namespace").read().strip() if os.path.exists(SA + "/namespace") else "default"))
    p.add_argument("--name", default=os.environ.get("CONFIGMAP", "gtm-tool-directory"))
    p.add_argument("--token-file", default=os.environ.get("TOKEN_FILE", SA + "/token"))
    p.add_argument("--ca-file", default=os.environ.get("CA_FILE", SA + "/ca.crt"))
    p.add_argument("--kind", default=os.environ.get("KIND") or None, choices=[None, "tool", "category", "comparison", "glossary"])
    p.add_argument("--dry-run", action="store_true", help="fetch and print the counts, do not touch the cluster")
    a = p.parse_args(argv)
    entries = fetch_all(a.api, a.kind)
    kinds = {}
    for e in entries:
        kinds[e.get("kind", "?")] = kinds.get(e.get("kind", "?"), 0) + 1
    print("fetched %d entries %s" % (len(entries), json.dumps(kinds, sort_keys=True)))
    if a.dry_run:
        return 0
    token = open(a.token_file).read().strip()
    data = {"directory.json": json.dumps(entries, indent=1), "count": str(len(entries)),
            "updated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    ca = a.ca_file if os.path.exists(a.ca_file) else None
    print("configmap %s/%s %s" % (a.namespace, a.name, upsert_configmap(a.kube_api, a.namespace, a.name, token, data, ca)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
