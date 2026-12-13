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

{{- define "stochology-stack.service" -}}
{{- $root := .root -}}
{{- $component := .component }}
---
apiVersion: v1
kind: Service
metadata:
  name: {{ .name }}
  namespace: {{ include "stochology-stack.namespace" $root }}
  labels:
    {{- include "stochology-stack.componentLabels" (list $root $component) | nindent 4 }}
spec:
  type: ClusterIP
  selector:
    {{- include "stochology-stack.selectorLabels" (list $component) | nindent 4 }}
  ports:
    {{- range $p := .ports }}
    - name: {{ $p.name }}
      port: {{ $p.port }}
      targetPort: {{ $p.targetPort | default $p.name }}
    {{- end }}
{{- end -}}

{{- define "stochology-stack.chownInit" -}}
{{- $root := .root -}}
{{- $uid := .uid | default $root.Values.runAs.uid -}}
{{- $gid := .gid | default $root.Values.runAs.gid -}}
- name: {{ .name }}
  image: {{ .image }}
  imagePullPolicy: {{ .pullPolicy }}
  securityContext:
    runAsUser: 0
  command:
    - /bin/sh
    - -ec
    - |
      {{- if .mkdir }}
      mkdir -p {{ .mkdir }}
      {{- end }}
      {{- if .force }}
      for dir in {{ .dirs }}; do
        chown -R {{ $uid }}:{{ $gid }} "$dir"
        {{- if .chmod }}
        chmod {{ .chmod }} "$dir"
        {{- end }}
      done
      {{- else }}
      for dir in {{ .dirs }}; do
        if [ "$(stat -c '%u:%g' "$dir" 2>/dev/null || true)" != "{{ $uid }}:{{ $gid }}" ]; then
          chown -R {{ $uid }}:{{ $gid }} "$dir"
        fi
      done
      {{- end }}
  volumeMounts:
    {{- range $m := .mounts }}
    - name: {{ $m.name }}
      mountPath: {{ $m.mountPath }}
    {{- end }}
{{- end -}}
