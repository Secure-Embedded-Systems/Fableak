// Description: CVC-only supplement: the single primitive present in the PRINCE physical netlist that cvc_models.v does not
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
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

`timescale 1ps/1ps
module MUXF7 (output O, input I0, input I1, input S);
  parameter UNUSED = 0;
  assign O = S ? I1 : I0;
  specify
    (I0 => O) = 0;
    (I1 => O) = 0;
    (S  => O) = 0;
  endspecify
endmodule

`timescale 1ps/1ps
module MUXF8 (output O, input I0, input I1, input S);
  parameter UNUSED = 0;
  assign O = S ? I1 : I0;
  specify
    (I0 => O) = 0;
    (I1 => O) = 0;
    (S  => O) = 0;
  endspecify
endmodule
