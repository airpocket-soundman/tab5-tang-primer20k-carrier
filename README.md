# Tab5 × Tang Primer 20K 接続キャリア基板

M5Stack Tab5のM5-BusとTang Primer 20K Coreを接続する専用キャリア基板の設計リポジトリです。

## 状態

KiCadの回路図・配線データを作成し、PoC製作に向けたシミュレーション・レビュー中です。DRCは違反0・未配線0ですが、HDMIの採用ESD端子と抵抗枝の修正が必要で、現状のまま製作可とは判断していません。

[2026-10-24 PoCシミュレーション妥当性レビュー・製作条件](docs/PoCシミュレーション_妥当性レビュー_2026-10-24.md)

## 設計の起点

[共通ハードウェア仕様・設計チェック項目](docs/ESP32P4_FPGA_共通ハード仕様.md)

- 初期通信：8bit PARLIOと制御線。将来16bit化を検討。
- 電源：外部約12VからTab5 HVINへ供給し、FPGAには独立した12V→5V DC-DCで供給。
- 共通GNDとし、Tab5の5VレールとFPGA用5Vは直結しない。
- DDR3はCore搭載のものを使用する。

GPIO割り当て・コネクタ・電源条件は暫定です。一次資料との照合、I/O電圧・競合・起動状態・逆給電の確認を行い、仕様のチェック項目を完了してから製造に進みます。

## 利用する2つの独立プロジェクト

- [Tab5 Linux本体・FPGA通信ドライバ](https://github.com/airpocket-soundman/tab5-linux-fpga)（研究計画・評価は [esp32p4-linux-fpga-memory](https://github.com/airpocket-soundman/esp32p4-linux-fpga-memory)）
- [Tab5外付けGPU](https://github.com/airpocket-soundman/tab5-fpga-gpu)

本リポジトリは両者で使用する接続基板を扱います。ソフトウェアとFPGAビットストリームは各プロジェクトで管理し、同時動作は初期要件に含めません。
両プロジェクトの要求を満たすことを前提に、作業開始時と仕様変更前には双方のREADME・要求資料・関連実装を確認します。
共通仕様の更新は本リポジトリを起点とし、各プロジェクトに収録した仕様へ反映してください。
