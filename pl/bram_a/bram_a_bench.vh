// zynq-selfmap probe design bram_a — what the bench holds the design to, for two memories. Written by make_bram_a.py
// from its own arithmetic, which is not the design's text.
localparam integer N = 2, N_FILLS = 8, N_ONES = 6, AS_LOADED = 5;
reg [5:0]  fill_k   [0:N_FILLS-1];    // a content
reg [31:0] fill_sig [0:N_FILLS-1];    // the signature of the memories filled with it
reg [5:0]  fill_o   [0:N_FILLS-1];    // another content
reg [31:0] fill_d   [0:N_FILLS-1];    // how many words differ from that one
reg [5:0]  one_s    [0:N_ONES-1];     // a site
reg [9:0]  one_i    [0:N_ONES-1];     // an address
reg [35:0] one_w0   [0:N_ONES-1];     // the word there as loaded
reg [35:0] one_w25  [0:N_ONES-1];     // and in content 25
initial begin
    fill_k[0] = 6'd7; fill_sig[0] = 32'h84210e7f; fill_o[0] = 6'd0; fill_d[0] = 32'd2048;
    fill_k[1] = 6'd0; fill_sig[1] = 32'h00000000; fill_o[1] = 6'd1; fill_d[1] = 32'd2048;
    fill_k[2] = 6'd1; fill_sig[2] = 32'h8c631c7f; fill_o[2] = 6'd9; fill_d[2] = 32'd1024;
    fill_k[3] = 6'd9; fill_sig[3] = 32'h331b3333; fill_o[3] = 6'd18; fill_d[3] = 32'd1024;
    fill_k[4] = 6'd18; fill_sig[4] = 32'h8c79ffff; fill_o[4] = 6'd24; fill_d[4] = 32'd2048;
    fill_k[5] = 6'd24; fill_sig[5] = 32'h767a0047; fill_o[5] = 6'd25; fill_d[5] = 32'd2048;
    fill_k[6] = 6'd25; fill_sig[6] = 32'h7d956423; fill_o[6] = 6'd43; fill_d[6] = 32'd2048;
    fill_k[7] = 6'd43; fill_sig[7] = 32'h60753684; fill_o[7] = 6'd7; fill_d[7] = 32'd2048;
    one_s[0] = 6'd0; one_i[0] = 10'd0; one_w0[0] = 36'h7841783ff; one_w25[0] = 36'hb6ad6448e;
    one_s[1] = 6'd0; one_i[1] = 10'd1; one_w0[1] = 36'h503b49801; one_w25[1] = 36'h9c933dd7a;
    one_s[2] = 6'd1; one_i[2] = 10'd513; one_w0[2] = 36'h84d3abdff; one_w25[2] = 36'h9742fb6df;
    one_s[3] = 6'd1; one_i[3] = 10'd1023; one_w0[3] = 36'h2e2ca9e3c; one_w25[3] = 36'hf23f5840a;
    one_s[4] = 6'd0; one_i[4] = 10'd77; one_w0[4] = 36'h8483850d4; one_w25[4] = 36'h29ef2bcf5;
    one_s[5] = 6'd1; one_i[5] = 10'd1022; one_w0[5] = 36'h0b038257f; one_w25[5] = 36'h0d81fced1;
end
