// zynq-selfmap probe design bram_b — what the bench holds the design to, for four memories. Written by make_bram_b.py
// from its own arithmetic, which is not the design's text. The passes of the bench end after DEPTH words of a memory;
// the values named `whole` are of passes over all 1,024.
localparam integer N = 4, N_FILLS = 8, N_ONES = 6, N_ONES_B = 7, AS_LOADED = 5, DEPTH = 32, WORDS_B = 960, WHOLE_WORDS_B = 30720;
localparam [31:0] LOG_LAST = 32'h8000041f;      // what the log says of the last event it holds, in a sweep of content 25 over content 24
localparam [31:0] WHOLE_SIG = 32'h9ffd4f82, WHOLE_SIG_B = 32'h45e67f69;
reg [5:0]  fill_k     [0:N_FILLS-1];    // a content
reg [31:0] fill_sig   [0:N_FILLS-1];    // the signature of the memories filled with it, through port A
reg [31:0] fill_sig_b [0:N_FILLS-1];    // and through port B
reg [5:0]  fill_o     [0:N_FILLS-1];    // another content
reg [31:0] fill_d     [0:N_FILLS-1];    // how many words of port A differ from that one
reg [31:0] fill_d_b   [0:N_FILLS-1];    // and how many of port B
reg [6:0]  one_h      [0:N_ONES-1];     // a half
reg [9:0]  one_i      [0:N_ONES-1];     // an address
reg [17:0] one_w0     [0:N_ONES-1];     // the word there as loaded
reg [17:0] one_w25    [0:N_ONES-1];     // and after a fill with content 25, which goes as far as the passes do
reg [6:0]  oneb_h     [0:N_ONES_B-1];   // a half
reg [9:0]  oneb_i     [0:N_ONES_B-1];   // an address of port A
reg [3:0]  oneb_t     [0:N_ONES_B-1];   // a data bit of that word
reg [8:0]  oneb_w0    [0:N_ONES_B-1];   // the word of port B that holds it, as loaded
initial begin
    fill_k[0] = 6'd6; fill_sig[0] = 32'he7ffffff; fill_sig_b[0] = 32'hf7ffffff; fill_o[0] = 6'd0; fill_d[0] = 32'd128; fill_d_b[0] = 32'd64;
    fill_k[1] = 6'd0; fill_sig[1] = 32'h00000000; fill_sig_b[1] = 32'h00000000; fill_o[1] = 6'd1; fill_d[1] = 32'd128; fill_d_b[1] = 32'd960;
    fill_k[2] = 6'd1; fill_sig[2] = 32'he7ffffff; fill_sig_b[2] = 32'h5295ad6b; fill_o[2] = 6'd9; fill_d[2] = 32'd64; fill_d_b[2] = 32'd480;
    fill_k[3] = 6'd9; fill_sig[3] = 32'hc3c3c3c3; fill_sig_b[3] = 32'h7bbbef48; fill_o[3] = 6'd17; fill_d[3] = 32'd64; fill_d_b[3] = 32'd480;
    fill_k[4] = 6'd17; fill_sig[4] = 32'hf7ffffff; fill_sig_b[4] = 32'he73dffff; fill_o[4] = 6'd24; fill_d[4] = 32'd128; fill_d_b[4] = 32'd616;
    fill_k[5] = 6'd24; fill_sig[5] = 32'h7801aa35; fill_sig_b[5] = 32'h73bb924f; fill_o[5] = 6'd25; fill_d[5] = 32'd128; fill_d_b[5] = 32'd635;
    fill_k[6] = 6'd25; fill_sig[6] = 32'h22c902af; fill_sig_b[6] = 32'hc810bcc7; fill_o[6] = 6'd43; fill_d[6] = 32'd128; fill_d_b[6] = 32'd632;
    fill_k[7] = 6'd43; fill_sig[7] = 32'hfe2eef7e; fill_sig_b[7] = 32'h9bc6f2e0; fill_o[7] = 6'd6; fill_d[7] = 32'd128; fill_d_b[7] = 32'd624;
    one_h[0] = 7'd0; one_i[0] = 10'd0; one_w0[0] = 18'h262fa; one_w25[0] = 18'h34674;
    one_h[1] = 7'd0; one_i[1] = 10'd1; one_w0[1] = 18'h1d8ec; one_w25[1] = 18'h16b4b;
    one_h[2] = 7'd1; one_i[2] = 10'd513; one_w0[2] = 18'h0aeb1; one_w25[2] = 18'h0aeb1;
    one_h[3] = 7'd3; one_i[3] = 10'd1023; one_w0[3] = 18'h303e0; one_w25[3] = 18'h303e0;
    one_h[4] = 7'd2; one_i[4] = 10'd29; one_w0[4] = 18'h04c97; one_w25[4] = 18'h01ea6;
    one_h[5] = 7'd1; one_i[5] = 10'd1022; one_w0[5] = 18'h00971; one_w25[5] = 18'h00971;
    oneb_h[0] = 7'd0; oneb_i[0] = 10'd5; oneb_t[0] = 4'd0; oneb_w0[0] = 9'h000;
    oneb_h[1] = 7'd0; oneb_i[1] = 10'd5; oneb_t[1] = 4'd11; oneb_w0[1] = 9'h000;
    oneb_h[2] = 7'd1; oneb_i[2] = 10'd513; oneb_t[2] = 4'd6; oneb_w0[2] = 9'h002;
    oneb_h[3] = 7'd1; oneb_i[3] = 10'd513; oneb_t[3] = 4'd7; oneb_w0[3] = 9'h002;
    oneb_h[4] = 7'd2; oneb_i[4] = 10'd29; oneb_t[4] = 4'd9; oneb_w0[4] = 9'h00c;
    oneb_h[5] = 7'd3; oneb_i[5] = 10'd1023; oneb_t[5] = 4'd3; oneb_w0[5] = 9'h1e0;
    oneb_h[6] = 7'd3; oneb_i[6] = 10'd1023; oneb_t[6] = 4'd12; oneb_w0[6] = 9'h103;
end
