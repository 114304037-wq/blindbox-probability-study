---
name: probability-model-crosscheck
description: 驗證同一機率模型由 Python 與 R 獨立計算的摘要及離散分布是否一致，並檢查輸出資料品質。
---

# 機率模型跨語言驗證技能

## 名稱與用途
`probability-model-crosscheck` 用於檢查 Python 與 R 對同一組機率模型輸出的精確摘要與機率分布。此技能是品質檢查工具，不取代數學推導、人工審查或獨立執行。

## 使用時機
- Python 與 R 已分別執行完成。
- `output/` 中同時存在 Python 與 R 的精確摘要及分布 CSV。
- 準備更新研究圖表、報告數字或正式交件版本之前。

## 輸入欄位與檔案
在專案根目錄執行，預設讀取 `output/`：

1. `python_exact_summary.csv`
2. `r_exact_summary.csv`
3. `python_exact_distribution.csv`
4. `r_exact_distribution.csv`

摘要至少須有：`k, rule, mean, sd, q95, q99`。
分布至少須有：`k, rule, draws, pmf, cdf, survival`。

## 執行步驟
1. 檢查四份檔案是否存在、欄位是否齊全、數值是否有限。
2. 檢查摘要 `(k, rule)` 與分布 `(k, rule, draws)` 是否重複。
3. 檢查 Python/R 的摘要鍵集合是否完全相同。
4. 比較 mean、sd 與 CDF，預設絕對誤差容許值為 `1e-8`。
5. 比較 Q95、Q99 是否完全相同。
6. 檢查 PMF 非負、CDF 單調不減、survival = max(0, 1-CDF)，以及 PMF 總和加 tail mass 約為 1。
7. 任一必要檢查失敗時回傳非零結束碼，停止後續正式圖表或報告更新。

## 輸出格式
- 終端機列出檢查項目、最大差異與 PASS/FAIL。
- 成功時回傳 exit code `0`。
- 失敗時回傳 exit code `1`，列出檔案、鍵值與原因。
- 不覆寫原始 CSV，不自行修改研究數字。

## 禁止事項
- 不可只因平均數相近就宣告兩種語言一致。
- 不可忽略缺漏鍵、重複鍵、非有限值或分布長度差異。
- 不可將模擬估計值當成精確理論值。
- 不可自動修補或刪除不合格列後繼續驗收。
- 不可把本技能的 PASS 解讀為模型假設符合真實市場；它只驗證輸出一致性與基本數值品質。

## 驗證方式
至少以兩組不同輸入執行同一技能：
- 正常案例：`k=6`，三種規則均存在，Python/R 輸出鍵與數值一致。
- 邊界案例：`k=1`，三種規則均應在 1 抽完成。
- 額外負向案例：刻意加入重複 `(k, rule)`，技能必須拒絕輸入。

## 失敗處理
- 缺檔或欄位不足：先依 README 重新執行 Python 與 R。
- 重複鍵：回到輸出產生程式檢查資料列生成及合併鍵。
- 摘要差異：檢查模型假設、停止條件、tail tolerance、分位數定義及 R/Python 版本。
- CDF 差異：檢查 PMF 遞推、抽數索引是否從 0 起算，以及分布截斷範圍。
- 修正後必須從乾淨輸出目錄重新執行，不可沿用舊 CSV。

## 放置位置與啟用
將整個 `AI_SKILL/` 資料夾放在專案根目錄。先完成 Python 與 R 分析，再執行：

```powershell
python AI_SKILL/scripts/validate_crosscheck.py --output-dir output
```

技能測試（使用合成測試資料，不代表研究結果）：

```powershell
python -m unittest discover -s AI_SKILL/tests -v
```
