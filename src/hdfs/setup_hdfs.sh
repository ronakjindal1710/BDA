#!/usr/bin/env bash
# Create the HDFS layout used by the guide on a pseudo-distributed cluster.
# Requires a working HDFS (see config/hadoop/*.xml templates and guide section 11).
set -euo pipefail
HDFS=${HDFS:-hdfs}

$HDFS dfs -mkdir -p /gomo/raw2024 /gomo/clean /gomo/dim /gomo/results /gomo/bench
$HDFS dfs -put -f data/raw/traffic_sensors.csv /gomo/dim/metadata.csv
$HDFS dfs -ls -R /gomo
$HDFS dfs -du -h -s /gomo/*
$HDFS dfs -df -h /
$HDFS dfsadmin -report
$HDFS fsck /gomo/clean -files -blocks
