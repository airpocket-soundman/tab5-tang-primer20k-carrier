module tb; reg clk=0; always #5 clk=~clk; reg rst=1,de=0; reg [7:0] d=0; reg [1:0] c=0; wire [9:0] q; tmds_enc u(clk,rst,d,c,de,q);
reg [7:0] d1,d2; reg e1,e2; integer i,bad=0,n=0,k,acc=0,mx=0; reg [7:0] t,z;
always @(posedge clk) begin #1; if(e1&&!rst&&i>5) begin t=q[9]?~q[7:0]:q[7:0]; z[0]=t[0]; for(k=1;k<8;k=k+1) z[k]=q[8]?t[k]^t[k-1]:~(t[k]^t[k-1]); n=n+1; if(z!==d1) bad=bad+1; for(k=0;k<10;k=k+1) acc=acc+(q[k]?1:-1); if(acc>mx) mx=acc; if(-acc>mx) mx=-acc; end else acc=0; e2=e1;d2=d1;e1=de;d1=d; end
initial begin for(i=0;i<60000;i=i+1) begin @(negedge clk); rst=i<4; de=(i%700)>50; d=(i<2000)?i:$random; end $display("照合 %0d 件 不一致 %0d 件 偏りの最大 %0d",n,bad,mx); $finish; end endmodule
