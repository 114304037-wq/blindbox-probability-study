# AI 協作紀錄與後續驗證

[原始討論及決策摘要](../G13/docs/work.txt) ｜ [定稿時的技術紀錄](https://github.com/114304037-wq/blindbox-probability-study/blob/final-v1.2.3/records/AI_WORKFLOW_LOG.md)

作者使用 ChatGPT 付費版（每月新臺幣 690 元）和 Claude 免費版，未使用 API。提示採摘要，原文由作者保留。早期紀錄中的待執行項目反映當時進度。作者後續已完成 R 執行及 18 組比較，結果見 [Windows 執行環境](20261223/evidence/author_windows_R_sessionInfo.txt)及[比較表](../G13/repro/output/r_python_exact_comparison.csv)。

## 12 月 23 日補正

1. 需求摘要。作者要求依課程指引驗收，並繼續處理重現問題。ChatGPT 協助檢查實際 CSV，重現驗證失敗。
2. 問題。Python 的三款隨機分布從第 3 抽開始，R 從第 0 抽開始。先前 13 項測試只涵蓋完整索引等案例。
3. 判斷。只比較共同列會掩蓋真正缺列。每次最多增加一款，因此只有第 0 至 k−1 抽能確定無法集齊。若 Python 恰從 k 起算，驗證器才在記憶體補上這些列，保留完整鍵集合檢查。
4. 驗收。新增六項測試，含合法省略、錯誤起點、中段缺列、少了第 k 抽、不可能提前完成與 R 缺少前段。19 項均通過。詳見[測試輸出](20261223/evidence/skill_tests.txt)。
5. 限制。補正及 Linux 重跑由 ChatGPT 協助執行。這次沒有重做外部同學的 Windows 操作，若改成一次取得多款須重新推導補列條件。
