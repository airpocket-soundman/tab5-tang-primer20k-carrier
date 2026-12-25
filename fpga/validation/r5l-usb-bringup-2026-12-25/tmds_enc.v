// TMDS 符号化 (DVI 1.0)。
module tmds_enc(input clk,input rst,input [7:0] d,input [1:0] c,input de,output reg [9:0] q);
wire [3:0] n1=d[0]+d[1]+d[2]+d[3]+d[4]+d[5]+d[6]+d[7];
wire xn=(n1>4)||(n1==4&&!d[0]);
wire [8:0] m; assign m[0]=d[0];
genvar i; generate for(i=1;i<8;i=i+1) begin:g assign m[i]=xn?~(m[i-1]^d[i]):(m[i-1]^d[i]); end endgenerate
assign m[8]=~xn;
reg [8:0] mr; reg der; reg [1:0] cr;
always @(posedge clk) begin mr<=m; der<=de; cr<=c; end
wire signed [4:0] ones=mr[0]+mr[1]+mr[2]+mr[3]+mr[4]+mr[5]+mr[6]+mr[7];
wire signed [5:0] df=2*ones-8; // 1 の数 - 0 の数
reg signed [5:0] disp;
always @(posedge clk) if(rst) begin disp<=0; q<=0; end
 else if(!der) begin disp<=0; case(cr) 2'b00:q<=10'b1101010100; 2'b01:q<=10'b0010101011; 2'b10:q<=10'b0101010100; default:q<=10'b1010101011; endcase end
 else if(disp==0||df==0) begin q<={~mr[8],mr[8],mr[8]?mr[7:0]:~mr[7:0]}; disp<=mr[8]?disp+df:disp-df; end
 else if((disp>0&&df>0)||(disp<0&&df<0)) begin q<={1'b1,mr[8],~mr[7:0]}; disp<=disp+(mr[8]?6'sd2:6'sd0)-df; end
 else begin q<={1'b0,mr[8],mr[7:0]}; disp<=disp-(mr[8]?6'sd0:6'sd2)+df; end
endmodule
