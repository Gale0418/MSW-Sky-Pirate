# 砲台試射場與 S 級砲台

> 同日後續已安裝 v3 砲台並依主人要求刪除下述 v1／v2 舊圖片與舊 sprite RUID；本文檔名與數值保留作歷史驗證紀錄。現行素材／軸心／鏡像規格見 [v3 metadata](../Assets/Cannons/cannon-s-v3-metadata.json)，實機驗收見 [v3 收據](../MissionCenter/evidence/2026-10-19/cannon-v3/verification-summary.json)。


> 後續同日已完成 14 艘現役船的 S 砲台安裝與 13 港 T1 擴充，最新狀態見 [地方船隊紀錄](GreatVoyage-Regional-Fleet-20261019.md)；本文保留最初 S 級切片驗證。

日期：2026-10-19。這是可玩的開發用試射切片，不代表完整 DIY 武裝、四尺寸美術或正式船艦改裝已完成。

## 主人確認的設計

- 砲位與固定砲座分 S／M／L／XL；同尺寸共用砲座並替換相容砲管。不能把大型武器塞進小砲座。
- 尺寸越大，輪廓與支撐結構越厚重；等級越高，裝飾、機械細節及砲管種類越豐富。其他尺寸各自設計，不以放大 S 圖取代。
- 美術流程先畫整座，再由同一張拆出固定砲座及旋轉砲管。當前 S 圖為短胖、粗輪廓、簡單色塊。
- 各砲位分別保存支點、砲口與射角。當前範例砲管只顯示水平至仰角 75°，左右以鏡像換向，砲座不轉動。
- 視覺射角與實際彈道分開：目標在下方時，砲管停在水平，砲彈仍從目前砲口沿固定直線飛往真正目標。

## 操作

在 Maker 開啟 `map_cannon_test_range` 後按 Play。地圖維持 MapleTile 0，沿用官方模板的地形與 foothold，沒有更動既有港口或甲板。

| 按鍵 | 操作 |
| --- | --- |
| F | 單發；等砲管到達容許角度及冷卻結束後射擊 |
| B | 開啟／停止自動射擊，當前間隔 1 秒 |
| T | 固定靶／移動靶切換 |
| G | 下方靶／一般固定靶切換 |
| R | 清除在途彈、計數、移動與連射狀態 |

試射只在本機生成展示物件及命中計數，不呼叫賞金、船損、交易或存檔寫入。既有帳號管理仍會依原本流程啟動；此處沒有新增獎勵入口。

## 素材與程式

- `Assets/Cannons/cannon-s-assembled-v2.png`：完整設計。
- `Assets/Cannons/cannon-s-base-v2.png`：砲座；RUID `6320a3904e014e8fb6822e7439e7df55`。
- `Assets/Cannons/cannon-s-barrel-v2.png`：砲管；RUID `d6e4e142d929465ea9ea60acfbc6220d`。
- `Assets/Cannons/cannon-s-v2-metadata.json`：對位、砲口與縮放校準。
- `GVCannonTurret`：可重用的本機固定底座／旋轉砲管控制器；模型為原生元件，生成後才掛腳本。
- `GVCannonTestRange`：僅在玩家所在測試圖啟動，管理輸入、靶、投射物、固定鏡頭與清理。

使用內建 ImageGen。產圖規格：完整 S 級短胖楓谷風側視砲台、透明背景、粗描邊、簡單陰影、砲管朝右；再分別移除砲管或砲座，保留原設計並補齊遮蔽面。生成拆件仍有比例／位置漂移，因此以個別像素支點與相對縮放校準，並未假設兩張 PNG 天然對齊。早期細長 v1 素材未接入遊戲。

## 驗證與限制

兩支腳本本地 LSP 診斷為 0 Error／Warning。Maker 最終 build 72 筆均為 Info；已執行固定靶 F 鍵試射、移動靶、下方靶、左右射角、固定砲座位置、重置、銷毀回收與重新進場驗證。

最終完整探針 17 筆紀錄均為 Info，包含：

```text
[VRF] verify moving shots=1 hits=1
[VRF] verify below angle=0.0 hits=2
[VRF] verify upper limit=75.0
[VRF] verify left below facing=-1 angle=0.0
[VRF] verify reset and cleanup passed
[VRF] verify reentry passed
```

證據位於 `MissionCenter/evidence/2026-10-19/cannon-range/`。初期探針的自動追蹤干擾與重新進場冷卻計時問題另存診斷紀錄；最終探針會暫停場地控制後測極限角，並有界等待重新進場。

未驗收：主人主觀美術與砲管支點外觀、手機操作、多人實機；當前快捷鍵介面以 Maker／PC 為主。此版本未安裝到正式航行船上，也未實作 M／L／XL、砲管選單、多砲塔獨立索敵、0.12 秒速射或 Server 正式傷害。後續沿用此控制器與尺寸契約擴充。


## 同日修正：砲座前後拆層

依主人標記的遠側支架遮擋反例，砲座已拆成固定後座、旋轉砲管、固定前座／金色軸蓋。正式甲板順序為 hull0 → rear1 → barrel2 → frontBase3 → avatar4 → shipForeground10；試射場則 hull2 → rear3 → barrel4 → frontBase5 → avatar6 → shipForeground10。前後座只依船艏鏡像，砲管獨立索敵；沒有把整組砲座跟著敵人翻面。

後座校準為左下來源像素(549,619)、等比0.87，前軸仍為(524,573)。合併砲座PNG與RUID已退休刪除，核准母圖留作參考；現役素材與RUID以Assets/Cannons/cannon-s-v3-metadata.json為準。163 tests與21 subtests通過，三修改腳本LSP 0 errors／warnings；Maker正式14船、左右0°／75°與下方角度、兩固定socket及砲口幾何驗證通過。四張native實圖由Luna像素複查通過，詳見MissionCenter/evidence/2026-10-19/cannon-v3/split-QA.md。靜態圖沒有驗到人物與砲台實際交疊，人物層序另由native renderer probe確認。
