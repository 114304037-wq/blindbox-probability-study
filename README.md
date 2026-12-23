# 盲盒集齊的長尾風險

第 13 組 · 詹益有 · 115-1 程式設計與統計軟體

[操作互動模擬](https://infostat.nccu.edu.tw/StatSoft115/13/) ｜ [書面報告](G13/report/G13_Report.pdf) ｜ [簡報](G13/slides/G13_Slides.pdf) ｜ [影片與字幕](G13/media/) ｜ [原始交件](https://github.com/114304037-wq/blindbox-probability-study/releases/tag/final-v1.2.3)

六款盲盒平均抽 14.7 次就能集齊，但要有 99% 把握，需要準備 36 抽。若每累積三個重複品可免費換一個缺款，99% 門檻降到 12 抽。保證端盒固定 6 抽。以上假設每款等機率，成本以付費抽數表示，不含商品定價、運費或稀有款。

## 2026-12-23 技術補正

本次只修正根目錄的 AI Skill 與說明文件，並附上重跑證據。原始 G13 展示資料夾及 final-v1.2.3 保持原樣。補正後請在儲存庫最上層執行以下指令，勿切換到舊版 G13/repro。

### 離線查核

已安裝 Python 3.12 的電腦可直接用標準函式庫驗收，通常只需數秒。Windows 如無法使用 python 指令，可改用 py -3。

```powershell
python AI_SKILL/scripts/validate_crosscheck.py --output-dir records/20261223/output
python -m unittest discover -s AI_SKILL/tests -v
```

應見 18 組、1,377 列、補入 129 列、PASS 與 19 項測試通過。比較平均數、標準差、尾端機率、PMF、CDF、未完成機率，容差為 1e-8，Q95 與 Q99 須相等。可查看[修正前](records/20261223/evidence/before.txt)與[修正後](records/20261223/evidence/after.txt)的實際輸出。

### 從模型重算

請在副本依[環境與重跑說明](README_R_environment.md)建立 Python 環境與執行 renv::restore()，首次下載套件需要網路。專案不呼叫外部 AI API，分析不產生 API 費用。每組模擬十萬次，共 180 萬次。執行時間依設備而異，請預留數分鐘。

```powershell
python -m unittest discover -s tests -v
python python/run_analysis.py --ks 3 4 6 8 10 12 --simulations 100000 --seed 20261221
Rscript R/run_analysis.R
python AI_SKILL/scripts/validate_crosscheck.py --output-dir output
```

若尚未安裝繪圖套件，可將第三行換成 `Rscript --vanilla records/20261223/evidence/recompute_exact.R`，只重算數值。完整流程會改寫 output 同名檔案。模擬值可能受環境影響，判讀時請和精確值及標準誤比較。

## 資料、驗證與限制

資料來自自訂模型。Python 計算精確解與模擬，R 獨立重算及繪圖。作者負責研究設計、執行與判讀，AI 協助撰寫、測試及查核。外部試跑與此次獨立計算分別記錄。未以本次結果推定 Windows 套件還原成功。

- [資料字典](G13/docs/dictionary.txt)與[素材授權](G13/docs/rights.txt)
- [AI 技能](AI_SKILL/SKILL.md)與[協作紀錄](records/AI_WORKFLOW_LOG.md)
- [重現驗收紀錄](records/REPRODUCIBILITY_RUNBOOK.md)與[模型測試](records/20261223/evidence/model_tests.txt)
