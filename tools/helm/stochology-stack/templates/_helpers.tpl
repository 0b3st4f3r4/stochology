{{- define "stochology-stack.namespace" -}}
{{- .Values.namespace.name | default .Release.Namespace -}}
{{- end -}}

{{- define "stochology-stack.labels" -}}
app.kubernetes.io/part-of: stochology-stack
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version | replace "+" "_" }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "stochology-stack.componentLabels" -}}
{{- $root := index . 0 -}}
{{- $component := index . 1 -}}
app.kubernetes.io/name: {{ $component }}
app.kubernetes.io/component: {{ $component }}
{{ include "stochology-stack.labels" $root }}
{{- end -}}

{{- define "stochology-stack.selectorLabels" -}}
{{- $component := index . 0 -}}
app.kubernetes.io/name: {{ $component }}
app.kubernetes.io/part-of: stochology-stack
{{- end -}}

{{- define "stochology-stack.statefulVolume" -}}
{{- $root := index . 0 -}}
{{- $name := index . 1 -}}
{{- $subPath := index . 2 -}}
{{- $pvcName := index . 3 -}}
- name: {{ $name }}
{{- if eq $root.Values.persistence.mode "pvc" }}
  persistentVolumeClaim:
    claimName: {{ $pvcName }}
{{- else }}
  hostPath:
    path: {{ printf "%s/%s" ($root.Values.persistence.hostDataRoot | trimSuffix "/") $subPath }}
    type: DirectoryOrCreate
{{- end }}
{{- end -}}
