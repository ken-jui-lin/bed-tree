# Bed⁺-tree Signature 提早停止

## 實作

原版 Bed-tree 用 4 維 n-gram 特徵排序與剪枝。Bed⁺-tree 在葉節點加上 64 維 Signature，先用它排除候選，再計算精確編輯距離。

Signature 會分別累加查詢與候選兩個方向的 bucket 計數差。對 n-gram 長度 `n` 與編輯距離門檻 `tau`，任一方向的累積差嚴格超過 `n * tau` 就可以停止。兩個累積值只會增加，剛好等於門檻時仍繼續檢查。記憶體版和磁碟版的 Range 與 Top-k 搜尋均使用這個判斷。

## 三版比較

記憶體版 Range Query，編輯距離門檻為 2。單位是毫秒／筆，取三輪平均查詢時間的中位數。

| 資料集 | 原版 Bed-tree | Bed⁺-tree | Bed⁺-tree＋提早停止 |
| --- | ---: | ---: | ---: |
| DBLP 作者（100,000 筆） | 3.212 | 2.889 | 2.167 |
| 合成單字（370,105 筆） | 11.378 | 8.399 | 6.288 |

兩組資料在門檻 1、2、3 的六種設定中，Bed⁺-tree 加上提早停止後縮短約 18% 至 35% 的查詢時間。兩個 Bed⁺-tree 版本的候選掃描數、Signature 淘汰數、精確驗證次數和模擬索引頁數都相同。每次查詢的完整 ID 集合均與 Full Scan 一致。這次量測範圍是記憶體查詢，磁碟查詢時間、實際讀頁數與更新吞吐量另需量測。

- [量測摘要](../results/signature_early_exit_summary.csv)
- [原始三輪量測](../results/signature_early_exit_raw.csv)

## 重跑與驗證

使用 Windows PowerShell 與 MinGW-w64 GCC 8.3.0。比較基準為 [上游提交 767f665](https://github.com/Evian-Chen/Bed-tree-implmentation/commit/767f66536b18c464e83a9e60b50e8a1e7ede92aa)。在上游與本版分別編譯後，從各自的專案根目錄執行同一個 E2 命令，收集三次各自輸出的 CSV。量測時兩個版本交錯、依序執行，DBLP 使用同一份抽樣檔。E2 另用 Full Scan 逐筆檢查查詢結果。

```powershell
.\scripts\build.ps1
.\build\test_all.exe
.\build\test_paged.exe
New-Item -ItemType Directory -Force build/measurements | Out-Null
.\build\bench.exe e2 --data data/words_syn.txt --taus 1,2,3 --seed 7 --qcount 100 --reps 1 --out build/measurements
```

DBLP 輸入採用 [公開的 HS-Tree 研究資料存檔](https://github.com/TsinghuaDatabaseGroup/Similarity-Search-and-Join/blob/0fba32f030ca9e466d1aed9d3c7dcf59ea3e88dc/hstree/release/data.tar.gz) 中的 `data/author.data`。用 Python 按原順序去除空行及重複資料，再用 `random.Random(7).sample(lines, 100000)` 不放回抽樣，使用 LF 換行。重跑 E2 時把 `--data` 指向這份抽樣檔。抽樣檔 SHA-256 為 `2892FF254C8A591169CED4B101D10802E9B58308C58A94AEB977ABD5D66E3F78`。
