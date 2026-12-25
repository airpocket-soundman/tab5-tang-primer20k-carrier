# r5l 基板の USB 単体試験(2026-12-25)

r5l の実機1枚に Tang Primer 20K Core を載せ、**USB だけ**をつないで行った試験の記録と、同じ試験をやり直すための台本。
Tab5 と 12V はつないでいない。基板の設計はブランチ `claude/r5-ovp-switch` の `spark/usb-jtag-r5-loadsw/`。

## 結果

| 項目 | 結果 |
|---|---|
| USB からの JTAG | FT232H を認識、IDCODE `0x0000081B`。TCK 0.1〜20 MHz の6点で各1,000回読み、誤り0。30 MHz では1ビットずれて読めない |
| FPGA への書き込み | SRAM へ成功(STATUS `0x00006020`、DONE)。フラッシュには書いていない |
| クロック | 27.00 MHz(PC の時計との比較) |
| 信号線57本(`pins.csv`) | 互いの短絡なし、Low への固着なし |
| DDR3 | 1 Gbit の全番地で、疑似乱数とその反転を書いて照合し、不一致なし(2回実施) |
| LED0〜3、SW1 | 目視で合格。SW2 は Tab5 のリセット線だけにつながるので反応しない |
| HDMI の HPD、DDC | モニターを検出し、EDID の検査和が合う |
| HDMI の映像 | 下の表 |

| 映像 | 1組の速度 | 画面(目視、モニター1台、ケーブル1本) |
|---|---|---|
| 720×480、60 Hz | 0.27 Gbps | 映った |
| 1280×720、60 Hz | 0.74 Gbps | 映った。高い速度を試したあとに戻しても映った |
| 1280×1024、60 Hz | 1.08 Gbps | 映らない(モニターは EDID で対応を示している) |
| 1920×1080、56 Hz(帰線を縮めた独自の形) | 1.19 Gbps | 映らない |
| 1920×1080、60 Hz | 1.49 Gbps | 映らない。OSER10 の上限 1.2 Gbps と、PLL の上限の外 |

設計目標の 720p60 は満たした。

## 1.08 Gbps 以上で映らない原因(未特定)

基板やケーブルの限界とは、まだ言えない。次のどれかを切り分けていない。

- **試験回路:** `OSER10` のリセット解除が、5倍速クロックの半周期に間に合わないとレポートに出る。余裕は 480p で −0.44 ns、720p で −2.82 ns、1280×1024 で −3.24 ns。720p も負のまま映っているので、これが原因とは決められないが、速いほど悪くなる。2つのクロックを別々に定義したための見かけの値の可能性もある
- **FPGA の出力の設定:** `TLVDS_OBUF`、`DRIVE=3.5` だけを試した
- **基板、コネクタ、ケーブル、モニター:** 波形は測っていない

## 確かめていないこと

- 電圧の実測、12V での動作、Tab5 との接続
- 信号線の断線。短絡の試験は FPGA の足を内側から見るだけで、コネクタの先まで届いているかは分からない(LED、SW1、HDMI で使った線は動作で確認)
- DDR3 の余裕。試験回路は 100 MHz に対して最大 98.2 MHz(最悪条件の計算、違反20か所、最悪 −0.18 ns)で、室温の1枚で合格しただけ
- 別の個体、温度による違い

## やり直し方

Windows で、FTDI の標準ドライバのまま動く。SW4 は PGM、12V と Tab5 は外す。スイッチとジャンパは、USB も抜いてから切り替える。

```text
python build.py <Gowin の IDE/bin/gw_sh.exe> io hdmi-480p hdmi-720p
python build.py <同上> ddr --sample <公式サンプルの LicheeTang20K_DDR_Test/src>
programmer_cli --device GW2A-18C --operation_index 2 --frequency 2.5MHz --fsFile <build/.../test.fs の絶対パス>
python measure.py jtag | io | ddr | hdmi
```

- `--operation_index 2` は SRAM への書き込みで、電源を切ると消える。5以上はフラッシュを書き換えるので使わない
- FTDI の機器は1台だけつなぐ
- HDMI の色は左から白、黄、水色、緑、紫、赤、青、黒。赤(D2)は基板で P/N が逆なので、`hdmi_top.v` で10ビット全部を反転している
- TMDS の符号化は `iverilog -g2012 -o tb.vvp tb_tmds_enc.v tmds_enc.v` のあと `vvp tb.vvp` で検算する(55,612件で不一致0)

DDR3 は Sipeed の [TangPrimer-20K-example](https://github.com/sipeed/TangPrimer-20K-example)(`e469df4`)の `DDR-test` を使う。IP を含むので、ここには置かない。
`build.py` が写しを作り、結果を JTAG で読めるようにする。公式の `tester.v` は2回目に反転データを使うはずが、`rng_inv<=rng_i` のため1回目と同じ値になるので、`~rng_i` に直している。

使った道具は Gowin Education V1.9.11.03(合成)と Programmer 1.9.12.04(書き込み)。
この台本で作り直した回路(信号線、DDR3、720p)で、`measure.py` の合格を実機で確かめた。480p は、目視に使った回路と中身が同じ。
