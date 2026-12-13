#!/usr/bin/env bash
# Shared PostgreSQL TRUNCATE + \copy stream generator for Lakehouse CSV exports.

emit_postgres_copy_stream() {
  local pg_dir="$1"
  local tables_file="$pg_dir/tables.txt"
  local csv_dir="$pg_dir/csv"
  if [[ ! -f "$tables_file" ]]; then
    echo "Error: missing $tables_file (run build_lakehouse.py first)." >&2
    return 1
  fi

  local tables=()
  mapfile -t tables < "$tables_file"

  local trunc_list=""
  local fq schema tbl csv_file cols quoted_cols c
  for fq in "${tables[@]}"; do
    [[ -z "$fq" ]] && continue
    schema="${fq%%.*}"
    tbl="${fq#*.}"
    trunc_list+="${trunc_list:+, }\"${schema}\".\"${tbl}\""
  done
  printf 'TRUNCATE TABLE %s;\n' "$trunc_list"

  for fq in "${tables[@]}"; do
    [[ -z "$fq" ]] && continue
    schema="${fq%%.*}"
    tbl="${fq#*.}"
    csv_file="$csv_dir/${schema}__${tbl}.csv"
    cols="$(head -n 1 "$csv_file" | tr -d '\r')"
    quoted_cols=""
    IFS=',' read -ra col_arr <<< "$cols"
    for c in "${col_arr[@]}"; do
      c="${c#\"}"
      c="${c%\"}"
      quoted_cols+="${quoted_cols:+,}\"${c//\"/\"\"}\""
    done
    printf '\\copy "%s"."%s" (%s) FROM STDIN WITH (FORMAT csv, HEADER true)\n' "$schema" "$tbl" "$quoted_cols"
    cat "$csv_file"
    if [[ -s "$csv_file" && -n "$(tail -c 1 "$csv_file" | tr -d '\n')" ]]; then
      printf '\n'
    fi
    printf '\\.\n'
  done
}
