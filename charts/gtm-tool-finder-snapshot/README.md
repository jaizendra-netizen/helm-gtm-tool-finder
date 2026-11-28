# helm-gtm-tool-finder

A Helm chart repository with one chart, **gtm-tool-finder-snapshot**: a CronJob that copies the public
[OneGTMLab GTM tool directory](https://www.onegtmlab.dev/tool-directory) (API reviews of sales and marketing tools,
head-to-head comparisons and glossary terms) into a ConfigMap, so internal apps and agents can read it in-cluster.
It reads the free, read-only [GTM Tool Finder API](https://gtm-tool-finder-api.jaizendra.workers.dev) (no key) with a
standard-library Python script and writes the ConfigMap through the Kubernetes API with its own namespaced Role.

## Install

```bash
helm repo add gtm-tool-finder https://jaizendra-netizen.github.io/helm-gtm-tool-finder
helm install snapshot gtm-tool-finder/gtm-tool-finder-snapshot
kubectl create job --from=cronjob/snapshot-gtm-snapshot snapshot-now      # run it once now
kubectl get configmap gtm-tool-directory -o jsonpath='{.data.count}'
```

## Values

| Value | Default | Meaning |
|---|---|---|
| `schedule` | `17 3 * * *` | cron schedule (UTC) |
| `configMapName` | `gtm-tool-directory` | ConfigMap that receives `directory.json`, `count`, `updated` |
| `kind` | `""` | only `tool`, `category`, `comparison` or `glossary`; empty = everything |
| `api` | the public API | base URL of the GTM Tool Finder API |
| `image.repository` / `image.tag` | `python` / `3.12-alpine` | image that runs the script |
| `serviceAccount.create` / `.name` | `true` / `""` | use your own service account if you prefer |

## Test

```bash
tests/run.sh      # helm lint, helm template checks, then the script tests against a fake Kubernetes API
```

The script tests also call the live GTM Tool Finder API, so they need an internet connection.

Built by [OneGTMLab](https://www.onegtmlab.dev), a GTM engineering agency. MIT licensed.
