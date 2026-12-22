# AI 協作紀錄｜盲盒集齊成本與長尾風險

> 本紀錄只寫入目前可由對話、GitHub 檔案或實際測試佐證的事項。尚未執行的項目明確標示「待執行」，不得補造測試結果或虛構錯誤。

## 基本資訊
- 日期：2026-12-22
- 專題：盲盒／扭蛋集齊問題：Python 精確解、Monte Carlo 模擬與 R 獨立驗證
- AI 工具：ChatGPT，模型標示 GPT-6
- 人類作者／主要決策者：詹益有
- 專案：`https://github.com/114304037-wq/blindbox-probability-study`
- 本次工作範圍：R 實際執行、Python/R 交叉驗證、AI Skill、AI 協作紀錄、重現測試；暫不處理簡報、影片及書面報告。

## Define｜需求與成功條件
**人類提出的需求：**「錄影與剪報跟書面報告先暫停，請先完成 R 的實際執行及 Python/R 交叉驗證、完成 AI Skill、AI 協作紀錄及重現測試。」

**成功條件：**
1. R 在乾淨專案環境成功執行。
2. Python/R 的摘要與分布鍵完整相同；mean、sd、CDF 差異小於 `1e-8`；Q95、Q99 完全相同。
3. AI Skill 有明確輸入、輸出、流程、禁止事項、失敗處理，且至少兩組不同輸入測試，其中一組為邊界或異常案例。
4. 保存可追溯的 AI 提示、人工採納／修改理由及驗證結果。
5. 非主要作者在全新資料夾依 README 重跑並留下證據。

## Plan｜任務拆解
- Python：保留既有精確分布與 100,000 次模擬輸出。
- R：以獨立狀態遞推重算精確分布、輸出摘要及圖表。
- 交叉驗證：比較摘要、PMF/CDF、分位數與數值容差。
- AI Skill：建立 `AI_SKILL/SKILL.md` 與可執行 CSV 驗證腳本。
- 重現：固定版本、套件、亂數種子、執行順序及輸出證據。

## Review｜AI 建議與人類判斷
| 項目 | AI 提議／檢查 | 人類決策與理由 |
|---|---|---|
| Python/R 分工 | Python 使用幾何等待時間卷積；R 使用已收集款式數的狀態遞推 | 保留兩種不同演算法，避免只是同一段程式翻譯成另一種語言 |
| 兌換模型 | 狀態 `(i,r)`，重複券累積至 3 張即兌換未擁有款 | 沿用專案既定規則；報告需揭露兌換免費、立即且不受庫存限制的假設 |
| 端盒模型 | 假設每盒恰有 k 款且各一 | 保留為理論基準，不宣稱所有市售端盒皆保證不重複 |
| 驗證門檻 | mean、sd、CDF 絕對差小於 `1e-8`，Q95/Q99 完全相同 | 採用明確可執行門檻；不以平均數相近取代完整分布比較 |
| 執行證據 | 需要實機 R、sessionInfo、比較 CSV 及全新資料夾重跑 | 尚未取得實機 R 輸出前，不宣稱 R 已通過 |

## Code｜本次新增／規劃的檔案
- `AI_SKILL/SKILL.md`：跨語言驗證技能規格。
- `AI_SKILL/scripts/validate_crosscheck.py`：摘要與分布 CSV 驗證器。
- `AI_SKILL/tests/test_validate_crosscheck.py`：六款正常輸入、一款邊界輸入及重複鍵負向測試。
- `records/AI_WORKFLOW_LOG.md`：本紀錄。
- `records/REPRODUCIBILITY_RUNBOOK.md`：重現執行步驟與證據清單。

## Test｜目前可確認的測試與待補證據
| 項目 | 狀態 | 證據 |
|---|---|---|
| 原 Python 單元測試 | 專案有 7 項測試；需在本機重跑留存最新結果 | `tests/test_models.py` |
| AI Skill 測試 | 隨本套件提供 3 個測試案例；下載後可執行 | `AI_SKILL/tests/` |
| R 實際執行 | 待使用者 Windows/R 環境執行 | `R/run_analysis.R` |
| Python/R 數值比對 | 待 R 輸出後執行驗證器 | `output/r_python_exact_comparison.csv` |
| 全新資料夾重現 | 待非主要作者或外部同學執行 | `records/REPRODUCIBILITY_RUNBOOK.md` |

## Reflect｜限制與下一步
目前 GitHub 已有 Python 輸出及 R 原始碼，但本次工作環境沒有 R 執行環境，因此尚不能提供 R 成功執行的實證。AI Skill 的合成測試只驗證檢查器本身，不可當作 Python/R 實際交叉驗證結果。下一步需在 Windows 專案根目錄依重現手冊執行 R，保存 CSV、圖表及 `R_sessionInfo.txt`，再執行跨語言驗證器；最後由非主要作者在全新資料夾重跑。

## 2026-12-22｜AI Skill 驗證器修正版紀錄

### 本次修改範圍
依檢視原始驗證器後發現的缺口，更新以下檔案：
- `AI_SKILL/scripts/validate_crosscheck.py`
- `AI_SKILL/tests/test_validate_crosscheck.py`
- `AI_SKILL/SKILL.md`
- `records/AI_SKILL_TEST_RESULT.txt`
- `records/REPRODUCIBILITY_RUNBOOK.md`
- `README.txt`

### 修改內容與理由
1. 加入摘要與分布 `(k, rule)` 鍵集合核對，避免摘要存在但分布缺組，或分布出現無摘要對應的組別。
2. `k`、`draws` 改為嚴格整數檢查，避免將 `1.5` 靜默轉成 `1`。
3. 加入規則名稱、PMF、CDF、survival、tail mass 範圍檢查，以及 `sd`、分位數非負與 `Q95 <= Q99` 檢查。
4. 加入摘要／分布鍵、PMF 累積與 CDF、PMF 加 tail mass、survival 與 CDF 的一致性檢查。
5. Python/R 比對擴充至 PMF、CDF、survival、mean、sd、tail mass；Q95、Q99 維持完全相同判準。
6. 容許值必須為有限且介於 0 與 1 的數值，拒絕 NaN/Inf。
7. 將合成測試由 3 個擴充為 13 個，涵蓋正常、邊界與多種錯誤輸入。

### 本次實際測試證據
- 執行命令：`python -m unittest discover -s AI_SKILL/tests -v`
- 執行環境：Python 3.13.5（本次工作執行環境）
- 結果：13 tests，全部通過（Exit code 0）。完整終端輸出保存於 `records/AI_SKILL_TEST_RESULT.txt`。
- `python -m py_compile AI_SKILL/scripts/validate_crosscheck.py AI_SKILL/tests/test_validate_crosscheck.py`：通過。
- CLI 非有限容許值測試：`--tolerance nan` 回傳 Exit code 1，並顯示明確錯誤訊息，符合預期拒絕行為。

### 尚未完成、不可宣稱通過的項目
- 本次只驗證 AI Skill 檢查器本身，測試資料為程式產生的合成資料。
- R 實際執行、真實 Python/R CSV 交叉驗證、非主要作者全新資料夾重現測試，仍須依 `records/REPRODUCIBILITY_RUNBOOK.md` 在使用者／測試者環境完成。
- 本次沒有修改或覆寫研究模型的 Python/R 主程式及研究輸出數據。
