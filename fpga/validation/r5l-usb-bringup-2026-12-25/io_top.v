// r5l の信号線の試験。io[i] は pins.csv の i 行目 (0 から)。io は常にプルアップ入力。1本だけ Low に引ける。LED だけ High も出す。
module top(input clk,inout [56:0] io,input tck_pad_i,input tms_pad_i,input tdi_pad_i,output tdo_pad_o);
localparam N=57;
reg [27:0] cnt=0; always @(posedge clk) cnt<=cnt+1'b1;
reg [31:0] cmd=32'h0; // [7:0] Low に引く番号, [8] 有効, [9] LED 手動, [13:10] LED
wire btn=io[16];
wire [3:0] pat=btn?(4'b0001<<cnt[25:24]):4'b1111;
wire [3:0] led=cmd[9]?cmd[13:10]:pat;
genvar g; generate for(g=0;g<N;g=g+1) begin:p
 wire sel=cmd[8]&&(cmd[7:0]==g);
 if(g==49||g==50||g==51||g==52) begin:l
  assign io[g]=sel?1'b0:(cmd[8]?1'bz:led[(g==49)?0:(g==50)?1:(g==51)?2:3]);
 end else begin:n assign io[g]=sel?1'b0:1'bz; end
end endgenerate
wire tck,tdi,shcap,upd,e1,e2; reg [N+63:0] r1; reg [31:0] r2;
GW_JTAG j(.tck_pad_i(tck_pad_i),.tms_pad_i(tms_pad_i),.tdi_pad_i(tdi_pad_i),.tdo_pad_o(tdo_pad_o),.tck_o(tck),.tdi_o(tdi),.test_logic_reset_o(),.run_test_idle_er1_o(),.run_test_idle_er2_o(),.shift_dr_capture_dr_o(shcap),.pause_dr_o(),.update_dr_o(upd),.enable_er1_o(e1),.enable_er2_o(e2),.tdo_er1_i(r1[0]),.tdo_er2_i(r2[0]));
always @(posedge tck) begin
 if(e1&&shcap) r1<={1'b0,r1[N+63:1]}; else if(!shcap) r1<={cnt[27:0],4'h0,io,32'hA5C35A7E};
 if(e2&&shcap) r2<={tdi,r2[31:1]};
 if(e2&&upd) cmd<=r2;
end
endmodule
