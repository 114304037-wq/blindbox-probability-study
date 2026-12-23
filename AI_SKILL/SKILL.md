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
4. 比較 mean、sd、tail mass、PMF、CDF 與 survival，預設絕對誤差容許值為 `1e-8`。
5. 比較 Q95、Q99 是否完全相同，並比較 tail mass。
6. 檢查摘要與分布的 `(k, rule)` 鍵集合完全一致；不得有缺漏或多餘組別。
7. 檢查 `k`、`draws` 為整數，規則名稱合法，且沒有重複鍵。
8. 檢查 mean、sd、分位數、tail mass、PMF、CDF、survival 均為有限數值；sd、分位數不得為負，Q95 不得大於 Q99。
9. 檢查 PMF 與 tail mass 介於 0 與 1、CDF 與 survival 介於 0 與 1、CDF 單調不減、`survival = max(0, 1-CDF)`，以及 PMF 累積值與 CDF 相符。
10. 比較 Python/R 的 PMF、CDF、survival；三者最大絕對差異均不得超過容許值。
11. 任一必要檢查失敗時回傳非零結束碼，停止後續正式圖表或報告更新。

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
以合成測試資料執行同一技能，至少涵蓋：
- 正常案例：`k=6`，三種規則均存在，Python/R 輸出鍵與數值一致。
- 邊界案例：`k=1`，三種規則均應在 1 抽完成。
- 負向案例：重複摘要鍵、負值／超界 tail mass、負 PMF、超界 CDF、小數抽數索引、不合法規則、Q95 大於 Q99、摘要／分布鍵不一致、非有限容許值及 PMF 異常。

目前測試程式包含 13 個測試案例。合成測試只驗證檢查器，不代表研究資料已完成 Python/R 實際比對。

## 失敗處理
- 缺檔或欄位不足：先依 README 重新執行 Python 與 R。
- 重複鍵：回到輸出產生程式檢查資料列生成及合併鍵。
- 摘要差異：檢查模型假設、停止條件、tail tolerance、分位數定義及 R/Python 版本。
- CDF 差異：檢查 PMF 遞推、R 是否從 0 起算、Python 是否從 0 或 k 起算，以及分布截斷範圍。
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

## 2026-12-23 補正規則
本技能限每抽最多增加一種收藏的三種模型。R 每組須自 0 連續列出，Python 可從 0 或 k 起始。因第 k 抽之前不可能集齊，僅當 Python 從 k 起始，才依完整 R 索引在記憶體補上 0 到 k−1 抽，PMF 和 CDF 為 0、survival 為 1。保留完整鍵集合、機率、總和與分位數檢查。其他起點、中間缺列、前段非零、整組遺漏或兩邊終點不同，均應拒絕。未來若加入一次取得多款的新機制，須重新推導最早集齊抽數。
