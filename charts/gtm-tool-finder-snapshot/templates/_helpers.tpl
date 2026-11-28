{{- define "gtm-snapshot.fullname" -}}
{{- printf "%s" .Release.Name | trunc 40 | trimSuffix "-" }}-gtm-snapshot
{{- end -}}
{{- define "gtm-snapshot.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}{{ default (include "gtm-snapshot.fullname" .) .Values.serviceAccount.name }}{{ else }}{{ default "default" .Values.serviceAccount.name }}{{ end }}
{{- end -}}
{{- define "gtm-snapshot.labels" -}}
app.kubernetes.io/name: gtm-tool-finder-snapshot
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end -}}
