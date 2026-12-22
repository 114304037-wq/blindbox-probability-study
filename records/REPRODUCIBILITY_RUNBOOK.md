# R 執行、Python/R 交叉驗證與重現測試手冊

## A. 先確認專案版本
在 GitHub 專案頁面確認要交件的 commit SHA，下載 ZIP 或 clone 到新的資料夾。不要在舊工作資料夾直接覆蓋，以免殘留舊輸出。

專案：
`https://github.com/114304037-wq/blindbox-probability-study`

## B. Python 環境與測試
在 Windows PowerShell，切換至專案根目錄：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe python/run_analysis.py --ks 3 4 6 8 10 12 --simulations 100000 --seed 20261221
```

保存完整 Console 輸出。確認 `output/` 至少有 Python 精確摘要、精確分布、模擬原始結果及模擬檢查 CSV。

## C. R 實際執行
1. 安裝 R 4.2 或更新版本。
2. 開啟 RStudio，使用 `File -> Open Project` 開啟 `BlindBox_Project.Rproj`。
3. 確認工作目錄是專案根目錄。
4. 第一次執行先安裝 ggplot2：

```r
install.packages("ggplot2")
```

5. 在 RStudio Console 執行：

```r
source("R/run_analysis.R")
```

或在 PowerShell 專案根目錄執行：

```powershell
Rscript R/run_analysis.R
```

6. 確認以下檔案已新生成：
- `output/r_exact_summary.csv`
- `output/r_exact_distribution.csv`
- `output/r_python_exact_comparison.csv`
- `output/R_sessionInfo.txt`
- `output/r_figures/fig01_cdf_k6.png`
- `output/r_figures/fig02_tail_k6.png`
- `output/r_figures/fig03_mean_by_k.png`
- `output/r_figures/fig04_quantiles_by_k.png`

若出現錯誤，先完整保存錯誤訊息，不要只截最後一行。

## D. Python/R 交叉驗證
在專案根目錄執行：

```powershell
.\.venv\Scripts\python.exe AI_SKILL/scripts/validate_crosscheck.py --output-dir output
```

通過條件：
- Python/R 摘要 `(k, rule)` 鍵集合完全相同。
- 分布 `(k, rule, draws)` 鍵集合完全相同。
- mean、sd、CDF 最大絕對差異均不超過 `1e-8`。
- Q95、Q99 完全相同。
- PMF 非負、CDF 單調，且 PMF 累積值與 CDF 相符。

再檢查 R 原始比較表 `r_python_exact_comparison.csv` 的 `exact_match_1e8` 是否全部為 TRUE。兩項都要保存。

## E. AI Skill 自身測試
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s AI_SKILL/tests -v
```

目前測試套件有 13 個案例，涵蓋正常、邊界及多種非法輸入。這些是合成測試資料，只能證明檢查器能辨識已列出的資料品質問題；不能代替真實 R/Python 結果比對。

## F. 全新資料夾重現測試
請找一位非主要作者同學，使用新的資料夾重新下載固定 commit/ZIP：
1. 記錄測試者、日期、Windows 版本、Python 版本、R 版本。
2. 依 README 從頭建立環境，不沿用作者的 `.venv` 或既有套件。
3. 按 B 至 E 的順序重跑。
4. 比較主要 CSV、`exact_match_1e8`、四張圖與 sessionInfo。
5. 將結果填入下方紀錄。不得預先填「通過」。

## G. 重現測試紀錄表（實際執行後填寫）
| 欄位 | 紀錄 |
|---|---|
| 測試者（非主要作者） | 待填 |
| 日期與時間 | 待填 |
| 固定 commit SHA／ZIP 版本 | 待填 |
| Windows 版本 | 待填 |
| Python 版本 | 待填 |
| R 版本 | 待填 |
| Python 單元測試 | 待執行 |
| Python 分析 | 待執行 |
| R 分析 | 待執行 |
| 跨語言驗證器 | 待執行 |
| AI Skill 測試 | 待執行 |
| 圖表與輸出檔完整性 | 待檢查 |
| 失敗訊息與修正 | 無／待填 |
| 最終結論 | 待驗收 |

## H. AI Skill 驗證器目前已補強項目
- 驗證摘要與分布的 `(k, rule)` 鍵集合完全一致。
- 拒絕負值／超界 tail mass、負 PMF、超界 CDF／survival、小數 `k` 或 `draws`、不合法規則及 Q95 大於 Q99。
- 比較 Python/R 的 PMF、CDF、survival、mean、sd 與 tail mass；Q95、Q99 仍採完全相同判準。
- 測試套件含 13 個合成測試案例；最新執行結果請見 `records/AI_SKILL_TEST_RESULT.txt`。

## I. 目前已知限制
- 本研究的三種機制均為明確假設模型；端盒情境假設每盒剛好每款一個。
- 成本指標是購買抽數，不是實際金額。
- 兌換券規則假設三張重複券可立即免費兌換任一未擁有款。
- 跨語言相同亂數種子不保證逐筆模擬序列相同；應比較統計特徵，不要求兩語言逐筆亂數相同。
