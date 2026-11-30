`timescale 1ns/1ns
// Multi-trace CPA driver, L2 (cell IOPATH timing). Plaintext via +pt=<32hex>,
// VCD name via +vcd=<file>. Key fixed (NIST). Dump WINDOWED to the encryption
// compute so the VCD stays small and holds only the round activity.
module tb_usb;
  reg usb_clk=0, pll_clk1=0, pushbutton=0, tio_clkin=0;
  reg [20:0] usb_addr=0;
  reg usb_rdn=1, usb_wrn=1, usb_cen=1, usb_trigger=0;
  reg j16_sel=0,k16_sel=0,k15_sel=0,l14_sel=0;
  wire led1,led2,led3,tio_trigger,tio_clkout;
  reg [7:0] usb_drv=8'h00; reg drive=0;
  wire [7:0] usb_data = drive ? usb_drv : 8'hzz;
  cw305_top_rtl dut(.usb_clk(usb_clk),.usb_data(usb_data),.usb_addr(usb_addr),
    .usb_rdn(usb_rdn),.usb_wrn(usb_wrn),.usb_cen(usb_cen),.usb_trigger(usb_trigger),
    .j16_sel(j16_sel),.k16_sel(k16_sel),.k15_sel(k15_sel),.l14_sel(l14_sel),
    .pushbutton(pushbutton),.led1(led1),.led2(led2),.led3(led3),
    .pll_clk1(pll_clk1),.tio_trigger(tio_trigger),.tio_clkout(tio_clkout),.tio_clkin(tio_clkin));
  always #10 usb_clk=~usb_clk;
  always #7  pll_clk1=~pll_clk1;
  task usb_write(input [13:0] ra, input [6:0] bc, input [7:0] d); begin
    @(posedge usb_clk); #1; usb_addr={ra,bc}; usb_drv=d; drive=1; usb_cen=0; usb_wrn=0;
    @(posedge usb_clk); #1;
    @(posedge usb_clk); #1; usb_cen=1; usb_wrn=1; drive=0; end
  endtask
  task usb_read(input [13:0] ra, input [6:0] bc, output [7:0] q); begin
    @(posedge usb_clk); #1; usb_addr={ra,bc}; usb_cen=0; usb_rdn=0;
    repeat(6) @(posedge usb_clk); #1; q=usb_data;
    @(posedge usb_clk); #1; usb_cen=1; usb_rdn=1; end
  endtask
  reg [127:0] key=128'h000102030405060708090a0b0c0d0e0f;
  reg [127:0] pt =128'h00112233445566778899aabbccddeeff;
  reg [127:0] ct; integer i; reg [7:0] b;
  reg [1023:0] vcdname;
  initial begin
    if(!$value$plusargs("pt=%h", pt)) pt=128'h00112233445566778899aabbccddeeff;
    if(!$value$plusargs("vcd=%s", vcdname)) vcdname="trace_l2.vcd";
    $sdf_annotate("cw305_sdfrun_l2_iopath.sdf", dut.phys);
    $dumpfile(vcdname); $dumpvars(0, dut.phys); $dumpoff;
    pushbutton=0; repeat(5) @(posedge usb_clk); pushbutton=1; repeat(5) @(posedge usb_clk);
    usb_write(14'h00,0,8'h01);
    for(i=0;i<16;i=i+1) usb_write(14'h0a,i[6:0],key[i*8+:8]);
    for(i=0;i<16;i=i+1) usb_write(14'h06,i[6:0],pt[i*8+:8]);
    usb_write(14'h05,0,8'h01);          // GO
    $dumpon;                            // capture the encryption compute only
    repeat(60) @(posedge usb_clk);
    $dumpoff;
    repeat(540) @(posedge usb_clk);     // let ct settle, then read
    for(i=0;i<16;i=i+1) begin usb_read(14'h09,i[6:0],b); ct[i*8+:8]=b; end
    $display("PT=%032x", pt);
    $display("CT=%032x", ct);
    $display("%s", ct===128'h69c4e0d86a7b0430d8cdb78070b4c55a ? "NISTPASS" : "note:non-nist-pt");
    $finish;
  end
endmodule
