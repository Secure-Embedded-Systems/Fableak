// Description: board clock glue for the open flow, PLL1 crypto clock, USB clock, clock forwarded to the capture pin
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`default_nettype none
module clocks (
    input  wire        usb_clk,
    output wire        usb_clk_buf,
    input  wire        I_j16_sel,
    input  wire        I_k16_sel,
    input  wire [4:0]  I_clock_reg,
    input  wire        I_cw_clkin,
    input  wire        I_pll_clk1,
    output wire        O_cw_clkout,
    output wire        O_cryptoclk
);
    BUFGCTRL usb_bufg (.O(usb_clk_buf), .I0(usb_clk),   .I1(1'b0), .CE0(1'b1), .CE1(1'b0), .S0(1'b1), .S1(1'b0), .IGNORE0(1'b0), .IGNORE1(1'b0));
    BUFGCTRL pll_bufg (.O(O_cryptoclk), .I0(I_pll_clk1), .I1(1'b0), .CE0(1'b1), .CE1(1'b0), .S0(1'b1), .S1(1'b0), .IGNORE0(1'b0), .IGNORE1(1'b0));
    assign O_cw_clkout = I_pll_clk1;   // pre-buffer copy of the crypto clock
endmodule
