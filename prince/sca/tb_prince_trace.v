// Description: Per-trace driver for the PRINCE CW305 vehicle, timed against the routed netlist
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`timescale 1ns/1ns

module tb_prince_trace;
  reg usb_clk=0, pll_clk1=0, pushbutton=0, tio_clkin=0;
  reg [20:0] usb_addr=0;
  reg usb_rdn=1, usb_wrn=1, usb_cen=1, usb_trigger=0;
  reg j16_sel=0, k16_sel=0, k15_sel=0, l14_sel=0;
  wire led1, led2, led3, tio_trigger, tio_clkout;
  reg [7:0] usb_drv=8'h00; reg drive=0;
  wire [7:0] usb_data = drive ? usb_drv : 8'hzz;

  cw305_top_rtl dut(
    .usb_clk(usb_clk), .usb_data(usb_data), .usb_addr(usb_addr),
    .usb_rdn(usb_rdn), .usb_wrn(usb_wrn), .usb_cen(usb_cen),
    .usb_trigger(usb_trigger),
    .j16_sel(j16_sel), .k16_sel(k16_sel), .k15_sel(k15_sel), .l14_sel(l14_sel),
    .pushbutton(pushbutton), .led1(led1), .led2(led2), .led3(led3),
    .pll_clk1(pll_clk1), .tio_trigger(tio_trigger),
    .tio_clkout(tio_clkout), .tio_clkin(tio_clkin));

  always #10 usb_clk = ~usb_clk;
  always #42 pll_clk1 = ~pll_clk1;          // 84 ns period, 11.9 MHz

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

  reg [63:0]  pt;
  reg [127:0] key;
  reg [127:0] ct;
  reg [1023:0] vcdname;
  integer i; reg [7:0] b;

  initial begin
    if(!$value$plusargs("pt=%h",  pt))  pt  = 64'h0123456789abcdef;
    if(!$value$plusargs("key=%h", key)) key = 128'h0000000000000000fedcba9876543210;
    if(!$value$plusargs("vcd=%s", vcdname)) vcdname = "prince_trace.vcd";

`ifdef L2
    $sdf_annotate("prince_cw305_l2_iopath.sdf", dut.phys);   // cell timing only
`elsif FULL
    $sdf_annotate("prince_cw305_full.sdf", dut.phys);        // cells + routing
`else
    $sdf_annotate("prince_cw305_phys.sdf", dut.phys);        // routing timing only
`endif
    $dumpfile(vcdname); $dumpvars(0, dut.phys);
    @(posedge usb_clk); $dumpoff;

    pushbutton=0; repeat(5) @(posedge usb_clk);
    pushbutton=1; repeat(5) @(posedge usb_clk);
    usb_write(14'h00, 0, 8'h01);                       // clock settings

    for(i=0;i<16;i=i+1) usb_write(14'h0a, i[6:0], key[i*8+:8]);
    for(i=0;i<8; i=i+1) usb_write(14'h06, i[6:0], pt[i*8+:8]);
    for(i=8;i<16;i=i+1) usb_write(14'h06, i[6:0], 8'h00);

    repeat(20) @(posedge usb_clk);

    usb_write(14'h05, 0, 8'h01);                       // GO
    $dumpon;                                           // capture the evaluation
    repeat(120) @(posedge usb_clk);       // >= 2 crypt cycles at 11.9 MHz
    $dumpoff;

    repeat(1200) @(posedge usb_clk);
    repeat(10) @(posedge usb_clk);                     // bus turnaround
    for(i=0;i<16;i=i+1) begin usb_read(14'h09, i[6:0], b); ct[i*8+:8]=b; end

    $display("PT=%016x", pt);
    $display("KEY=%032x", key);
    $display("CT=%016x", ct[63:0]);
    $finish;
  end
endmodule
