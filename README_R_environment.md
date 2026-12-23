# 盲盒／扭蛋集齊問題：Python 精確解、10 萬次模擬與 R 獨立驗證

這是一份可重現的程式專案。Python 負責精確分布、10 萬次 Monte Carlo 模擬與結果整理；R 重新實作精確計算，與 Python 結果逐項比較，並使用 `ggplot2` 輸出統計圖。

> **重要：本專案比較的是「購買抽數」，不是完整金額。** 若將來要比較金額，必須另外加入各方案的實際價格、端盒內容與兌換費用。

## 1. 研究模型與假設

所有情境先採用等機率設定：共 `k` 款，每款每次被抽中的機率都是 `1/k`。集齊所有 `k` 款後停止，成本是停止前實際購買的抽數。

### A. 純隨機單抽（random）

- 每抽獨立；抽完後母體恢復，等同取後放回。
- 每一款中獎機率皆為 `1/k`。
- 這是 Coupon Collector's Problem。
- 若尚缺 `j` 款，取得下一個新款的等待時間為幾何分布 `Geom(j/k)`，則集齊時間是這些等待時間的總和：

  `E(T) = k * (1 + 1/2 + ... + 1/k)`

  `Var(T) = sum((1-p_j)/p_j^2), p_j = j/k`

Python 用幾何分布卷積計算 PMF；R 則用「目前已收集到幾種款式」的狀態遞推重新計算，兩邊不是直接複製同一段演算法。

### B. 重複兌換制（exchange）

- 狀態定義為 `(i, r)`：`i` 是目前擁有的不同款式數，`r` 是重複券數。
- `r` 只可能為 0、1、2；抽到重複款就加一張券。
- 第三張重複券累積完成時，立即兌換一款尚未擁有的款式，並把券數歸零。
- 新款抽到時，既有但未滿三張的券會保留。
- 兌換不另外算一次購買抽數，也不需額外付款。
- 若能兌換多種未擁有款，選哪一款不影響「已擁有幾種」這個狀態，因此程式固定兌換第一個尚未擁有的款式即可。

轉移機率：

- 新款：`(k-i)/k`；若 `i+1=k` 就集齊，否則到 `(i+1,r)`。
- 重複款：`i/k`；若 `r<2`，到 `(i,r+1)`；若 `r=2`，兌換後到 `(i+1,0)`。

令 `Q` 為暫態狀態間轉移矩陣，`a` 為每個暫態狀態下一抽直接集齊的機率向量，`alpha` 為起始狀態 `(0,0)` 的機率向量：

`P(T <= n) = 1 - alpha %*% Q^n %*% 1`

`E(T) = alpha %*% (I-Q)^(-1) %*% 1`

程式也使用吸收時間的二階矩計算標準差。

### C. 保證完整端盒（box）

- 假設一中盒恰有 `k` 個商品，並且每款恰好一個，保證完整一套。
- 因此集齊時間固定為 `T=k`，平均數、95% 與 99% 分位數皆為 `k`，標準差為 0。
- 這是「保證完整套組」的理論情境，不代表所有市售中盒都保證不重複。若實際商品中盒仍可能重複，必須另建模型，不可直接套用本端盒結果。

## 2. 專案結構

```text
BlindBox_Project/
├── README.md
├── BlindBox_Project.Rproj
├── requirements.txt
├── python/
│   ├── __init__.py
│   ├── blindbox_models.py       # Python 精確模型與模擬函數
│   └── run_analysis.py          # Python 主程式及 CSV 輸出
├── R/
│   └── run_analysis.R           # R 獨立精確解、交叉驗證、圖表
├── tests/
│   └── test_models.py           # Python 單元測試
└── output/                      # 執行後自動產生
    ├── python_exact_summary.csv
    ├── python_exact_distribution.csv
    ├── python_simulation_summary.csv
    ├── python_simulation_results.csv
    ├── python_simulation_check.csv
    ├── r_exact_summary.csv
    ├── r_exact_distribution.csv
    ├── r_python_exact_comparison.csv
    └── r_figures/
```

## 3. Windows 電腦：從零開始執行

**本次實測環境與重現結果（作者回報）**

作者在 Windows 11 x64 使用 Python 3.15、R 4.6.1、ggplot2 4.0.5 與 renv 1.3.1。依作者回報，外部測試環境相同。

2026 年 12 月 22 日，外部同學陳楓榆依 README 在全新資料夾重跑，輸出與作者一致，重現測試通過。

以下安裝建議列出最低建議版本。

### 步驟 1：安裝軟體

1. 安裝 Python 3.11 或更新版本。
2. 安裝 R 4.6.1，以符合 renv.lock 的實測版本。
3. 安裝 RStudio（建議，但不是必要）。
4. 解壓縮後進入含有 `BlindBox_Project.Rproj` 的資料夾。下文以 `BlindBox_Project` 為資料夾名稱範例，請依實際位置調整。

### 步驟 2：建立 Python 環境

在 Windows PowerShell 中，先切換到專案資料夾，例如：

```powershell
cd "C:\Users\你的使用者名稱\Desktop\BlindBox_Project"
```

建立虛擬環境並啟用：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

若 PowerShell 不允許啟用腳本，也可以直接使用虛擬環境中的 Python 執行命令：

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

一般情況下，啟用環境後執行：

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

若沒有啟用虛擬環境，後續命令請把 `python` 改成 ` .\.venv\Scripts\python.exe`，例如：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### 步驟 3：先執行 Python 單元測試

在專案根目錄執行：

```powershell
python -m unittest discover -s tests -v
```

應看到 7 個測試通過。測試涵蓋：`k=1` 邊界情況、六款純隨機精確值、六款兌換制精確值、端盒確定性、轉移矩陣機率總和、亂數種子重現，以及非法輸入。

### 步驟 4：Python 計算精確解並執行 10 萬次模擬

```powershell
python python/run_analysis.py --ks 3 4 6 8 10 12 --simulations 100000 --seed 20261221
```

參數說明：

- `--ks`：要測試的款式數量。
- `--simulations 100000`：每個 `k × 機制` 做 100,000 次獨立模擬。
- `--seed 20261221`：固定亂數種子，讓同一環境下可以重現。
- `--tail-tol`：精確分布計算的尾端截斷容許值，預設 `1e-12`。若修改這個值，請同步修改 `R/run_analysis.R` 主程式中的 `tail_tol`。

若只想計算精確解，不執行模擬：

```powershell
python python/run_analysis.py --ks 3 4 6 8 10 12 --no-sim
```

### 步驟 5：檢查 Python 輸出

先確認 `output` 資料夾已產生：

- `python_exact_summary.csv`：精確期望值、標準差、Q95、Q99。
- `python_exact_distribution.csv`：每個抽數的 PMF、CDF 及尚未集齊機率。
- `python_simulation_summary.csv`：模擬平均、標準差、Q95、Q99、平均數標準誤。
- `python_simulation_results.csv`：每次模擬的原始抽數結果。
- `python_simulation_check.csv`：Python 精確值與模擬值的比較。

### 步驟 6：還原 R 套件環境

請保留原始 ZIP，另解壓縮至新資料夾。重跑會更新 output 下的同名檔案。若已完成步驟 1 至 5，請繼續使用剛才的專案資料夾。

安裝 R 4.6.1 後，用 RStudio 開啟含有 renv.lock 的 BlindBox_Project.Rproj。首次啟動需要連網，請保留 .Rprofile、renv/activate.R 和 renv/settings.json。在 Console 執行下列指令，確認套件清單後同意還原。

```r
if (!"renv" %in% loadedNamespaces()) source("renv/activate.R")
renv::restore()
renv::status()
```

renv.lock 固定套件版本，R 本身需另行安裝。作者的原始環境紀錄另存於 records/20261223/evidence/author_windows_R_sessionInfo.txt。若只要核對精確解，可直接使用隨附的 Python 精確摘要與分布 CSV，從此步開始。要重建完整模擬圖，請先完成 Python 模擬。

### 步驟 7：執行 R 獨立計算與交叉驗證

在 RStudio 中：

1. 選擇 `File -> Open Project`，開啟 `BlindBox_Project.Rproj`。
2. 確認 Console 的工作目錄是 `BlindBox_Project` 專案根目錄，而不是 `R` 子資料夾。
3. 在 Console 執行 `source("R/run_analysis.R")`。

也可以在 PowerShell 專案根目錄執行：

```powershell
Rscript R/run_analysis.R
```

R 會重新計算精確分布，並讀取 Python 輸出作交叉比較。請優先檢查：

`output/r_python_exact_comparison.csv`

應有 6 種款式數 × 3 種規則，共 18 組，每組各一列。其中 `exact_match_1e8` 若為 `TRUE`，代表平均數、標準差、Q95、Q99 與共同抽數範圍內的 CDF 差異均通過 `1e-8` 的數值容差。

### 步驟 8：查看 R 圖表

圖表會放在 `output/r_figures/`：

1. `fig01_cdf_k6.png`：六款時三種規則的精確 CDF，並疊加 Python 模擬 CDF。
2. `fig02_tail_k6.png`：六款時尚未集齊的尾端機率，Y 軸使用對數尺度。
3. `fig03_mean_by_k.png`：款式數與理論期望抽數。
4. `fig04_quantiles_by_k.png`：款式數與 Q95、Q99。

## 4. 六款時應有的精確理論結果（核對用）

| 機制 | 期望抽數 | 標準差 | Q95 | Q99 |
|---|---:|---:|---:|---:|
| 純隨機單抽 | 14.700000 | 6.244197 | 27 | 36 |
| 重複兌換制 | 9.036133 | 1.310322 | 12 | 12 |
| 保證完整端盒 | 6.000000 | 0.000000 | 6 | 6 |

注意：模擬的平均數與分位數不會每次都恰好等於精確解。報告時應呈現精確值與模擬估計的差距，並說明模擬標準誤。不要把模擬差異直接當成程式錯誤。

## 5. 建議的結果判讀方式

- 平均數描述長期平均成本，不代表每個消費者會花這麼多抽。
- Q95 是集齊時間的第 95 百分位數；依離散分位數定義，至少 95% 的結果不超過該抽數。
- Q99 表示更極端的長尾風險。
- 純隨機的最後一款等待時間特別長，會讓整體分布右偏。
- 兌換制縮短長尾，但效益取決於「三張重複券立即換一款未擁有款」這個假設。
- 保證完整端盒的零變異是由模型假設決定，不應泛化到沒有完整套組保證的商品。

## 6. 報告中要清楚揭露的限制

1. 假設所有款式等機率；現實商品可能有隱藏款或不同機率。
2. 假設每次單抽獨立；現實整盒配比或批次規則可能不同。
3. 兌換券可以累積，且三張就能兌換任何一款未擁有款；現實活動規則可能不同。
4. 兌換不另收費、不需等待、不受庫存限制；若現實不是如此，須調整成本模型。
5. 端盒假設保證每款各一；不適用於可能重複的中盒。
6. 本研究以抽數為成本，尚未納入售價、運費、交易成本或時間成本。

## 7. 交叉驗證與可重現性注意事項

- 同一個 Python 亂數種子能重現同一個 Python 模擬序列；R 與 Python 不必產生逐筆相同的亂數序列。
- Python 純隨機精確分布用幾何等待時間卷積；R 用已收集款式數的遞推，形成不同演算法的檢查。
- 兌換制兩語言分別建立狀態轉移並計算吸收時間；須核對狀態定義、轉移機率與吸收條件。
- 保留 `requirements.txt`、R `sessionInfo()`、亂數種子、執行指令、CSV 及 Git commit。
- 報告中應說明模型是假設模型，不能把它寫成所有品牌實際盲盒機制的事實。
