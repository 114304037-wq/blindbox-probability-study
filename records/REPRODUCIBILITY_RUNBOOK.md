# 重現與驗收紀錄

## 2026-12-22 原研究

作者詹益有使用 Windows 11 x64、R 4.6.1、ggplot2 4.0.5、renv 1.3.1，Python 3.15 依作者回報。詳見[作者環境](20261223/evidence/author_windows_R_sessionInfo.txt)。原研究的 18 組比較均通過。原驗證器的 13 項合成測試另見[歷史紀錄](../G13/docs/AI_SKILL_TEST_RESULT.txt)。

外部同學依 README 在全新資料夾重跑，作者回報當日通過、環境和輸出相同。參見[原始分工紀錄](../G13/docs/work.txt)。未提供外部同學使用的確切提交編號、指令逐字紀錄或終端輸出。此紀錄不涵蓋次日的驗證器補正。

## 2026-12-23 獨立數值重算

以 final-v1.2.3（fc76ba6dd22b32e3b27a5eb2a8c27d34f8322c1f）為基準。Linux、Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、R 4.5.0。使用原始 Python 程式與預設種子 20261221 重跑，四份主要 CSV 均逐位元組相同。使用 R 分析程式的精確解及比較段重算，未執行 ggplot2 繪圖或 Windows renv 還原。

在專案根目錄可依[重算說明](../README.md)操作。此次等效的數值驗收指令如下，執行前請另存現有 output。

```powershell
python python/run_analysis.py
Rscript --vanilla records/20261223/evidence/recompute_exact.R
python AI_SKILL/scripts/validate_crosscheck.py --output-dir output
```

R 原始分布 1,377 列，Python 1,248 列。補入 129 列後，所有 18 組及逐抽機率比較通過。CSV 讀回後最大 CDF 絕對差 2.33 × 10⁻¹⁵，與原 Windows 記憶體比較結果的細微差別均在容差內。

[完整輸出](20261223/output/) ｜ [R 執行紀錄](20261223/evidence/R_run.txt) ｜ [Python 執行紀錄](20261223/evidence/python_run.txt) ｜ [驗證器結果](20261223/evidence/after.txt)
