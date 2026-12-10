# EasyEDA Pro から書き出した製造データ（参考・照合用）

2026-12-10。KiCad正本を取り込んだEasyEDA Pro版（`../spark-r5l-loadsw-kicad-import.epro2`）から、APIで書き出したもの。

**発注には使わない。発注データは `../../order/`（KiCad正本から生成、LCSCフットプリントへ当てはめたCPL）を使う。**

| ファイル | 内容 | KiCad発注データとの照合 |
|---|---|---|
| `r5l-easyeda-gerber.zip` | ガーバー4層、マスク、シルク、ペースト、外形、ドリル | 基板DRC違反0、部品・ビア・ネット・パッドごとのネットがKiCadと一致（形状の比較はしていない） |
| `r5l-easyeda-bom.csv`（UTF-16、タブ区切り） | BOM（Supplier=LCSC、Supplier Part） | PCBA 145部品のLCSC番号が `jlc-bom.csv` と全一致 |
| `r5l-easyeda-pnp.csv`（UTF-16、タブ区切り） | 部品座標 | 26部品をLCSCフットプリントへ差し替えた後の出力（`../lcsc-fp/README.md`）。原点は基板左下で `jlc-cpl.csv` と同じ。回転は145部品すべて一致。位置はJ2だけ0.073mm差、他は0.05mm以内 |

差し替え後のガーバーは、配線の一部がKiCad正本と異なる（EasyEDA版だけ引き直した）。ガーバーのZIPはリポジトリに含めていない（`.gitignore` の `*.zip`）。
