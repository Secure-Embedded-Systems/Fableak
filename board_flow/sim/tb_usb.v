// Description: SAM3U-style register read and write test of cw305_top, RTL or synthesized netlist
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`timescale 1ns/1ps
module tb;
  reg usb_clk = 0; always #5.2 usb_clk = ~usb_clk;      // 96 MHz
  reg pll_clk1 = 0; always #50 pll_clk1 = ~pll_clk1;     // 10 MHz
  reg [20:0] usb_addr = 0; reg usb_rdn = 1, usb_wrn = 1, usb_cen = 1, usb_trigger = 0, pushbutton = 1;
  reg j16 = 0, k16 = 0, l14 = 0, k15 = 0, tio_clkin = 0;
  wire [7:0] usb_data; reg [7:0] dout = 8'hzz; reg drive = 0; assign usb_data = drive ? dout : 8'hzz;
  pullup p0(usb_data[0]); pullup p1(usb_data[1]); pullup p2(usb_data[2]); pullup p3(usb_data[3]);
  pullup p4(usb_data[4]); pullup p5(usb_data[5]); pullup p6(usb_data[6]); pullup p7(usb_data[7]);
  wire led1, led2, led3, tio_trigger, tio_clkout;
  cw305_top dut(.usb_clk(usb_clk), .usb_data(usb_data), .usb_addr(usb_addr), .usb_rdn(usb_rdn), .usb_wrn(usb_wrn), .usb_cen(usb_cen),
    .usb_trigger(usb_trigger), .j16_sel(j16), .k16_sel(k16), .l14_sel(l14), .k15_sel(k15), .pushbutton(pushbutton), .led1(led1), .led2(led2), .led3(led3),
    .pll_clk1(pll_clk1), .tio_trigger(tio_trigger), .tio_clkout(tio_clkout), .tio_clkin(tio_clkin));
  task wr(input [20:0] a, input [7:0] d); begin usb_addr = a; dout = d; drive = 1; #20 usb_cen = 0; usb_wrn = 0; #100 usb_wrn = 1; usb_cen = 1; #20 drive = 0; #40; end endtask
  task rd(input [20:0] a, output [7:0] d); begin usb_addr = a; #20 usb_cen = 0; usb_rdn = 0; #100 d = usb_data; usb_rdn = 1; usb_cen = 1; #60; end endtask
  reg [7:0] v; integer i, ok;
  initial begin
    #500;
    rd(21'h4 << 7, v); $display("IDENTIFY = %02x (expect 2e)", v);
    rd(21'h2 << 7, v); $display("CRYPT_TYPE = %02x (expect 02)", v);
    for (i = 0; i < 16; i = i + 1) wr((21'ha << 7) | i, i);
    ok = 0; for (i = 0; i < 16; i = i + 1) begin rd((21'ha << 7) | i, v); ok = ok + (v == i); end
    $display("key readback %0d/16", ok);
    wr(21'h1 << 7, 8'h1); #100 $display("led3 = %b (expect 1)", led3);
    $finish;
  end
endmodule
