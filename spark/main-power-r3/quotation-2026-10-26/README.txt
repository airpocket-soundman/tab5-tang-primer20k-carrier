Stars / Spark main-power r3 — quotation only, 2026-10-26

見積もり用。製造・購入の確定指示には使用しないでください。
Full: 125 x 78 mm, 4 layers, 112 assembly candidates / 50 BOM rows.
Lite A: 99 x 78 mm, 4 layers, 114 assembly candidates / 50 BOM rows.

各版のJLCPCBへのアップロード:
1. PCB: gerbers.zip（この見積もり一式ZIPではなく、内側のGerber ZIP）
2. PCBA BOM: jlc-bom.csv
3. PCBA CPL: jlc-cpl.csv
4. Standard PCBA、両面SMTとして見積もる。

外部12V給電をオルタネートSW3とU11でまとめてON/OFFする変更を含む。
U11 TPS259470LRPWRは裏面PCBA必須。SW3はSMTラッチスイッチ。
BOMは最大限PCBAとする候補一式であり、全品の実装受理を保証しない。
J1/J3/JP1のTHT部品は実装可否・工程を業者に確認。不可なら同じLCSC部品を別途購入し手はんだ。
CPLの回転・裏面方向・カスタムパッドは実装プレビューで確認する。
Tab5、Tang Primer 20K Core、ケーブル等の別購入品はPCBA見積もりに含まない。
板厚・銅厚・表面処理・数量はこのファイルでは確定していない。サイトの自動設定で製造確定しない。

現在の検証状況:
両版とも設計側PCB DRC 0、未接続0、BOM/CPL照合一致。
FullはEasyEDA側PCB DRC 0、実行済みシミュレーション212件。
Fullのネイティブ変換でパッド近傍2ネットの銅箔照合を継続中。
Lite Aのr3 EasyEDA反映・同側シミュレーションは未完了。
本一式は設計側から出力した暫定見積もりデータであり、最終EasyEDA製造リリースではない。
公開ページの旧製造データと混在させないでください。
