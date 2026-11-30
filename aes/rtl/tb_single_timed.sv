// Description: Single-trace AES testbench with SDF timing
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`timescale 1ns/1ps
`ifndef SDF_FILE
 `ifndef SDF_FILE
 `define SDF_FILE "work/aes_pnr_cvc.sdf"
`endif
`endif
module tb_trace;                          
    reg clk=0, rst=1, start=0;
    reg [127:0] pt, key;
    wire [127:0] ct, state_o; wire done; wire [3:0] round_o;
    integer trace_id; integer fd;
    reg [8*128:1] vcdname, ctname;
    aes128 dut(.clk(clk),.rst(rst),.start(start),.pt(pt),.key(key),
               .ct(ct),.done(done),.state_o(state_o),.round_o(round_o));
    always #5 clk=~clk;
    initial begin
        key = 128'h2b7e151628aed2a6abf7158809cf4f3c;
        if (!$value$plusargs("PT=%h", pt)) pt = 128'h0;
        if (!$value$plusargs("TID=%d", trace_id)) trace_id = 0;
        if (!$value$plusargs("VCD=%s", vcdname)) vcdname = "single_timed.vcd";
        if (!$value$plusargs("CT=%s", ctname))   ctname  = "single_timed_ct.txt";
        $sdf_annotate(`SDF_FILE, dut);    
        fd = $fopen(ctname,"w");
        $dumpfile(vcdname);
        $dumpvars(1, tb_trace.dut);
        $dumpvars(0, tb_trace.trace_id);
        $dumpvars(0, tb_trace.state_o);
        $dumpvars(0, tb_trace.ct);
        $dumpvars(0, tb_trace.round_o);
        @(negedge clk); rst=1; @(negedge clk); @(negedge clk); rst=0;
        @(negedge clk); start=1; @(negedge clk); start=0;
        wait(done); @(negedge clk); @(negedge clk);
        $fwrite(fd, "%0d %032x %032x\n", trace_id, pt, ct);
        $fclose(fd);
        $finish;
    end
endmodule
