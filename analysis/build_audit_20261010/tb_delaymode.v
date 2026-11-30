`timescale 1ps/1ps
// Establishes the simulator's delay semantics, which the glitch model depends on.
// A transport-delay simulator propagates arbitrarily narrow pulses and so invents
// glitches that silicon filters; an inertial-delay simulator suppresses any pulse
// narrower than the driving element.  Both a plain gate delay and an SDF-style
// specify path are exercised, because the flow annotates IOPATH delays onto
// specify blocks.  124 ps is the LUT6 IOPATH delay of the annotated netlist.
module g_gate(input a, output y);  buf #124 b1(y, a);                       endmodule
module g_path(input a, output y);  buf b1(y, a);
                                   specify (a => y) = 124; endspecify       endmodule

module tb_delaymode;
  reg a; wire yg, yp; integer ng, np;
  g_gate ug(a, yg);
  g_path up(a, yp);
  always @(yg) begin ng = ng + 1; $display("  [%0t] gate  -> %b", $time, yg); end
  always @(yp) begin np = np + 1; $display("  [%0t] path  -> %b", $time, yp); end
  task pulse(input integer w); begin a = 1'b1; #(w); a = 1'b0; #(4000); end endtask
  initial begin
    ng = 0; np = 0; a = 1'b0; #2000;
    $display("element delay = 124 ps; two output events per surviving pulse");
    $display("== 40 ps pulse ==");  pulse(40);
    $display("== 100 ps pulse =="); pulse(100);
    $display("== 124 ps pulse =="); pulse(124);
    $display("== 300 ps pulse =="); pulse(300);
    $display("TOTAL events: gate=%0d path=%0d", ng, np);
    $finish;
  end
endmodule
