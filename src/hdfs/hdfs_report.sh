#!/usr/bin/env bash
# Evidence collection for the storage layer (guide sections 11 and 21).
# Writes reports/hdfs_report.txt when run on an HDFS-enabled host.
set -euo pipefail
HDFS=${HDFS:-hdfs}
OUT=${OUT:-reports/hdfs_report.txt}
mkdir -p reports

{
  echo "# HDFS report"
  date -u
  echo
  echo "## jps"
  jps || true
  echo
  echo "## dfs -ls -R /gomo"
  $HDFS dfs -ls -R /gomo
  echo
  echo "## du -h -s /gomo/*"
  $HDFS dfs -du -h -s /gomo/*
  echo
  echo "## df -h /"
  $HDFS dfs -df -h /
  echo
  echo "## dfsadmin -report"
  $HDFS dfsadmin -report
  echo
  echo "## fsck /gomo/clean"
  $HDFS fsck /gomo/clean -files -blocks
} | tee "$OUT"
