# Bed⁺-tree Signature 提早停止

## 實作

原版 Bed-tree 用 4 維 n-gram 特徵排序與剪枝。Bed⁺-tree 在葉節點加上 64 維 Signature，先用它排除候選，再計算精確編輯距離。

Signature 會分別累加查詢與候選兩個方向的 bucket 計數差。對 n-gram 長度 `n` 與編輯距離門檻 `tau`，任一方向的累積差嚴格超過 `n * tau` 就可以停止。兩個累積值只會增加，剛好等於門檻時仍繼續檢查。記憶體版和磁碟版的 Range 與 Top-k 搜尋均使用這個判斷。

## 三版比較

記憶體版 Range Query，編輯距離門檻為 2。單位是毫秒／筆，取三輪平均查詢時間的中位數。

| 資料集 | 原版 Bed-tree | Bed⁺-tree | Bed⁺-tree＋提早停止 |
| --- | ---: | ---: | ---: |
| DBLP 作者（100,000 筆） | 3.212 | 2.889 | 2.167 |
| IMDb 電影片名（100,000 筆） | 3.048 | 3.232 | 2.217 |
| IMDb 演員姓名（100,000 筆） | 7.482 | 8.362 | 6.172 |
| UniProt Swiss-Prot（10,000 筆） | 0.155 | 0.250 | 0.145 |
| 合成單字（370,105 筆） | 11.378 | 8.399 | 6.288 |

相較原本的 Bed⁺-tree，DBLP 與合成單字在門檻 1、2、3 的查詢時間縮短約 18% 至 35%。IMDb 片名、IMDb 演員姓名和 UniProt 在三個門檻的中位數也較低。門檻 2 時，片名縮短約 31%，演員姓名縮短約 26%，UniProt 縮短約 42%。在同一組 UniProt 測試，提早停止版與原版 Bed-tree 的時間相差約 0.011 毫秒／筆。各設定的三輪量測範圍見摘要。

兩個 Bed⁺-tree 版本的候選掃描數、Signature 淘汰數、精確驗證次數和模擬索引頁數都相同。每次查詢的完整 ID 集合均與 Full Scan 一致。量測範圍為記憶體 Range Query，磁碟查詢、更新吞吐量、Top-k 與 Join 另需量測。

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

### IMDb 與 UniProt

補測使用 [IMDb 非商業資料](https://data.imdb.com/non-commercial-datasets/) 和 [UniProt 官方下載服務](https://www.uniprot.org/help/downloads)。IMDb 從 `title.basics` 取電影的主要片名，從 `name.basics` 取主要職業含 `actor` 或 `actress` 的姓名。UniProt 取 Swiss-Prot 已審查、長度至多 2,000 的序列。每份資料個別去重、排序，再用固定種子打亂。E2 分別取 IMDb 片名與演員姓名各 100,000 筆，以及 UniProt 10,000 筆。每個門檻產生 100 筆固定種子的查詢。

```powershell
curl.exe -fL 'https://datasets.imdbws.com/title.basics.tsv.gz' -o data/title.basics.tsv.gz
curl.exe -fL 'https://datasets.imdbws.com/name.basics.tsv.gz' -o data/name.basics.tsv.gz
curl.exe -fL 'https://rest.uniprot.org/uniprotkb/stream?compressed=true&format=fasta&query=reviewed%3Atrue' -o data/uniprot_sprot.fasta.gz
python scripts/prepare_supplementary_datasets.py --imdb data/title.basics.tsv.gz --imdb-names data/name.basics.tsv.gz --uniprot data/uniprot_sprot.fasta.gz
New-Item -ItemType Directory -Force build/measurements/imdb,build/measurements/actors,build/measurements/uniprot | Out-Null
.\build\bench.exe e2 --data data/imdb_movies.txt --limit 100000 --taus 1,2,3 --seed 7 --qcount 100 --reps 1 --out build/measurements/imdb
.\build\bench.exe e2 --data data/imdb_actors.txt --limit 100000 --taus 1,2,3 --seed 7 --qcount 100 --reps 1 --out build/measurements/actors
.\build\bench.exe e2 --data data/uniprot_protein.txt --limit 10000 --taus 1,2,3 --seed 7 --qcount 100 --reps 1 --out build/measurements/uniprot
```

前版二進位檔使用同一份已整理的資料及相同參數。重複執行時請為每輪指定不同的輸出目錄，以保存個別結果。官方資料更新後，抽樣內容會隨之變動。

本次整理後的完整輸入檔 SHA-256：

- `imdb_movies.txt` · `55208BED4820E09CD15E22969D6443347BA16083710CBEC873C004FDA0ED78CD`
- `imdb_actors.txt` · `E0C05073EA09EBA7DC6A09D4D98716526DE9BD3F551B0BBA0E82F543DB0FCF67`
- `uniprot_protein.txt` · `180C42457DFDC044DDAF7377B7818CB08EA75B425B368447ABAD5C1FB60719AE`
