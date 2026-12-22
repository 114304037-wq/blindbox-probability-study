# 技術驗證補件包（修正版）

將 `AI_SKILL/` 與 `records/` 複製到 blindbox-probability-study 專案根目錄。

- `AI_SKILL/SKILL.md`：跨語言驗證技能規格。
- `AI_SKILL/scripts/validate_crosscheck.py`：Python/R 摘要、PMF、CDF、survival 與資料品質檢查器。
- `AI_SKILL/tests/`：13 個合成測試案例，涵蓋正常、邊界及非法輸入。
- `records/AI_WORKFLOW_LOG.md`：AI 協作流程、修改決策與測試狀態。
- `records/REPRODUCIBILITY_RUNBOOK.md`：R 執行、交叉驗證與全新資料夾重現步驟。
- `records/AI_SKILL_TEST_RESULT.txt`：本次修正版測試的實際執行紀錄。

## 執行方式

在專案根目錄執行：

```powershell
python -m unittest discover -s AI_SKILL/tests -v
python AI_SKILL/scripts/validate_crosscheck.py --output-dir output --tolerance 1e-8
```

第一個命令測試驗證器本身，使用合成資料；第二個命令才會讀取實際 Python/R 輸出。必須等 R 在使用者電腦實際執行並產生 `r_exact_summary.csv` 與 `r_exact_distribution.csv` 後，第二個命令才有完整資料可驗證。

**重要：本補件包的 AI Skill 測試通過，不代表 R 已在實機執行成功，也不代表真實 Python/R 數值已經一致。** 請依 `records/REPRODUCIBILITY_RUNBOOK.md` 完成後續步驟。
