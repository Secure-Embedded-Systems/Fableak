// Description: Handshake wrapper around the fully unrolled combinational PRINCE datapath, presenting the same load_i /
// Authors: Dillibabu Shanmugam, Patrick Schaumont
// Affiliation: WPI
`default_nettype none

module prince_core (
    input  wire         clk,
    input  wire         load_i,
    input  wire [127:0] key_i,
    input  wire [127:0] data_i,
    output wire [127:0] data_o,
    output wire         busy_o
);

    reg  [63:0]  Msg_r;
    reg  [127:0] Key_r;
    reg  [63:0]  ct_r;
    reg          busy_r;

    wire [63:0]  cipher;

    PLcore u_plcore (
        .Msg    (Msg_r),
        .Key    (Key_r),
        .Cipher (cipher)
    );

    initial begin
        Msg_r  = 64'd0;
        Key_r  = 128'd0;
        ct_r   = 64'd0;
        busy_r = 1'b0;
    end

    always @(posedge clk) begin
        if (load_i) begin
            Msg_r  <= data_i[63:0];
            Key_r  <= key_i;
            busy_r <= 1'b1;
        end
        else if (busy_r) begin
            ct_r   <= cipher;
            busy_r <= 1'b0;
        end
    end

    assign data_o = {64'd0, ct_r};
    assign busy_o = busy_r;

endmodule

`default_nettype wire
