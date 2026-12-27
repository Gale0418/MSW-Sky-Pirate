# 十三港專屬船、分層與可動砲台

## 2026-10-21：T0／T1同骨架稽核（未通過）

主人明確補充T0與T1是同型船換皮，小平台也必須共用位置/高度/尺寸。前述單船組裝檢查未驗此契約，不代表同骨架通過。兩位Luna與root完成14船來源/原生配準稽核：砲台尺寸相同但13船落點相對T0偏移，最大107.47 FHD參考像素；前殼alpha128外框與桅層配準不同。平台語義邊界仍為估讀，未冒稱像素精準。

本輪是稽核結果，沒有將現役船改到共同骨架；只修red來源SHA256記錄。需以同一殼體與平台母板重新標定/重畫，再配準雙桅與砲台，不能逐船挪平台來配炮。[正式量表與限制](../MissionCenter/evidence/2026-10-21/fleet-same-hull-audit/README.md)。

## 2026-10-21：前船殼遮擋校正（目前版本）

依舊船參考抬高十四船前側船殼，遮住大部分甲板與人物下半身；桅杆實際腳底保留在甲板中央，不因可見木板縮窄再次漂移。赤帆以 image 重畫後殼成窄甲板，平台保留承托砲座的寬度，按新畫布/平台頂面校正砲位及整船視覺高度，走路與碰撞不變。

十四張含人物組合圖經root與Luna複查，56筆四相位探針固定殼/桿位置穩定；赤帆20筆自然動畫樣本帆/尾各四資源。小風帆的疑似缺桿已用真鍵盤移開人物反證，未重畫正確桅杆。208 tests／21 subtests，LSP零錯誤警告，Maker最後build/runtime零Error/Warning。未採用v4的上傳資源已刪，原圖轉存驗收證據。

[實機圖](../MissionCenter/evidence/2026-10-21/hull-occlusion-correction/red-live-final.png)／[收據](../MissionCenter/evidence/2026-10-21/hull-occlusion-correction/verification-summary.json)。PC單人；14張組合圖不等於56張逐幀截圖，本輪未重畫整船商店縮圖，未發布。遊戲保留赤帆號測試場，背景、人物及0.15秒動畫已還原。

## 2026-10-21：甲板深度中央線再校正（目前版本）

主人用紅線澄清桿腳應落在兩側船舷之間木甲板中央，上一輪「同基線／避砲位」不足。十四船共移桅杆與帆的原生位置，潮尾另往左移避免主桿陷入船尾彎舷；圖片、縮放與人物走路高度不變。

14張裸甲板、14張組裝圖與56筆四相位桿腳探針留證；錯取欄頂的前兩份量表已作廢，採root實機木地板定界。赤帆回歸測試舊版先失敗，修正後208 tests／21 subtests通過；LSP零錯誤警告，最後Maker build/runtime零Error。沒有把亞像素投影誤差冒稱美術精度。

[目前實機圖](../MissionCenter/evidence/2026-10-21/deck-center-correction/red-live-final.png)／[本輪收據](../MissionCenter/evidence/2026-10-21/deck-center-correction/verification-summary.json)。PC單人；未改縮圖或PNG，未發布。下方上一輪記錄保留為歷史。

## 2026-10-21：固定單張桅杆與帆球逐幀修正（目前版本）

依主人更正，帆角球直接由船帆四張圖繪製，船桿只用一張固定圖；取消獨立帆球方案。現役新增10張固定桿與16張帆圖，其他既有合格帆沿用並複查。兩桿腳底對齊、桅帆整組移至甲板中線；五船另做原生等比例縮小，避開砲台平台，星航號前桿改近主桿。走路與碰撞高度不動。

三位Luna獨立看14船各四幀共56張；小風帆主桿腳被人物遮擋，真鍵盤走開後補拍確認接觸甲板，P2關閉。行商號20連續樣本記錄到固定桿1資源／1位置，帆與焰尾各4資源。207 tests／21 subtests通過，mLua LSP零錯誤警告，Maker最後build零Error（只有Info）、runtime零Error／Warning。

[驗收收據](../MissionCenter/evidence/2026-10-21/mast-sail-audit/verification-summary.json)與[逐幀報告](../MissionCenter/evidence/2026-10-21/mast-sail-audit/README.md)。本輪未重畫既有商店縮圖，未驗手機／多人；未commit、push或發布。Maker留行商號新測試場，背景與0.15秒動畫時鐘已還原。

## 2026-10-21：人物站位與全船逐幀複驗（目前修正版）

主人以赤帆直舷、蝸殼對不齊與人物腳懸空提出反例，前次完成紀錄保留為歷史。這輪用三組 Luna 逐張看全14船四相位與左右實走，共84張；修正視覺甲板高度與平台TOP接點，走路碰撞高度不動。五船後殼透過image重畫，其餘沿用V2素材做原生配準，maple前殼恢復比例，leafre/edelstein/herbtown後層收腹。商隊透明底與飛翼後殼露片在複驗抓到後再修並重拍，最後未見可定位P1。

207 tests／21 subtests、兩mLua LSP零錯誤警告，最後Maker Play/Build零Error。四相位定格與左右短走不等於所有連續動畫時刻；未驗手機/多人，本輪未重新生成既有V2商店縮圖。見[本輪收據](../MissionCenter/evidence/2026-10-21/fleet-frame-qa/verification-summary.json)與[逐張報告](../MissionCenter/evidence/2026-10-21/fleet-frame-qa/README.md)。

## 2026-10-20：V2 固定船體與活動部件（歷史基線）

主人以實機整船抖動、預覽未換與砲台浮空提出反例，因此下方 V1 完成紀錄保留為歷史，不能作為目前版本的驗收依據。「平整」只指前方小平台頂面，後船舷與船殼保留透視曲線。

- 14 艘全數改為固定前殼、固定船桿、固定後殼／船底；帆面、焰尾與齒輪機構各自播放四幀。船體不再逐幀替換。共 120 張現役原始 PNG，以 image 逐張生成或原始位元組複製，配準只用原生 Transform，沒有程式裁切或修改 PNG。
- 前到後：前殼5 → 人物4 → 船桿3 → 帆／小機構2 → 前砲座1 → 砲管0 → 後砲座-1 → 後殼／船底-2 → 焰尾-3。人物走路與碰撞高度不變。
- 全船砲台放大至 turretScale 0.38，以各船平台頂面和實載砲座底腳校準。固定軸、朝左鏡像、0～75 度顯示限制與獨立朝下彈道沿用；砲彈維持 12 world units/sec 的固定速度。
- 13 港題材與各自帆形保留；楓葉號改為獨立楓葉帆，移除無附著的額外旗子。飛翼號移除重複骨架、緞帆號移除懸空小旗，齒輪號機構移至不被前殼遮住的位置。三組 Luna 靜態原圖／實機檢查後，再由主代理整合修正。
- 船艙管理標題左側新增「戰鬥測試」，原外部左上角入口刪除。選單支援 14 船與 1～16 怪；預覽及船店／船艙共用的新縮圖已更新。實際 ButtonClickEvent 路徑確認開選單時收起船艙，單怪戰鬥勝利後可返回原港。
- 全 14 船連續 32 樣本的固定件資源／位置保持穩定，帆與焰尾各觀察到四個 RUID；原型船殼／平台連續截圖像素一致。最後單怪重開取得 33 個活怪中心樣本，0 個落入保守船界；這不是所有怪種的完整外框碰撞驗收。
- 清除 FleetV1 的 140 張退休 PNG、127 筆無引用 V1 RUID，另刪 12 筆無引用 V2 中間稿資源。仍用作新版前殼的 13 筆 RUID 保留；新版 bow 與舊來源逐位元組一致。歷史來源 JSON 保留。另有四筆早期縮圖上傳未留下 RUID，帳號清單未能找回，因此沒有猜測刪除。
- 清理後完整測試 207 passed、21 subtests passed；七份 mLua LSP 0 errors／warnings。Maker 最後新開機 runtime 0 Error，實際呼叫現行三參數砲座校準方法成功。Build 面板仍保留 13:59:42 舊兩參數方法錯誤兩筆及舊 UIMode warning 一筆，refresh／重開 Play 沒有清除此歷史桶，故不宣稱 Build 歷史清空。診斷探針誤用 clientBattle／bounds 欄位的錯誤另留證，修正探針後最後戰鬥／退出 runtime 0 Error。

現役素材與上傳 RUID 見 [FleetV2](../Assets/Ships/Layers/FleetV2/uploaded-ruids.json)；[驗收收據](../MissionCenter/evidence/2026-10-20/fleet-v2/verification-summary.json)、[十四船畫面與實機日誌](../MissionCenter/evidence/2026-10-20/fleet-v2/final-evidence.json)、[船艙入口](../MissionCenter/evidence/2026-10-20/fleet-v2/ship-hold-entry.png)。Maker 已退出測試、回 Orbis 並停止。手機、多人、M／L／XL 與高階船仍未驗收；未宣稱像素完美，未 commit／push／發布，M1 生命週期不變。

## 2026-10-20：V1 歷史三層船隊紀錄（已被 V2 取代）

目前 14 艘船以核准的羽翼號模板重畫完成，保留各港在地題材。以下歷史章節中的舊檔名、舊圖層與獨立引擎／齒輪方案已被本版取代。

- 共 140 張原始 image 工具 PNG；每船 rear 4 幀、mast 4 幀、front 1 張與完整商店縮圖 1 張。rear/mast/front 使用同一個 0.15 秒時鐘；前殼共用四槽，帆布、焰尾與齒輪號指示器變化，船身與砲位固定。沒有程式裁切、縮放、去背、改像素或合成 production PNG。
- rear 保留平直遠舷、低甲板、實心小砲位與船尾引擎；mast 獨立；front 遮住人物下半身及桅腳。生成畫布差異、桅距與端點以原生 Transform／pivot／PPU 校準。人物走路高度維持原設定。
- 使用核准的 115% 整體砲台；共同畫布砲位為 (522,645.25)、turretScale 0.345。十四艘實機皆觀察到四幀，砲座底腳與保守船界漂移 0，左右鏡像砲位及 0～75 度顯示限制通過。
- 兩位獨立分身逐張複查原圖與最終十四艘靜態組裝截圖；修復桅帆混入船身、相位縮放偏移、桅腳穿底、後船體多餘近舷與前殼遮引擎。靜態畫面檢查與 root 的動態數值探針分別留證，未把單張截圖冒稱四幀 native 逐張驗收。
- 刪除 75 張舊船圖／拒用草稿與 88 筆舊 sprite 資源；有效腳本、模型、UI、地圖對這些舊 RUID 皆為 0 引用。保留三張核准母圖及歷史提示詞／資產來源 JSON。
- 清理後完整 Tests：205 passed、21 subtests passed；mLua LSP 0 diagnostics。Maker 最終 build/runtime 均 0 Error；保留舊 UIMode build warning 1 筆及試射場切船暫時 reset fallback warning 2 筆。實際戰鬥砲擊命中誤差 0；凍結 active 私人場景測 99 個避船樣本，0 重疊；試射場緞帆號 1 發／1 命中。測試 session 已清空、背景／角色還原，Maker 回 Orbis edit。

目前素材以 [FleetV1](../Assets/Ships/Layers/FleetV1/production-plan.json) 與各船 manifest／uploaded-ruids 為準；[最終驗收摘要](../MissionCenter/evidence/2026-10-20/fleet-v1/verification-summary.json)、[實戰畫面](../MissionCenter/evidence/2026-10-20/fleet-v1/battle-final.png) 與 [十四艘實機清單](../MissionCenter/evidence/2026-10-20/fleet-v1/native-final-captures.json) 可供回查。

限制：本輪只驗 PC 單人，手機／多人未驗；放大原圖仍可能看到極細生成彩邊，沒有宣稱像素完美。未外部 CodeRabbit、commit、push 或發布；專案 M1 與高階 M／L／XL 的既有規劃不在本切片結案範圍。

## 2026-10-19 歷史紀錄（以下不代表目前驗收狀態）

---


日期：2026-10-19。此紀錄追蹤本次改裝，不代表 M1 或高階 DIY 砲台全部完成。

## 已採用的規格

- 13 港各販售自己的唯一 T1；起始小風帆仍保留，所以船庫共有 14 種。已持有船可在港選用，不受當港貨架限制。船店每頁五張，以 Q／E 翻頁；只在船店顯示時接收，試射場另用 Q／E 切船。
- 原有四艘 T1 的 ID、價格與能力保留；新增九艘使用 50,000 G 的中性 T1。購買規則由 Server 驗證，不能只靠 UI 藏卡片。
- 五艘舊圖去除烘焙砲台；九艘新船一開始就保留空甲板。14 艘使用各自船圖、前船舷與像素砲位。當前全為 T0／T1 的 S 級砲位。
- 層次由前至後：前船舷 → 本機登船人物 → 固定砲座／旋轉砲管 → 船身。正式船同一 SortingLayer 中採前舷 10、人物 3、砲台 1、船身 0；人物原設定在離船／離圖／結束時還原。試射場為避免模板地板遮船，採前舷10、人物5、砲座4、砲管3、船身2。
- 砲管繞耳軸顯示 0～75 度，左右鏡像，不轉入甲板。下方敵人的直線彈道從真實砲口飛出，方向獨立於砲管顯示限制。正式傷害、賞金與 Server 排程沿用原流程。
- 每船四幀排氣，齒輪號另有固定輪軸的原生連續旋轉。原四幀齒輪於像素 QA 發現循環跳動，已停用；替代四分圈圖因對稱假停轉而不採用。動畫為分離部件，不平移船身或砲位。排氣四張等大畫格以共用縮放和支點播放，不是把整張船圖抖動當動畫。旗帆／翼帆本身的逐幀變形尚未製作。

## 船款與在地題材

| 港口 | 船款 | 風俗／特產與普通怪題材 |
| --- | --- | --- |
| 楓之島 | 蝸殼號 | 入門木船、普通蝸牛殼的螺旋護舷、楓葉旗 |
| 魔法森林 | 森芽號 | 樹屋、菇頂、藤蔓與綠水靈液的魔法塗層題材 |
| 維多利亞港 | 緞帆號 | 港口帆繩、肥肥緞帶的繫帶與帆邊 |
| 耶雷弗 | 羽翼號 | 騎士港口的白羽輪廓、提諾硬羽毛的輕帆題材 |
| 瑞恩 | 雪港號 | 穆魯毛球纖維感、保暖毛氈帆與冰港色彩 |
| 天空之城 | 星航號 | 星光精靈星星碎片題材、星盤導航與雲紋 |
| 玩具城 | 齒輪號 | Chronos 齒輪、玩具熊棉花題材及發條機關 |
| 納希沙漠 | 行商號 | 沙漠商隊織棚、容器與染色布，蠍刺只作造型研究，不冒充船殼材料 |
| 靈藥幻境 | 藥露號 | 竹木、桔梗草藥與工坊藥瓶；濃縮液是加工品，不當怪物原始掉落 |
| 神木村 | 飛翼號 | 紅飛龍翼膜帆、鱗片護舷，木枝為當地木工風格 |
| 緋紅天空碼頭 | 赤帆號 | 龍騎士港口的旗帆與護板工藝；普通 PQ 怪特色掉落證據不足，不借用 Boss 的 Sky Scale |
| 埃德爾斯坦 | 磁核號 | 巡邏機器人記憶晶片、鉚釘與機械工坊 |
| 水世界 | 潮尾號 | 海馬尾螺旋飾、加工海豹皮帆與海洋編繩；已移除無來源依據的珊瑚主題 |

普通怪與物品的原作關聯只供美術題材，沒有因此新增本專案的怪物掉落或造船消耗配方。各版本物品名稱可能不同，以本地商品表及下方對照來源為依據。

## 來源對照

- [普通蝸牛綠殼](https://maplestorywiki.net/w/Green_Snail_Shell)、[綠水靈液](https://maplestorywiki.net/w/Squishy_Liquid)、[緞帶肥肥](https://maplestorywiki.net/w/Ribbon_Pig)。只取普通怪，排除同物品頁可能列出的首領。
- [提諾等普通怪硬羽毛](https://maplestorywiki.net/w/Stiff_Feather)、[穆魯毛球](https://maplestorywiki.net/w/Muru%27s_Furball)、[星光精靈](https://maplestorywiki.net/w/Star_Pixie)。
- [齒輪](https://maplestorywiki.net/w/Cog)、[玩具熊棉花](https://maplestorywiki.net/w/Teddy%27s_Cotton)、[蠍刺](https://maplestorywiki.net/w/Scorpion_Sting)。
- [桔梗](https://maplestorywiki.net/w/Bellflower)、[百年桔梗](https://maplestorywiki.net/w/100-Year-Old_Bellflower)、[紅飛龍](https://maplestorywiki.net/w/Red_Wyvern)、[巡邏機器人記憶晶片](https://maplestorywiki.net/w/Patrol_Robot_Memory_Chip)。
- [海馬尾](https://maplestorywiki.net/w/Sea_Horse_Tail)、[海豹皮](https://maplestorywiki.net/w/Seal_Skin)、[龍騎士](https://maplestorywiki.net/w/Dragon_Rider)。海豹皮屬加工題材，Sky Scale 為 Boss 材料而未採用。
- 專案內商品來源與限制另見 GreatVoyageCommodityCatalog、現役港貨整理與 port-material-audit-20261010；它們不是原生掉率表。

## 美術檔案與提示詞集

採用內建 ImageGen。素材位於 Assets/Ships/；active 的每船 hull／foreground RUID、像素砲位及動畫清單以 regional-fleet-metadata.json 為準。九新船為 *-unarmed-v2.png；神木／水世界採材質修正的 v3。前景為 *-front-v2.png，舊五船沿用原有 front-v1。S 砲台沿用 Assets/Cannons/cannon-s-*-v2.png。原圖與未採用草稿皆保留，不覆蓋。

提示詞共用規格：楓谷風格粗輪廓遊戲船圖、左船首／右引擎、小型 T1、透明背景、空出左側甲板，不畫砲台或人物；依上表的在地素材分別產圖。舊船移除整座砲台與砲座、補回木甲板，其餘帆棚／引擎／裝飾維持。前景拆件只保留近側船殼與船舷，移除甲板、後船舷、帆桅與上方裝飾，保持原畫布位置。神木修正為紅飛龍翼膜帆與鱗片；水世界修正為海馬尾與縫製皮帆。

四幀提示詞：同一金色齒輪在四個等分格繞固定輪軸旋轉，或同一固定噴口的四種藍色排氣形狀；透明背景、沒有船身、文字、分隔線。原始 strip 與正規化的 512×512 畫格保存在 Assets/Ships/Animations/。排氣依實際各段邊界切分並統一噴口，不假設生成器天然提供等寬畫格。

## 驗證

- 本機 Python 3.12 執行完整 Tests：142 passed，21 subtests passed。Python 3.11 因既有測試使用 PEP 701 f-string 語法而無法收集，不視作程式回歸。測試依賴僅放在 Codex 的暫存 target 目錄，沒有改專案依賴。
- 七份變更 mLua LSP：0 errors／warnings。
- Maker：14 艘逐一通過試射場下方命中、固定砲座、圖層與動畫檢查；正式甲板 14 艘、左右鏡像、真實砲口、離場清理及人物排序還原通過。快速換船曾發現動畫 Configure 等待後把舊實體插入新清單，已用先失效序號、每代獨立清單與等待後再驗序號修復；有界快速換船及動畫連續 Configure 已通過。建置目前 0 Error，保留一筆舊 UIMode 唯讀欄位警告；來源值已用 ModelBuilder 移除，實機確認引擎自動給 World 模式。
- 前一探針因將 Vector3.Magnitude 方法誤作屬性而失敗，屬探針問題；診斷另存，最後以座標差核對固定砲座。

驗證原始日誌與探針：[MissionCenter 收據](../MissionCenter/evidence/2026-10-19/regional-fleet/checkpoint.md)。失敗診斷另外保留，不算正向通過證據。

## 操作與剩餘界線

Maker 的 map_cannon_test_range：Q／E 切船、F 單發、B 自動射擊、T 移動靶、G 下方靶、R 重置。只計本機命中，不計賞金或船損。

主觀美術、前舷邊界是否自然、手機觸控及多人畫面仍需主人檢視；不能以邏輯探針宣稱像素完美。M／L／XL 個別造型、更多砲管、高階船、多砲塔及 0.12 秒正式射擊排程保留後續。沒有 git commit／push 或世界發布。

## 同日像素級複檢更新

兩位獨立 Luna 分身實際檢視原始透明素材、14 艘 Maker 截圖、左右 0／75 度與四幀定格。砲座未見需立即重繪的接縫／硬裁切／雙砲殘影。動畫第一輪抓到齒輪循環倒跳約 94 度與排氣尺寸脈動過大；新版排氣以 ImageGen 修圖，5 張上傳素材及提示詞記於 Assets/Ships/Animations/pixel-qa-v2-resources.json。

排氣 v2 的 alpha≥128 寬度為312／324／338／315 px，面積最大最小比約1.18，噴口尖端共同對齊(64,256)。齒輪採輪軸置中單張、每秒36度原生旋轉；四槽共用同一RUID以保留既有載入介面，不宣稱四張不同齒輪畫格。原生旋轉會連同貼圖高光旋轉，屬目前2D風格取捨。

報告與實機收據見 [像素級驗收](../MissionCenter/evidence/2026-10-19/pixel-qa/checkpoint.md)。手機與多人仍未驗收；沒有宣稱像素完美。

## 同日 v3 砲台換裝

14 艘共用新版固定砲座與旋轉砲管，整座預設鏡像朝左；砲座只依船艏朝向反轉，索敵時只有砲管換向與抬升。重新校準固定軸與炮口，保留 0～75° 顯示射角及朝下實際彈道；詳見 [v3 metadata](../Assets/Cannons/cannon-s-v3-metadata.json)。5 張 v1／v2 舊 PNG、舊校準資料與兩個舊 sprite RUID 已刪除，production／model 無殘留舊引用。

正式船景 14 船、左右水平／75°、固定軸與炮口座標、隨船鏡像還原及實際空戰炮擊已驗證；162 tests／21 subtests 通過。像素複驗的白色遮蔽經單一變因背景關閉對照，確認來自天空模板雲層；原場景背景已還原。未改背景設計，手機及多人未驗。見 [像素 QA](../MissionCenter/evidence/2026-10-19/cannon-v3/QA.md) 與 [驗證收據](../MissionCenter/evidence/2026-10-19/cannon-v3/verification-summary.json)。


## 同日修正：砲座前後拆層

依主人標記的遠側支架遮擋反例，砲座已拆成固定後座、旋轉砲管、固定前座／金色軸蓋。正式甲板順序為 hull0 → rear1 → barrel2 → frontBase3 → avatar4 → shipForeground10；試射場則 hull2 → rear3 → barrel4 → frontBase5 → avatar6 → shipForeground10。前後座只依船艏鏡像，砲管獨立索敵；沒有把整組砲座跟著敵人翻面。

後座校準為左下來源像素(549,619)、等比0.87，前軸仍為(524,573)。合併砲座PNG與RUID已退休刪除，核准母圖留作參考；現役素材與RUID以Assets/Cannons/cannon-s-v3-metadata.json為準。163 tests與21 subtests通過，三修改腳本LSP 0 errors／warnings；Maker正式14船、左右0°／75°與下方角度、兩固定socket及砲口幾何驗證通過。四張native實圖由Luna像素複查通過，詳見MissionCenter/evidence/2026-10-19/cannon-v3/split-QA.md。靜態圖沒有驗到人物與砲台實際交疊，人物層序另由native renderer probe確認。
