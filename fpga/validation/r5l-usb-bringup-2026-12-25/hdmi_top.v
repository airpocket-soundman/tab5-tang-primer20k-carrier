module top #(parameter HA=720,HF=16,HS=62,HT=858,VA=480,VF=9,VS=6,VT=525,POL=0,IDIV=0,FB=4,OD=8)
(input clk,output ckp,ckn,output [2:0] dp,dn,output [3:0] led,input hpd,inout sda,inout scl,input tck_pad_i,tms_pad_i,tdi_pad_i,output tdo_pad_o);
wire sclk,lock,pclk; wire [31:0] nc;
rPLL #(.FCLKIN("27"),.DEVICE("GW2A-18C"),.IDIV_SEL(IDIV),.FBDIV_SEL(FB),.ODIV_SEL(OD),.DYN_IDIV_SEL("false"),.DYN_FBDIV_SEL("false"),.DYN_ODIV_SEL("false"),.CLKFB_SEL("internal"),.DYN_DA_EN("true"),.PSDA_SEL("0000"),.DUTYDA_SEL("1000"))
 pll(.CLKOUT(sclk),.LOCK(lock),.CLKOUTP(),.CLKOUTD(),.CLKOUTD3(),.RESET(1'b0),.RESET_P(1'b0),.CLKIN(clk),.CLKFB(1'b0),.FBDSEL(6'b0),.IDSEL(6'b0),.ODSEL(6'b0),.PSDA(4'b0),.DUTYDA(4'b0),.FDLY(4'b0));
CLKDIV #(.DIV_MODE("5"),.GSREN("false")) cd(.RESETN(lock),.HCLKIN(sclk),.CLKOUT(pclk),.CALIB(1'b1));
reg [7:0] rs=8'hff; always @(posedge pclk or negedge lock) if(!lock) rs<=8'hff; else rs<={rs[6:0],1'b0}; wire rst=rs[7];
reg [11:0] x=0,y=0; reg [15:0] fr=0;
always @(posedge pclk) if(rst) begin x<=0;y<=0; end else if(x==HT-1) begin x<=0; if(y==VT-1) begin y<=0; fr<=fr+1'b1; end else y<=y+1'b1; end else x<=x+1'b1;
reg de,hs,vs; reg [7:0] r,g,b; reg [2:0] bar; reg [11:0] bx;
always @(posedge pclk) begin
 if(x==HT-1) begin bar<=0; bx<=0; end else if(bx==HA/8-1) begin bx<=0; bar<=bar+1'b1; end else bx<=bx+1'b1;
 de<=(x<HA)&&(y<VA); hs<=((x>=HA+HF)&&(x<HA+HF+HS))^(POL==0); vs<=((y>=VA+VF)&&(y<VA+VF+VS))^(POL==0);
 if(x>={fr[8:0],1'b0}&&x<{fr[8:0],1'b0}+40&&y>=VA/2&&y<VA/2+40) {r,g,b}<=24'hffffff; // 動く白い四角
 else if(y<VA*3/4) {r,g,b}<={{8{~bar[1]}},{8{~bar[2]}},{8{~bar[0]}}}; // 白 黄 水 緑 紫 赤 青 黒
 else {r,g,b}<={3{x[9:2]}}; // 濃淡
end
wire [9:0] qr,qg,qb;
tmds_enc er(pclk,rst,r,2'b00,de,qr); tmds_enc eg(pclk,rst,g,2'b00,de,qg); tmds_enc eb(pclk,rst,b,{vs,hs},de,qb);
wire [3:0] s; wire [39:0] w={10'b0000011111,~qr,qg,qb}; // 赤だけ基板の P/N が逆なので全ビット反転
genvar i; generate for(i=0;i<4;i=i+1) begin:o
 OSER10 #(.GSREN("false"),.LSREN("true")) u(.Q(s[i]),.D0(w[i*10]),.D1(w[i*10+1]),.D2(w[i*10+2]),.D3(w[i*10+3]),.D4(w[i*10+4]),.D5(w[i*10+5]),.D6(w[i*10+6]),.D7(w[i*10+7]),.D8(w[i*10+8]),.D9(w[i*10+9]),.PCLK(pclk),.FCLK(sclk),.RESET(rst));
end endgenerate
TLVDS_OBUF b0(.I(s[0]),.O(dp[0]),.OB(dn[0])); TLVDS_OBUF b1(.I(s[1]),.O(dp[1]),.OB(dn[1])); TLVDS_OBUF b2(.I(s[2]),.O(dp[2]),.OB(dn[2])); TLVDS_OBUF b3(.I(s[3]),.O(ckp),.OB(ckn));
reg [31:0] cmd=0,r2; reg [63:0] r1; wire tck,tdi,sh,up,e1,e2;
assign scl=cmd[0]?1'b0:1'bz; assign sda=cmd[1]?1'b0:1'bz; assign led={1'b1,~hpd,lock,fr[5]};
GW_JTAG j(.tck_pad_i(tck_pad_i),.tms_pad_i(tms_pad_i),.tdi_pad_i(tdi_pad_i),.tdo_pad_o(tdo_pad_o),.tck_o(tck),.tdi_o(tdi),.test_logic_reset_o(),.run_test_idle_er1_o(),.run_test_idle_er2_o(),.shift_dr_capture_dr_o(sh),.pause_dr_o(),.update_dr_o(up),.enable_er1_o(e1),.enable_er2_o(e2),.tdo_er1_i(r1[0]),.tdo_er2_i(r2[0]));
always @(posedge tck) begin if(e1&&sh) r1<={1'b0,r1[63:1]}; else if(!sh) r1<={fr,12'd0,lock,hpd,sda,scl,32'hB7C15A3E}; if(e2&&sh) r2<={tdi,r2[31:1]}; if(e2&&up) cmd<=r2; end
endmodule
