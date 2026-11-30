// Description: Drive the PRINCE CW305 vehicle through the real USB register interface and check the ciphertext against the
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`timescale 1ns/1ns

module tb_usb_prince;
  reg usb_clk=0, pll_clk1=0, pushbutton=0, tio_clkin=0;
  reg [20:0] usb_addr=0;
  reg usb_rdn=1, usb_wrn=1, usb_cen=1, usb_trigger=0;
  reg j16_sel=0, k16_sel=0, k15_sel=0, l14_sel=0;
  wire led1, led2, led3, tio_trigger, tio_clkout;
  reg [7:0] usb_drv=8'h00; reg drive=0;
  wire [7:0] usb_data = drive ? usb_drv : 8'hzz;

  cw305_top dut(
    .usb_clk(usb_clk), .usb_data(usb_data), .usb_addr(usb_addr),
    .usb_rdn(usb_rdn), .usb_wrn(usb_wrn), .usb_cen(usb_cen),
    .usb_trigger(usb_trigger),
    .j16_sel(j16_sel), .k16_sel(k16_sel), .k15_sel(k15_sel), .l14_sel(l14_sel),
    .pushbutton(pushbutton), .led1(led1), .led2(led2), .led3(led3),
    .pll_clk1(pll_clk1), .tio_trigger(tio_trigger),
    .tio_clkout(tio_clkout), .tio_clkin(tio_clkin));

  always #10 usb_clk = ~usb_clk;
  always #7  pll_clk1 = ~pll_clk1;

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

  reg [127:0] key, pt, ct;
  reg [63:0]  want;
  integer i, v, fails;
  reg [7:0] b;

  task run_vector(input [63:0] p, input [63:0] k0, input [63:0] k1,
                  input [63:0] expect_ct);
    begin
      key = {k0, k1};
      pt  = {64'd0, p};
      repeat(10) @(posedge usb_clk);
      for(i=0;i<16;i=i+1) usb_write(14'h0a, i[6:0], key[i*8+:8]);
      for(i=0;i<16;i=i+1) usb_write(14'h06, i[6:0], pt[i*8+:8]);
      repeat(20) @(posedge usb_clk);
      usb_write(14'h05, 0, 8'h01);              // GO
      repeat(600) @(posedge usb_clk);           // cloud settles, ct captured and resynced
      for(i=0;i<16;i=i+1) begin usb_read(14'h09, i[6:0], b); ct[i*8+:8]=b; end
      if (ct[63:0] === expect_ct)
        $display("PASS pt=%016x k0=%016x k1=%016x -> %016x", p, k0, k1, ct[63:0]);
      else begin
        fails = fails + 1;
        $display("FAIL pt=%016x k0=%016x k1=%016x -> %016x (want %016x)",
                 p, k0, k1, ct[63:0], expect_ct);
      end
      if (ct[127:64] !== 64'd0)
        $display("     note: upper half of CIPHEROUT not zero: %016x", ct[127:64]);
    end
  endtask

  initial begin
    fails = 0;
    pushbutton=0; repeat(5) @(posedge usb_clk);
    pushbutton=1; repeat(5) @(posedge usb_clk);
    usb_write(14'h00, 0, 8'h01);                // clock settings

    run_vector(64'h0000000000000000, 64'h0000000000000000,
               64'h0000000000000000, 64'h818665aa0d02dfda);
    run_vector(64'hffffffffffffffff, 64'h0000000000000000,
               64'h0000000000000000, 64'h604ae6ca03c20ada);
    run_vector(64'h0000000000000000, 64'hffffffffffffffff,
               64'h0000000000000000, 64'h9fb51935fc3df524);
    run_vector(64'h0000000000000000, 64'h0000000000000000,
               64'hffffffffffffffff, 64'h78a54cbe737bb7ef);
    run_vector(64'h0123456789abcdef, 64'h0000000000000000,
               64'hfedcba9876543210, 64'hae25ad3ca8fa9ccf);

    $display("");
    $display("USB-LEVEL PRINCE KAT: %s (%0d failures)",
             fails==0 ? "ALL PASS" : "FAILED", fails);
    $finish;
  end
endmodule
