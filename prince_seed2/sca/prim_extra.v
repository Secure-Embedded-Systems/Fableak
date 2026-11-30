// Description: Behavioral IOBUF for iverilog (cells_sim.v ships it as a blackbox)
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`timescale 1ps/1ps
module IOBUF (inout IO, input I, input T, output O);
  assign IO = T ? 1'bz : I;
  assign O  = IO;
endmodule

`timescale 1ps/1ps
module ODDR (
    output reg Q,
    input      C,
    input      CE,
    input      D1,
    input      D2,
    input      R,
    input      S
);
  parameter DDR_CLK_EDGE   = "OPPOSITE_EDGE";
  parameter INIT           = 1'b0;
  parameter SRTYPE         = "SYNC";
  parameter IS_C_INVERTED  = 1'b0;
  parameter IS_D1_INVERTED = 1'b0;
  parameter IS_D2_INVERTED = 1'b0;

  wire c  = IS_C_INVERTED  ? ~C  : C;
  wire d1 = IS_D1_INVERTED ? ~D1 : D1;
  wire d2 = IS_D2_INVERTED ? ~D2 : D2;

  initial Q = INIT;

  always @(posedge c)
    if (R)       Q <= 1'b0;
    else if (S)  Q <= 1'b1;
    else if (CE) Q <= d1;

  always @(negedge c)
    if (R)       Q <= 1'b0;
    else if (S)  Q <= 1'b1;
    else if (CE) Q <= d2;
endmodule
