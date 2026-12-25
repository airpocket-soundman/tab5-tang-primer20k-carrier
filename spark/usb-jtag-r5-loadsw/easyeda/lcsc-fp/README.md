# EasyEDA版の26部品をLCSC公式フットプリントへ差し替え（2026-12-10、EasyEDA Pro 4.1.128）

> **注意 (2026-12-26): r5l を新しく発注しない。** 実物の SW4 は共通の足が3番と6番で、r5l の配線 (4番と5番が共通の前提) は誤り。RUN では 12V から起動しない。下の「発注はKiCad版を基本とし、EasyEDA版も使える」は当時の記録で、今は従わない。どちらの版も、誤った配線のまま。直した版は [r5n](../../../usb-jtag-r5n/README.md) (未製作。経緯は [r5m](../../../usb-jtag-r5m/README.md))。

引継ぎ `docs/引継ぎ_EasyEDA版をLCSCフットプリントへ差し替え_2026-12-10.md` の作業のうち、**回転がずれていた26部品**を実施した。KiCad正本と `order/` は変更していない。

## 方法

- 回路図側の `modify(footprint)` は、エラーなしで無視された（`04-pilot-q4.js`）。
- 基板側で、LCSCデバイスから `pcb_PrimitiveComponent.create` で新しい部品を CPL の位置・角度に置き、ピン番号どおりにネットを引き継いで、古い部品を削除した（`09-swap.template.js`、`run_swap.py`。先に試し置きで全ピンを照合）。
- 名前だけ違うパッドは3部品で、確認の上で許可：J4（固定パッド MP＝205/206、GND）、J5（SH＝20、GND）、U3（タブ 2＝4、+3V3）。
- LCSCのランドが大きく、14件の間隔違反が出たため、**EasyEDA版の配線だけ**を直した（`reroute.py`、`13-apply-ops.js`）：CC1、M_D0、M_AUX2、ISO_D1、BUS_OE_N、PD_CFG3、M_DIR、DBG_TMS、JTAG_TCK_PRE を引き直し、ISO_DIR はKiCadの配線のまま1区間を0.04mmずらした（`restore_iso_dir.py`）。ビアがパッドに重ならないことを確認。
- 基板の原点を左下（KiCad (2, 79)）に設定し、座標出力が `order/jlc-cpl.csv` と同じ原点になるようにした（`16-origin.js`）。

## 追加の修正（同日）

- **回路図DRCの致命的76件:** 回路図の部品の `Footprint` 属性が空だった。基板で使っているフットプリントを属性に設定した（`23-link-footprints.js`、`run_link.py`）。DRCへの反映は、回路図を保存して閉じ、開き直した後（`24-reopen-sch-drc.js`）。
- **J2の位置差0.073mm:** J2もLCSCフットプリント（C165948）へ差し替えた（差し替えは計27部品）。重なったパッドは1つにまとまり（A1B12など）、固定足は1〜4番になる。ネットは位置で照合して同じ。NPTH穴の数は変わらない（10）。
- **J2、J4、J5、U3の回路図側は、KiCadのフットプリントのまま**（`30-keep-kicad-on-sch.js`）。LCSC側はパッド名が記号と違い、PIN2PADエラーや、更新時のネット欠落になるため。基板側はLCSC。
- **向きの印:** KiCadに追加した23個を、上面シルクの塗りつぶし図形で追加した（`make_marks.py`、`26-add-marks.js`）。

## 回路図の電源短絡の修正と、発注データ化（同日）

- **回路図で GND、+5V、VIN、VBUS_PD など8つの電源が1つのネットになっていた。** KiCadの PWR_FLAG が、同じ名前「power_PWR_FLAG」の電源記号として取り込まれたため。取り込んだ時点からあった不具合で、基板側の照合しかしていなかったので見逃していた。PWR_FLAGを削除し、電源記号をEasyEDA標準のネットフラグに置き換えた（`34`〜`37`）。回路図のネットリストはKiCadと一致（`32-netlist.js`、`verify_sch_nets.py`）。
- **銅ベタと他の配線の間隔**を0.127mmから0.254mm（KiCadは0.25mm）に変え、作り直した（`40-pour-clearance.js`）。
- 30秒を超えるスクリプトは `run_long.py` で実行する。
- 発注データ：`41-reopen-drc-export.js` → `12-export-geometry.js` → `make_easyeda_order.py`。検査は `check_gerber.py`、`check_holes.py`、`check_maskdam.py`、`cmp_drill.py`、`gap_exact.py`（結果は `../order-easyeda/README.md`）。

下の表の「回路図DRC」は、この修正後はエラー0、警告12。

## 照合結果（上の修正の後）

| 完了条件 | 結果 |
|---|---|
| ピン番号ごとのネットがKiCadと一致 | 達成（637件、不一致0） |
| 未配線0、基板DRC違反0 | 達成 |
| 回路図DRC致命的0 | 達成（エラー0、警告27） |
| 座標出力が `jlc-cpl.csv` と一致 | 達成（145部品、回転一致、位置差はすべて0.05mm以内） |
| BOM出力が `jlc-bom.csv` と一致 | 達成（145部品） |

## 注意

- **EasyEDAで「回路図から基板を更新」は実行しないこと。** J2、J4、J5、U3は回路図側がKiCadのフットプリントなので、基板が元に戻る。
- EasyEDA版の銅箔は、上の引き直しと銅ベタの分だけKiCad正本と異なる。**設計の正はKiCad。** 発注はKiCad版（`order/`）を基本とし、EasyEDA版（`../order-easyeda/`）も使える。
- EasyEDA Pro 4 は、APIから読み書きできる場所が `Documents/EasyEDA-Pro` の下に限られる。作業ファイルはそこ（`r5l-work/`）に置いた。スクリプト内のパスとプロジェクトUUIDは、このPCの値。
- 実機は未検証。
