"""試験回路を合成する。結果は build/<名前>/impl/pnr/test.fs。

python build.py <gw_sh.exe> io hdmi-480p hdmi-720p
python build.py <gw_sh.exe> ddr --sample <公式サンプルの LicheeTang20K_DDR_Test/src>
"""
import argparse
import csv
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
# 名前: (hdmi_top.v のパラメータ、シリアルクロックの周期 ns)
HDMI = {
    "hdmi-480p": (dict(HA=720, HF=16, HS=62, HT=858, VA=480, VF=9, VS=6, VT=525, POL=0, IDIV=0, FB=4, OD=8), 7.407),
    "hdmi-720p": (dict(HA=1280, HF=110, HS=40, HT=1650, VA=720, VF=5, VS=5, VT=750, POL=1, IDIV=3, FB=54, OD=2), 2.694),
    "hdmi-1280x1024": (dict(HA=1280, HF=48, HS=112, HT=1688, VA=1024, VF=1, VS=3, VT=1066, POL=1, IDIV=0, FB=19, OD=2), 1.852),
    "hdmi-1080p56": (dict(HA=1920, HF=8, HS=16, HT=1952, VA=1080, VF=1, VS=2, VT=1085, POL=1, IDIV=0, FB=21, OD=2), 1.684),
    "hdmi-1080p60": (dict(HA=1920, HF=88, HS=44, HT=2200, VA=1080, VF=4, VS=5, VT=1125, POL=1, IDIV=1, FB=54, OD=2), 1.347)}
TMDS = {"ckp": "D16,E14", "dp[0]": "E16,F15", "dp[1]": "G16,H15", "dp[2]": "J15,K16"}  # 赤 (dp[2]) は基板で P/N が逆
LED = ("C9", "A9", "L12", "J11")
CLK = "create_clock -name clk -period 37.037 [get_ports {clk}]\n"
TCK = "create_clock -name tck -period 100 [get_ports {tck_pad_i}]\n"
ASYNC = "set_clock_groups -asynchronous -group [get_clocks {clk}] -group [get_clocks {tck}]"


def pin(name, ball, drive=True):
    return f'IO_LOC "{name}" {ball};\nIO_PORT "{name}" IO_TYPE=LVCMOS33 PULL_MODE=UP{" DRIVE=4" if drive else ""};\n'


def io(d):
    shutil.copy(HERE / "io_top.v", d)
    pins = list(csv.DictReader(open(HERE / "pins.csv", encoding="utf8")))
    cst = pin("clk", "H11", False) + "".join(pin(f"io[{i}]", p["ball"]) for i, p in enumerate(pins))
    return ["io_top.v"], cst, CLK + TCK + ASYNC + "\n", "top"


def hdmi(d, name):
    par, ns = HDMI[name]
    for f in ("hdmi_top.v", "tmds_enc.v"):
        shutil.copy(HERE / f, d)
    cst = "".join(f'IO_LOC "{n}" {b};\nIO_PORT "{n}" PULL_MODE=NONE DRIVE=3.5;\n' for n, b in TMDS.items())
    cst += pin("clk", "H11", False) + pin("hpd", "P15", False) + pin("sda", "P16") + pin("scl", "N15")
    cst += "".join(pin(f"led[{i}]", b) for i, b in enumerate(LED))
    text = (d / "hdmi_top.v").read_text(encoding="utf8")
    a = text.index("#(parameter ")
    b = text.index(")", a)
    text = text[:a] + "#(parameter " + ",".join(f"{k}={v}" for k, v in par.items()) + text[b:]
    (d / "hdmi_top.v").write_text(text, encoding="utf8")
    sdc = (CLK + TCK + f"create_clock -name sclk -period {ns} [get_nets {{sclk}}]\n"
           f"create_clock -name pclk -period {ns * 5:.3f} [get_nets {{pclk}}]\n" + ASYNC + " -group [get_clocks {sclk pclk}]\n")
    return ["tmds_enc.v", "hdmi_top.v"], cst, sdc, "top"


def swap(text, a, b):
    if text.count(a) != 1:
        raise SystemExit("公式サンプルの版が違う。見つからない行: " + a)
    return text.replace(a, b)


def ddr(d, src):
    """公式サンプルを写し、結果を JTAG で読めるようにする。2回目のデータを本当に反転させる修正も入れる"""
    shutil.copytree(src, d, dirs_exist_ok=True)
    read = lambda f: (d / f).read_text(encoding="utf8", errors="replace").replace("\r", "")
    t = swap(read("tester.v"), "    output wire txp\n  );", "    output wire txp,\n    output wire [63:0] dbg\n  );\n  reg [15:0] fails;")
    t = swap(t, "rng_inv<=rng_i;", "rng_inv<=~rng_i;")  # 元は反転していない
    t = swap(t, "    error_bit<=1'b0;\n  end else begin", "    error_bit<=1'b0; fails<=0;\n  end else begin")
    # 最後の1語の不一致は、後ろの代入が work_state を上書きして消える。error_bit に残す
    for w in ("rng", "rng_inv"):
        at = t.index("work_state<=WORK_CHECK_FAIL;", t.index(f"if(read_buf_s1!={w})begin"))
        t = t[:at] + f"error_bit<=1'b1; fails<=read_buf_s1[15:0]^{w}[15:0]; " + t[at:]
    at = t.rindex("endmodule")
    t = t[:at] + ("assign dbg={fails,3'd0,work_state[2],time_counter[31:20],int_app_addr,ddr_size,"
                  "error_bit,init_calib_complete,work_state[1:0]};\n") + t[at:]
    (d / "tester.v").write_text(t, encoding="utf8")
    s = swap(read("ddr3_syn_top.v"), "    uart_txp\n  );", "    uart_txp,led,tck_pad_i,tms_pad_i,tdi_pad_i,tdo_pad_o\n  );\n"
             "  output [3:0] led; input tck_pad_i,tms_pad_i,tdi_pad_i; output tdo_pad_o; wire [63:0] dbg;")
    s = swap(s, "    .txp(uart_txp)\n", "    .txp(uart_txp),.dbg(dbg)\n")
    at = s.rindex("endmodule")
    s = s[:at] + (HERE / "ddr_status.vh").read_text(encoding="utf8") + s[at:]
    (d / "ddr3_syn_top.v").write_text(s, encoding="utf8")
    cst = read("ddr3.cst") + "\n" + "".join(pin(f"led[{i}]", b) for i, b in enumerate(LED))
    sdc = swap(read("ddr3.sdc"), "-group [get_clocks {clk}]", "-group [get_clocks {clk}] -group [get_clocks {tck}]")
    sdc = swap(sdc, "set_clock_groups", TCK + "set_clock_groups")
    files = ["ddr3_memory_interface/ddr3_memory_interface.v", "gowin_rpll/gowin_rpll.v", "uart_tx_V2.v", "tester.v", "ddr3_syn_top.v"]
    return files, cst, sdc, "ddr3_syn_top"


def build(name, gw, sample):
    d = HERE / "build" / name
    d.mkdir(parents=True, exist_ok=True)
    files, cst, sdc, top = io(d) if name == "io" else ddr(d, sample) if name == "ddr" else hdmi(d, name)
    shutil.copy(gw.parents[1] / "data/ipcores/gw_jtag.v", d)
    (d / "test.cst").write_text(cst, encoding="utf8")
    (d / "test.sdc").write_text(sdc, encoding="utf8")
    opt = "" if name == "ddr" else " -verilog_std sysv2017"
    if name == "io":  # 設定用の足も入出力として使う
        opt += " -use_ready_as_gpio 1 -use_done_as_gpio 1 -use_i2c_as_gpio 1"
    (d / "build.tcl").write_text(
        "set_device GW2A-LV18PG256C8/I7 -device_version C\n" + "".join(f"add_file {f}\n" for f in ["gw_jtag.v", *files, "test.cst", "test.sdc"])
        + f"set_option -top_module {top} -output_base_name test -use_sspi_as_gpio 1 -include_path {{.}}{opt}\nrun all\n", encoding="utf8")
    fs = d / "impl/pnr/test.fs"
    if fs.exists():
        fs.chmod(0o644)
        fs.unlink()
    with open(d / "build.log", "w") as log:
        subprocess.run([str(gw), "build.tcl"], cwd=d, stdout=log, stderr=subprocess.STDOUT)
    return name, fs


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("gw_sh", type=Path)
    p.add_argument("names", nargs="+", choices=["io", "ddr", *HDMI])
    p.add_argument("--sample", type=Path)
    a = p.parse_args()
    if "ddr" in a.names and not a.sample:
        p.error("ddr には --sample が要る")
    with ThreadPoolExecutor(3) as pool:
        done = list(pool.map(lambda n: build(n, a.gw_sh.resolve(), a.sample), a.names))
    for name, fs in done:
        print(name, fs if fs.exists() else "失敗。build.log を見る")
    raise SystemExit(any(not fs.exists() for _, fs in done))
