# Hadoop configuration templates (HDFS mode)

The executed configuration on this Windows workstation uses the **local
Parquet lake** (`GOMO_STORAGE=local`) because WSL2 is not installed and no
native HDFS distribution is present. The guide permits this fallback and asks
for the deviation to be documented. These templates make migration to a real
pseudo-distributed HDFS a configuration change, not a code change.

## Switch to HDFS

1. Install Hadoop 3.3.x and Java 11, replace `YOUR_USER` in
   `core-site.xml` / `hdfs-site.xml`, and copy them to
   `$HADOOP_HOME/etc/hadoop/`.
2. `hdfs namenode -format` (once), then `start-dfs.sh`.
3. Verify with `jps` (NameNode, DataNode, SecondaryNameNode) and
   `http://localhost:9870`.
4. From the project root:
   ```bash
   export GOMO_STORAGE=hdfs
   export GOMO_HDFS_URI=hdfs://localhost:9000
   bash src/hdfs/setup_hdfs.sh
   ```
5. Re-run `src/etl/extract_2024.py` onwards. Every path comes from
   `config/settings.py`, so no other file changes.

## Evidence commands

```bash
jps
hdfs dfs -ls -R /gomo
hdfs dfs -du -h -s /gomo/*
hdfs dfs -df -h /
hdfs dfsadmin -report
hdfs fsck /gomo/clean -files -blocks
bash src/hdfs/hdfs_report.sh      # writes reports/hdfs_report.txt
```

`reports/storage_report.md` is the equivalent evidence for the local lake that
was actually executed, including directory sizes, file counts and partitions.
