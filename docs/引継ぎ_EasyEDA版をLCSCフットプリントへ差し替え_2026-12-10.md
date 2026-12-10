# 引継ぎ：EasyEDA Pro版のフットプリントをLCSC公式品へ差し替える（2026-12-10）

ブランチ `claude/r5-ovp-switch`、対象 `spark/usb-jtag-r5-loadsw/`（r5l）。ここまでの経緯と結果は `docs/r5l発注前チェックと修正の記録_2026-12-10.md`。**開発の正本はKiCad。EasyEDA版はコンテストの要件のための写しで、KiCad正本と発注データ（`order/`）は変更しない。**

## 1. やること（ユーザー決定：案1）

EasyEDA版は、KiCadのフットプリントをそのまま取り込んでいるため、EasyEDAが出す部品座標（`easyeda/order-easyeda/r5l-easyeda-pnp.csv`）の回転が、26部品で発注用CPL（`order/jlc-cpl.csv`）と違う（KiCadとLCSCで「0°の向き」の定義が違うため）。EasyEDA版の部品を、**LCSC公式のデバイス／フットプリントへ差し替え**、EasyEDAの座標出力がそのまま発注に使える状態にする。

- 範囲：まず回転がずれる26部品で方法を確立し、その後PCBAの145部品へ広げる（J3、DNP 9部品、取付穴6個は対象外）。
- 完了条件：
  1. 差し替えた部品のパッドとネットの対応が、KiCadと一致（ピン機能で一致。番号ではない。下の3章）。
  2. 配線がすべてパッドにつながる（未配線0）。基板DRC違反0、回路図DRC致命的0。
  3. EasyEDAの座標出力（位置・回転）が `order/jlc-cpl.csv` と一致（許容：位置0.05mm、回転一致）。
  4. EasyEDAのBOMが `order/jlc-bom.csv` と一致（現状でも一致済み）。
  5. `.epro2`、`final-checks.json`、`order-easyeda/` を更新し、照合結果を `easyeda/README.md` に記録。

## 2. 環境の準備（新しいPC）

1. EasyEDA Pro（このPCは V3.2.149）。
2. 公式 EasyEDA API Skill：`https://github.com/easyeda/easyeda-api-skill/releases/latest/download/easyeda-api-skill.zip` を展開し、`easyeda-api/` を `~/.claude/skills/easyeda-api/` へ。`npm install`（依存は `ws` のみ）→ `npm run server`（127.0.0.1:49620、ローカル専用）。ダウンロード前にユーザーの許可を取ること。
3. EasyEDA Proの「Advanced → Extensions Manager」で **Run API Gateway（作者 JLCEDA）** をインストール。「Installed → Run API Gateway → Config」で **Allow interactive with external** をオン。「Advanced → API Gateway → Reconnect」。`curl http://127.0.0.1:49620/health` が `edaConnected:true` になれば接続済み。
   - このPCでは、画面中央に別アプリの常に手前のウィンドウがあり、EasyEDAのダイアログが隠れた。EasyEDAを2台目のモニターへ移して操作した。
4. 実行：`python spark/easyeda_call.py <script.js> <out.json>`（日本語・中国語を含む出力は `PYTHONIOENCODING=utf8` を付ける）。

## 3. EasyEDAプロジェクトの再現（このPCのプロジェクトは持ち出せない）

新しいPCでは、次のどちらか。
- A：リポジトリの `easyeda/spark-r5l-loadsw-kicad-import.epro2` を開く（LCSC番号まで設定済み、DRC済み）。
- B：取り込み直す。`easyeda/make_import_compat.py` → `api-20261210/` のスクリプトを順に実行（step1 取り込み → step3 ルール → step2 基板DRC → step5 回路図DRC → `setlcsc.js` LCSC番号 → step11 書き出し）。**スクリプト内の絶対パス（`D:/GitHub/r5l-regen/...`、`C:\\Users\\yamas\\Documents\\EasyEDA-Pro\\projects`）と、プロジェクトUUID（`cd80efe8…`）は、新しいPCの値に置き換える。** 基板の文書UUID `52caa9452ee66dee`、回路図ページ `30968987fbc1647d` は、取り込みで同じ値になった（前回のPCと一致）。

## 4. 差し替えの方法（APIで可能と確認、試行はQ4で途中まで）

使うAPI：
1. `eda.lib_Device.getByLcscIds("C8545")` → LCSC公式デバイス（`footprintUuid`、`libraryUuid`、`otherProperty` など）。Q4（2N7002、C8545）で取得できた：フットプリント `SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR`。
2. `eda.sch_PrimitiveComponent.modify(id, {footprint:{uuid, libraryUuid}})`（フットプリントだけ差し替え。必要ならシンボルも `symbol:{…}`）。
3. `eda.pcb_Document.importChanges()`（回路図→基板の更新）→ `eda.pcb_Document.save()`。
4. `eda.pcb_PrimitiveComponent.modify(id, {rotation, x, y})`：`order/placement-corrections.json` の `placements[ref]`（`x_mm`、`y_mm`、`angle_deg`、CPL座標）を使う。座標変換：KiCad X = CPL X + 2、KiCad Y = 79 − CPL Y、EasyEDA = (KiCad X, −KiCad Y)（単位mil：mm÷0.0254）。
5. 差し替え後のパッドを、元のパッド位置・ネットと照合（`easyeda/compare_pads.py` と `kicad_pads.py`、`export-pad-nets.js`）。

試行で分かったこと：
- `pilot1.js` の、部品に属するパッドの絞り込み（`getState_ParentComponentPrimitiveId`）が空を返した。`eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)` を使うこと。
- まだ何も差し替えていない（Q4も元のまま）。

## 5. 注意（重要）

- **ピンの番号と機能が一致しない部品**：D1〜D8（LCSCのダイオード／LEDはpad 1＝アノード、KiCadはpad 1＝カソード）、SW1／SW2（KiCadのパッド番号が重複）。フットプリントだけ差し替えると、ネットが逆のパッドに付き、**電気的に間違った基板になる**。この10部品は、シンボルごとLCSCデバイスに替えて、ピン機能でネットをつなぎ直すか、差し替えの対象から外して理由を記録する。`placement-corrections.json` の `pad_matching` が `number` 以外の部品がこれに当たる。
- C1、C7、D10、D11はLCSCデータにピン名がない。C1・C7はpad 1＝＋（シルクの「+」と面取りで確認済み）、D10・D11は双方向。
- ランド寸法が変わるため、配線端がパッドから外れることがある（未配線として出る）。DRCで確認し、必要なら配線端を直す（EasyEDA版だけ）。
- 差し替えはEasyEDA版だけ。KiCad正本、`order/`、CPLは変えない。
- 一括で行う前に、`.epro2` を退避しておく（リポジトリの版が退避になる）。

## 6. このPCに残したもの

- ワークツリー `D:\GitHub\r5l-regen`（`claude/r5-ovp-switch`、push済み）、取り込み用ZIP `D:\r5l-import\`。不要なら削除可。
- `~/.claude/skills/easyeda-api/`、EasyEDA Proの拡張機能 Run API Gateway（外部との連携を許可済み）、EasyEDAのローカルプロジェクト「Tab5 Spark r5l load switch」。
- `spark/usb-jtag-r5-loadsw/easyeda/api-20261210/`：このPCで使ったAPIスクリプト（パスとUUIDはこのPCの値）。
