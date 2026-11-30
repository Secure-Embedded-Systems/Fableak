`timescale 1ns/1ns
// Per-trace driver for the PRINCE CW305 vehicle, timed against the routed
// netlist.  Compile twice:
//
//   cvc +2012 +define+L2 tb_prince_trace.v dut_wrap.v prince_cw305_phys.v \
//             cvc_models.v prim_extra.v      -> IOPATH only  (cell timing)
//   cvc +2012            tb_prince_trace.v ...                -> routing timing (INTERCONNECT)
//
// Both SDFs are the *translated* ones from flow/build_{phys,l2_iopath}_sdf.py.
// nextpnr's raw SDF names cells in yosys-internal namespace and cannot annotate
// onto the site-named fasm2bels netlist -- it fails silently, leaving both runs
// at zero delay and byte-identical.
//
// Plusargs:  +pt=<16hex>  +key=<32hex>  +vcd=<path>
//
// The testbench timescale is 1ns, but cvc_models.v is 1ps/1ps and the SDF is
// (TIMESCALE 1ps), so the global precision is 1 ps and glitch widths survive at
// full resolution.  That matters: the whole experiment is about widths.
//
// Only the evaluation window is dumped.  PLcore is combinational, so all of the
// cipher's activity lives in the single crypt_clk cycle between the operand load
// edge and the ciphertext capture edge.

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
  // nextpnr closes crypt_clk at 33.50 MHz and the design was placed for the
  // CW305's 12 MHz target.  The AES testbench used #7 (71 MHz), which that
  // pipelined core tolerated; the unrolled PRINCE cloud is ~33 logic levels and
  // does NOT settle in 14 ns, so at #7 the capture edge samples a half-evaluated
  // cloud and the ciphertext comes out wrong under routing delays.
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
    // CVC ignores a $dumpoff issued at time 0 ("$dumpvars not set up"), which
    // silently leaves dumping ON for the whole run and produces a VCD of the
    // entire USB session instead of just the evaluation window.  Defer it.
    $dumpfile(vcdname); $dumpvars(0, dut.phys);
    @(posedge usb_clk); $dumpoff;

    pushbutton=0; repeat(5) @(posedge usb_clk);
    pushbutton=1; repeat(5) @(posedge usb_clk);
    usb_write(14'h00, 0, 8'h01);                       // clock settings

    for(i=0;i<16;i=i+1) usb_write(14'h0a, i[6:0], key[i*8+:8]);
    for(i=0;i<8; i=i+1) usb_write(14'h06, i[6:0], pt[i*8+:8]);
    for(i=8;i<16;i=i+1) usb_write(14'h06, i[6:0], 8'h00);

    // Let the 128-bit operand synchronisers settle before GO, which crosses
    // through cdc_pulse and would otherwise arrive first and latch a stale key.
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
