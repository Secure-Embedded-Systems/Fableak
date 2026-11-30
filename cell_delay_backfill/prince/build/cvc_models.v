// Description: CVC cell models: correct function (from cells_sim) + specify blocks so CVC can annotate SDF IOPATH (L2 cell
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`timescale 1ps/1ps
module LUT6_2(output O6, output O5, input I0,I1,I2,I3,I4,I5);
  parameter [63:0] INIT = 0;
  wire [31:0] s5=I5?INIT[63:32]:INIT[31:0]; wire [15:0] s4=I4?s5[31:16]:s5[15:0];
  wire [7:0] s3=I3?s4[15:8]:s4[7:0]; wire [3:0] s2=I2?s3[7:4]:s3[3:0];
  wire [1:0] s1=I1?s2[3:2]:s2[1:0]; assign O6=I0?s1[1]:s1[0];
  wire [15:0] t4=I4?INIT[31:16]:INIT[15:0]; wire [7:0] t3=I3?t4[15:8]:t4[7:0];
  wire [3:0] t2=I2?t3[7:4]:t3[3:0]; wire [1:0] t1=I1?t2[3:2]:t2[1:0]; assign O5=I0?t1[1]:t1[0];
  specify
    (I0=>O6)=0;(I1=>O6)=0;(I2=>O6)=0;(I3=>O6)=0;(I4=>O6)=0;(I5=>O6)=0;
    (I0=>O5)=0;(I1=>O5)=0;(I2=>O5)=0;(I3=>O5)=0;(I4=>O5)=0;(I5=>O5)=0;
  endspecify
endmodule
module CARRY4(output [3:0] CO, O, input CI, CYINIT, input [3:0] DI, S);
  parameter [0:0] ADDER_THRESHOLD = 0;
  assign O = S ^ {CO[2:0], CI | CYINIT};
  assign CO[0]=S[0]?CI|CYINIT:DI[0]; assign CO[1]=S[1]?CO[0]:DI[1];
  assign CO[2]=S[2]?CO[1]:DI[2]; assign CO[3]=S[3]?CO[2]:DI[3];
  specify
    (S[0] => O[0])=0; (S[0] => CO[0])=0; (S[0] => O[1])=0; (S[0] => CO[1])=0;
    (S[0] => O[2])=0; (S[0] => CO[2])=0; (S[0] => O[3])=0; (S[0] => CO[3])=0;
    (S[1] => O[1])=0; (S[1] => CO[1])=0; (S[1] => O[2])=0; (S[1] => CO[2])=0;
    (S[1] => O[3])=0; (S[1] => CO[3])=0; (S[2] => O[2])=0; (S[2] => CO[2])=0;
    (S[2] => O[3])=0; (S[2] => CO[3])=0; (S[3] => O[3])=0; (S[3] => CO[3])=0;
    (CI => O[0])=0; (CI => CO[0])=0; (CYINIT => O[0])=0; (CYINIT => CO[0])=0;
    (CI => O[1])=0; (CI => CO[1])=0; (CYINIT => O[1])=0; (CYINIT => CO[1])=0;
    (CI => O[2])=0; (CI => CO[2])=0; (CYINIT => O[2])=0; (CYINIT => CO[2])=0;
    (CI => O[3])=0; (CI => CO[3])=0; (CYINIT => O[3])=0; (CYINIT => CO[3])=0;
  endspecify
endmodule
module FDRE(output reg Q, input C, CE, D, R);
  parameter [0:0] INIT=1'b0,IS_C_INVERTED=1'b0,IS_D_INVERTED=1'b0,IS_R_INVERTED=1'b0;
  initial Q<=INIT;
  always @(posedge C) if (R==!IS_R_INVERTED) Q<=1'b0; else if(CE) Q<=D^IS_D_INVERTED;
endmodule
module FDSE(output reg Q, input C, CE, D, S);
  parameter [0:0] INIT=1'b0,IS_C_INVERTED=1'b0,IS_D_INVERTED=1'b0,IS_S_INVERTED=1'b0;
  initial Q<=INIT;
  always @(posedge C) if (S==!IS_S_INVERTED) Q<=1'b1; else if(CE) Q<=D^IS_D_INVERTED;
endmodule
module IBUF(output O, input I); parameter IOSTANDARD="DEFAULT", IBUF_LOW_PWR="TRUE"; assign O=I; specify (I=>O)=0; endspecify endmodule
module OBUF(output O, input I); parameter SLEW="SLOW", DRIVE=12, IOSTANDARD="DEFAULT"; assign O=I; specify (I=>O)=0; endspecify endmodule
module IOBUF(inout IO, input I, input T, output O); parameter SLEW="SLOW", DRIVE=12, IOSTANDARD="DEFAULT";
  assign IO=T?1'bz:I; assign O=IO;
  specify (I=>IO)=0;(IO=>O)=0; endspecify
endmodule
module BUFGCTRL(output O, input I0,I1,S0,S1,CE0,CE1,IGNORE0,IGNORE1);
  parameter INIT_OUT=0,PRESELECT_I0="FALSE",PRESELECT_I1="FALSE";
  parameter [0:0] IS_CE0_INVERTED=0,IS_CE1_INVERTED=0,IS_S0_INVERTED=0,IS_S1_INVERTED=0,IS_IGNORE0_INVERTED=0,IS_IGNORE1_INVERTED=0;
  assign O = I0;   // I0=pll_clk1 selected in this design
endmodule
