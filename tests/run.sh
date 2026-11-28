#!/bin/sh
# Lint and render the chart, then run the script tests (the live API tests need internet).
set -eu
cd "$(dirname "$0")/.."
helm lint charts/gtm-tool-finder-snapshot
helm template demo charts/gtm-tool-finder-snapshot --namespace demo > /tmp/gtm-snapshot-render.yaml
grep -q 'kind: CronJob' /tmp/gtm-snapshot-render.yaml
grep -q 'name: demo-gtm-snapshot' /tmp/gtm-snapshot-render.yaml
helm template demo charts/gtm-tool-finder-snapshot --set kind=glossary --set schedule='0 * * * *' | grep -q 'value: "glossary"'
python3 -m unittest discover -s tests -v
