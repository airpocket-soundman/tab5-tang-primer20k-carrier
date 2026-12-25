// 公式サンプルの最上位に差し込む。状態を JTAG (ER1) と LED に出す。
wire tck,shcap,e1; reg [63:0] d0,d1; reg [95:0] r1; reg [25:0] c;
wire [2:0] st={dbg[44],dbg[1:0]}; wire pass=(st==3'd7)&&!dbg[3];
always @(posedge clk) begin c<=c+1'b1; d0<=dbg; d1<=d0; end
assign led=pass?4'b1111:(st==3'd6||st==3'd7)?{4{c[22]}}:(4'b0001<<c[24:23]); // 合格で全点灯、不合格で全点滅
GW_JTAG j(.tck_pad_i(tck_pad_i),.tms_pad_i(tms_pad_i),.tdi_pad_i(tdi_pad_i),.tdo_pad_o(tdo_pad_o),.tck_o(tck),.tdi_o(),.test_logic_reset_o(),.run_test_idle_er1_o(),.run_test_idle_er2_o(),.shift_dr_capture_dr_o(shcap),.pause_dr_o(),.update_dr_o(),.enable_er1_o(e1),.enable_er2_o(),.tdo_er1_i(r1[0]),.tdo_er2_i(1'b0));
always @(posedge tck) if(e1&&shcap) r1<={1'b0,r1[95:1]}; else if(!shcap) r1<={d1,32'hD3A5C37E};
