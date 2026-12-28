# 量化数据库：自己操作

## 现在在哪里
本地工作目录：~/Downloads/Quant-Research-Workspace
数据库：data/research.duckdb。原始资料保留在 ~/Downloads/金融量化项目-原始资料。数据库不是 GitHub 仓库；原始资料和数据库默认不上传。

## 怎样建立
1. 保留原件和备份，确认来源、日期和授权。准备 exit_gaps.csv、no_trade_days.csv、members.parquet、membership_intervals.parquet、prices.parquet，放在上述原始资料目录。
2. 在终端进入工作目录：cd ~/Downloads/Quant-Research-Workspace
3. 首次安装环境：python3 -m venv .venv 然后 .venv/bin/python -m pip install duckdb
4. 在新的工作副本中执行：.venv/bin/python import_parquet.py。脚本会记录 SHA-256、行数、路径和导入时间，验证源文件与表的行数，并拒绝覆盖已有数据库。不要删除现有库来强行重跑；先备份、在新目录建库。
5. 当前库另有 processed_20261227 表，来自完整包中的已校验 processed.parquet，是单独的中间数据，不与原始价格直接合并。五文件脚本不会重建这个附加表。

## 怎样查询
在工作目录输入 .venv/bin/python，依次输入：
import duckdb
db = duckdb.connect("data/research.duckdb", read_only=True)
print(db.execute("SHOW TABLES").fetchall())
print(db.execute("SELECT table_name, row_count, sha256 FROM provenance").fetchall())
print(db.execute("SELECT * FROM prices LIMIT 5").fetchall())
db.close()
exit()

## 怎样更新
新数据先保留原件，记录来源、版本、哈希和日期；先检查列、日期、重复值与行数。在备份或新库中导入并验证，不要直接覆盖或把不同版本混合。研究时记录假设、输入版本、代码和结果；只有代码与说明适合进入仓库，数据和凭据留在本地。
