// zynq-selfmap probe design bram_b — bench: an AXI3 master, as M_AXI_GP0 is one, in front of the copied AXI3 front
// and the register file, with Vivado's simulation models of the block RAM of 18 Kb and of DNA_PORT. The master's
// tasks are those of pl/bram_a/tb_bram_a.v, word for word, with a longer wait: a check through port B of the
// narrowest width reads sixteen words for each word of port A.
//
// Four memories, not 120 — one of each width of port B — and passes that end after 32 words of each; run with the
// parameter WHOLE set, it reads the memories as loaded over all 1,024 words through either port, and no more. What it holds, against values pl/bram_b/make_bram_b.py
// wrote from its own arithmetic (bram_b_bench.vh):
//   - every register does what pl/bram_b/design.json says;
//   - the memories as loaded are content 24, by the signature, by a check, and word by word where it is asked,
//     through port A and through port B at each of its four widths;
//   - a fill with each of eight contents is that content by the signature and by a check through either port; a
//     check against another content counts the words that differ, of either port, and changes nothing;
//   - a word the host writes is there and no other word changed; nothing is written with the clock stopped, to a
//     half that is none, or while the sweep goes;
//   - a transfer behind a fill or a check is answered when it is done and not before; the sweep goes on behind
//     transfers, counts its passes, ends at the end of a pass, and writes what it finds unlike into the log;
//   - a memory is enabled in one clock edge for each word the machine reads or writes and in no other, one port of
//     one memory at a time; with the clock of the memories stopped nothing is begun;
//   - an output of either port that moves while nothing is enabled is said, half by half, counted, and written into
//     the log with what it then showed; all of it is forgotten when told;
//   - the 57 bits of DNA_PORT come in whole and in order;
//   - every transfer is answered — every wait here is bounded, and the bench ends by itself after 25 failures (after
//     the first, when it is run with +first).

`timescale 1ns/1ps
`default_nettype none

module tb_bram_b;
    parameter integer WHOLE = 0;                        // 1: the passes go over all 1,024 words, and only the memories as loaded are checked
    localparam integer TIMEOUT = 400000;
    localparam [1:0] OKAY = 2'b00;
    localparam [31:0] R_ID = 32'h00, R_COMMAND = 32'h04, R_COUNT = 32'h08, R_WORD = 32'h0C,
                      R_DATA = 32'h10, R_PARITY = 32'h14, R_SIGNATURE = 32'h18, R_OTHER = 32'h1C;
    localparam [31:0] DO_FILL = 32'h100, DO_CHECK = 32'h200, DO_SWEEP = 32'h300, DO_END = 32'h400, DO_FORGET = 32'h500, DO_CHECK_B = 32'h600, DO_PUT = 32'h700;
    localparam [31:0] SHOW_DIFFER = 32'h0000, SHOW_PASSES = 32'h1000, SHOW_STATE = 32'h2000, SHOW_DNA_LOW = 32'h3000, SHOW_DNA_HIGH = 32'h4000,
                      SHOW_RECORD = 32'h5000, SHOW_LOG = 32'h6000;
    localparam [31:0] THROUGH_B = 32'h8000_0000;
    localparam [31:0] STOP = 32'h8000;
    localparam [56:0] DNA = 57'h1A5_C3F0_9B6E_2D47;     // what the model of DNA_PORT is given here
`include "bram_b_bench.vh"
    localparam [9:0] LAST = WHOLE ? 10'd1023 : DEPTH - 1;
    localparam integer PASS_WORDS = (LAST + 1) * N, PASS_EDGES = 4 * PASS_WORDS;

    integer failures = 0, checks = 0;
    reg clk = 0; always #5 clk = ~clk;
    reg rst_n = 0;

    reg  [11:0] awid = 0, wid = 0, arid = 0;
    reg  [31:0] awaddr = 0, wdata = 0, araddr = 0;
    reg  [3:0]  awlen = 0, arlen = 0, wstrb = 4'hF;
    reg  [2:0]  awsize = 3'b010, arsize = 3'b010;
    reg  [1:0]  awburst = 2'b01, arburst = 2'b01;
    reg         awvalid = 0, wvalid = 0, wlast = 0, bready = 0, arvalid = 0, rready = 0;
    wire        awready, wready, bvalid, arready, rvalid, rlast;
    wire [11:0] bid, rid;
    wire [1:0]  bresp, rresp;
    wire [31:0] rdata;

    wire [15:0] m_awaddr, m_araddr;
    wire [31:0] m_wdata, m_rdata;
    wire [3:0]  m_wstrb;
    wire [1:0]  m_bresp, m_rresp;
    wire        m_awvalid, m_awready, m_wvalid, m_wready, m_bvalid, m_bready, m_arvalid, m_arready, m_rvalid, m_rready;

    carrier_axi3_lite #(.ID_W(12), .ADDR_W(16)) front (
        .clk(clk), .rst_n(rst_n),
        .s_awid(awid), .s_awaddr(awaddr), .s_awlen(awlen), .s_awsize(awsize), .s_awburst(awburst), .s_awvalid(awvalid), .s_awready(awready),
        .s_wid(wid), .s_wdata(wdata), .s_wstrb(wstrb), .s_wlast(wlast), .s_wvalid(wvalid), .s_wready(wready),
        .s_bid(bid), .s_bresp(bresp), .s_bvalid(bvalid), .s_bready(bready),
        .s_arid(arid), .s_araddr(araddr), .s_arlen(arlen), .s_arsize(arsize), .s_arburst(arburst), .s_arvalid(arvalid), .s_arready(arready),
        .s_rid(rid), .s_rdata(rdata), .s_rresp(rresp), .s_rlast(rlast), .s_rvalid(rvalid), .s_rready(rready),
        .m_awaddr(m_awaddr), .m_awvalid(m_awvalid), .m_awready(m_awready), .m_wdata(m_wdata), .m_wstrb(m_wstrb), .m_wvalid(m_wvalid), .m_wready(m_wready),
        .m_bresp(m_bresp), .m_bvalid(m_bvalid), .m_bready(m_bready),
        .m_araddr(m_araddr), .m_arvalid(m_arvalid), .m_arready(m_arready), .m_rdata(m_rdata), .m_rresp(m_rresp), .m_rvalid(m_rvalid), .m_rready(m_rready));

    // the memories' clock: the design's own, closed while the register file says stop (the top level has a BUFGCE there)
    wire mem_stop;
    wire clk_mem = clk & ~mem_stop;
    bram_b_regs #(.N_HALVES(N), .LAST_ADDRESS(LAST), .SIM_DNA(DNA)) regs (
        .clk(clk), .clk_mem(clk_mem), .mem_stop(mem_stop), .rst_n(rst_n),
        .s_awaddr(m_awaddr), .s_awvalid(m_awvalid), .s_awready(m_awready), .s_wdata(m_wdata), .s_wstrb(m_wstrb), .s_wvalid(m_wvalid), .s_wready(m_wready),
        .s_bresp(m_bresp), .s_bvalid(m_bvalid), .s_bready(m_bready),
        .s_araddr(m_araddr), .s_arvalid(m_arvalid), .s_arready(m_arready), .s_rdata(m_rdata), .s_rresp(m_rresp), .s_rvalid(m_rvalid), .s_rready(m_rready));

    // A design that fails at all fails often, and a slave that does not answer makes every transfer run out its
    // wait: after 25 failures the bench says where it stands and ends.
    task fail(input [8*96-1:0] what);
        begin
            failures = failures + 1; $display("FAIL at %0t: %0s", $time, what);
            if (failures >= 25 || $test$plusargs("first")) begin $display("BRAM_B BENCH FAIL: %0d failures, and the bench goes no further", failures); $finish; end
        end
    endtask
    task check(input ok, input [8*96-1:0] what);
        begin checks = checks + 1; if (ok !== 1'b1) fail(what); end       // what is not known to hold does not pass
    endtask

    // A channel's handshake, as a clocked master sees it: the valid is raised after a falling edge, and at each
    // rising edge the ready is looked at as it stood before that edge. Every wait is bounded.
    reg seen;
    // one write of one beat, as the general-purpose master makes it
    reg [11:0] next_id = 12'h5A0;
    task axi_write(input [31:0] addr, input [31:0] data, input [3:0] strb);
        integer n;
        begin
            next_id = next_id + 1;
            @(negedge clk);
            awid = next_id; awaddr = addr; awlen = 0; awvalid = 1;
            seen = 0; n = 0;
            while (!seen && n < TIMEOUT) begin @(posedge clk); seen = awready; n = n + 1; end
            if (!seen) fail("the write address was never taken");
            @(negedge clk); awvalid = 0;
            wid = next_id; wdata = data; wstrb = strb; wlast = 1; wvalid = 1;
            seen = 0; n = 0;
            while (!seen && n < TIMEOUT) begin @(posedge clk); seen = wready; n = n + 1; end
            if (!seen) fail("the write data was never taken");
            @(negedge clk); wvalid = 0; wlast = 0; bready = 1;
            seen = 0; n = 0;
            while (!seen && n < TIMEOUT) begin
                @(posedge clk); seen = bvalid; n = n + 1;
                if (seen) begin
                    if (bid !== next_id) fail("the write response has another ID");
                    if (bresp !== OKAY) fail("the write response is not OKAY");
                end
            end
            if (!seen) fail("no write response");
            @(negedge clk); bready = 0;
        end
    endtask

    // one read of `beats` beats; the data of the last beat is returned
    reg [31:0] got;
    task axi_read(input [31:0] addr, input integer beats);
        integer n, b;
        begin
            next_id = next_id + 1;
            @(negedge clk);
            arid = next_id; araddr = addr; arlen = beats - 1; arvalid = 1;
            seen = 0; n = 0;
            while (!seen && n < TIMEOUT) begin @(posedge clk); seen = arready; n = n + 1; end
            if (!seen) fail("the read address was never taken");
            @(negedge clk); arvalid = 0; rready = 1;
            for (b = 0; b < beats; b = b + 1) begin
                seen = 0; n = 0;
                while (!seen && n < TIMEOUT) begin
                    @(posedge clk); seen = rvalid; n = n + 1;
                    if (seen) begin
                        got = rdata;
                        if (rid !== next_id) fail("the read data has another ID");
                        if (rresp !== OKAY) fail("the read response is not OKAY");
                        if (rlast !== (b == beats - 1)) fail("RLAST is not on the last beat and only there");
                    end
                end
                if (!seen) fail("no read data");
            end
            @(negedge clk); rready = 0;
        end
    endtask



    // every edge at which a port of a memory is enabled is counted, and no two are ever enabled at one edge
    integer enabled = 0, enabled_b = 0, two_at_once = 0, e;
    integer ones, ones_b;
    always @(posedge clk) begin
        ones = 0; ones_b = 0;
        for (e = 0; e < N; e = e + 1) begin
            if (regs.en_a[e] !== 1'b0) ones = ones + 1;                             // an enable that is not known to be low counts
            if (regs.en_b[e] !== 1'b0) ones_b = ones_b + 1;
        end
        if (!rst_n) begin ones = 0; ones_b = 0; end
        if (ones + ones_b > 1) two_at_once = two_at_once + 1;
        enabled = enabled + ones;
        enabled_b = enabled_b + ones_b;
    end

    task command(input [31:0] v); axi_write(R_COMMAND, v, 4'hF); endtask
    task other(input [31:0] show); begin command(show); axi_read(R_OTHER, 1); end endtask
    task one_word(input [6:0] half, input [9:0] index, output [17:0] w);
        begin
            axi_write(R_WORD, {9'd0, half, 6'd0, index}, 4'hF);
            axi_read(R_DATA, 1); w[15:0] = got[15:0];
            if (got[31:16] !== 16'd0) fail("DATA has more than sixteen bits");
            axi_read(R_PARITY, 1); w[17:16] = got[1:0];
            if (got[31:2] !== 30'd0) fail("PARITY has more than two bits");
        end
    endtask
    task one_word_b(input [6:0] half, input [9:0] index, input [3:0] t, output [8:0] w);
        begin
            axi_write(R_WORD, THROUGH_B | {9'd0, half, t, 2'd0, index}, 4'hF);
            axi_read(R_DATA, 1); w[7:0] = got[7:0];
            if (got[31:8] !== 24'd0) fail("DATA of a word of port B has more than eight bits");
            axi_read(R_PARITY, 1); w[8] = got[0];
            if (got[31:1] !== 31'd0) fail("PARITY of a word of port B has more than one bit");
        end
    endtask
    task put_word(input [6:0] half, input [9:0] index, input [17:0] v);
        begin
            axi_write(R_DATA, {16'd0, v[15:0]}, 4'hF);
            axi_write(R_PARITY, {30'd0, v[17:16]}, 4'hF);
            axi_write(R_WORD, {9'd0, half, 6'd0, index}, 4'hF);
            command(DO_PUT);
        end
    endtask
    reg [31:0] l0, l1, l2;
    task log_entry(input [5:0] at);
        begin
            other(SHOW_LOG | {26'd0, at});           l0 = got;
            other(SHOW_LOG | 32'h40 | {26'd0, at});  l1 = got;
            other(SHOW_LOG | 32'h80 | {26'd0, at});  l2 = got;
        end
    endtask

    integer x, en0, enb0, t0;
    reg [17:0] w;
    reg [8:0]  wb;
    reg [31:0] c0, c1;
    initial begin
        repeat (4) @(negedge clk); rst_n = 1; repeat (70) @(negedge clk);

        // ---- the registers
        axi_read(R_ID, 1);        check(got === 32'h4252_4231, "ID is not BRB1");
        axi_read(R_COUNT, 1);     c0 = got;
        axi_read(R_COUNT, 1);     check(got !== c0, "COUNT does not count");
        axi_read(R_COMMAND, 1);   check(got === 32'd0, "COMMAND is not zero after the reset");
        axi_read(32'h20, 1);      check(got === 32'd0, "what is no register does not read zero");
        axi_write(32'h20, 32'hFFFF_FFFF, 4'hF);
        axi_write(R_ID, 32'hFFFF_FFFF, 4'hF);
        axi_read(R_ID, 1);        check(got === 32'h4252_4231, "a write changed ID");
        other(SHOW_STATE);        check(got === 32'd4, "the state is not: nothing moved, the clock runs, the 57 bits are in");
        other(SHOW_DNA_LOW);      check(got === DNA[31:0], "the low bits of DNA_PORT");
        other(SHOW_DNA_HIGH);     check(got === {7'd0, DNA[56:32]}, "the high bits of DNA_PORT");
        check(enabled == 0 && enabled_b == 0, "a memory was enabled before anything was asked");

        // ---- the one run over all 1,024 words: the memories as loaded, through either port, and no more
        if (WHOLE) begin
            command(DO_CHECK | 32'd24);
            axi_read(R_SIGNATURE, 1); check(got === WHOLE_SIG, "the signature of the whole memories as loaded is not that of content 24");
            other(SHOW_DIFFER);       check(got === 32'd0, "as loaded, a word of the whole memories differs from content 24");
            command(DO_CHECK_B | 32'd24);
            axi_read(R_SIGNATURE, 1); check(got === WHOLE_SIG_B, "the signature of the whole memories through port B as loaded is not that of content 24");
            other(SHOW_DIFFER);       check(got === 32'd0, "as loaded, a word of port B of the whole memories differs from content 24");
            check(enabled == 1024 * N && enabled_b == WHOLE_WORDS_B, "a check of the whole memories did not enable a port once for each of its words");
            if (failures == 0) $display("BRAM_B BENCH PASS: %0d checks, the memories whole", checks);
            else               $display("BRAM_B BENCH FAIL: %0d of %0d checks, the memories whole", failures, checks);
            $finish;
        end

        // ---- as loaded: content 24, word by word through either port, by a check and by the signature
        for (x = 0; x < N_ONES; x = x + 1) begin
            one_word(one_h[x], one_i[x], w);
            check(w === one_w0[x], "a word as loaded is not content 24");
        end
        check(enabled == N_ONES && enabled_b == 0, "a word read through WORD enabled a memory more than once, or not at all");
        axi_read(R_WORD, 1);      check(got === {9'd0, one_h[N_ONES-1], 6'd0, one_i[N_ONES-1]}, "WORD does not read as written");
        en0 = enabled;
        axi_write(R_WORD, (N << 16) | 32'd3, 4'hF);      // a half there is none of: nothing is read
        axi_read(R_DATA, 1);      check(got === {16'd0, one_w0[N_ONES-1][15:0]}, "a half that is none changed DATA");
        check(enabled == en0, "a half that is none enabled a memory");
        for (x = 0; x < N_ONES_B; x = x + 1) begin
            one_word_b(oneb_h[x], oneb_i[x], oneb_t[x], wb);
            check(wb === oneb_w0[x], "a word of port B as loaded is not what the rule for widths gives");
        end
        check(enabled == en0 && enabled_b == N_ONES_B, "a word read through port B enabled a port more than once, or the other port");
        axi_read(R_WORD, 1);      check(got === (THROUGH_B | {9'd0, oneb_h[N_ONES_B-1], oneb_t[N_ONES_B-1], 2'd0, oneb_i[N_ONES_B-1]}), "WORD does not read as written for port B");
        command(DO_CHECK | 32'd24);
        axi_read(R_SIGNATURE, 1); check(got === fill_sig[AS_LOADED], "the signature as loaded is not that of content 24");
        other(SHOW_DIFFER);       check(got === 32'd0, "as loaded, a word differs from content 24");
        check(enabled == en0 + PASS_WORDS, "a check enabled a memory more or less than once a word");
        enb0 = enabled_b;
        command(DO_CHECK_B | 32'd24);
        axi_read(R_SIGNATURE, 1); check(got === fill_sig_b[AS_LOADED], "the signature through port B as loaded is not that of content 24");
        other(SHOW_DIFFER);       check(got === 32'd0, "as loaded, a word of port B differs from content 24");
        check(enabled_b == enb0 + WORDS_B && enabled == en0 + PASS_WORDS, "a check through port B did not enable port B once for each of its words, and nothing else");

        // ---- each content: filled, checked through either port, and held against another
        for (x = 0; x < N_FILLS; x = x + 1) begin
            en0 = enabled; enb0 = enabled_b;
            command(DO_FILL | fill_k[x]);
            command(DO_CHECK | fill_k[x]);
            axi_read(R_SIGNATURE, 1); check(got === fill_sig[x], "the signature of a content that was filled");
            other(SHOW_DIFFER);       check(got === 32'd0, "a word differs from the content that was filled");
            command(DO_CHECK | fill_o[x]);
            other(SHOW_DIFFER);       check(got === fill_d[x], "the words that differ from another content");
            axi_read(R_SIGNATURE, 1); check(got === fill_sig[x], "a check against another content changed what the memories hold");
            command(DO_CHECK_B | fill_k[x]);
            axi_read(R_SIGNATURE, 1); check(got === fill_sig_b[x], "the signature through port B of a content that was filled");
            other(SHOW_DIFFER);       check(got === 32'd0, "a word of port B differs from the content that was filled");
            command(DO_CHECK_B | fill_o[x]);
            other(SHOW_DIFFER);       check(got === fill_d_b[x], "the words of port B that differ from another content");
            check(enabled == en0 + 3 * PASS_WORDS && enabled_b == enb0 + 2 * WORDS_B, "a fill and four checks enabled a port more or less than once a word each");
        end
        command(DO_FILL | 32'd25);
        for (x = 0; x < N_ONES; x = x + 1) begin
            one_word(one_h[x], one_i[x], w);
            check(w === one_w25[x], "a word of content 25 after the fill");
        end
        command(DO_FILL | 32'd44);                                 // a content there is none of: nothing is begun
        command(DO_CHECK | 32'd25);
        other(SHOW_DIFFER);       check(got === 32'd0, "a content that is none was filled");

        // ---- a word the host writes
        en0 = enabled;
        put_word(7'd2, 10'd29, ~one_w25[4]);
        axi_read(R_DATA, 1);      check(got === {16'd0, one_w25[4][15:0]}, "DATA does not read the word last read, but the word to be written");
        check(enabled == en0 + 2, "a word written by the host enabled a memory more or less than twice: the read WORD makes, and the write");
        one_word(7'd2, 10'd29, w); check(w === ~one_w25[4], "the word the host wrote is not there");
        command(DO_CHECK | 32'd25);
        other(SHOW_DIFFER);       check(got === 32'd1, "a word written by the host changed another word, or none");
        axi_write(R_DATA, 32'h0000_1234, 4'hF);
        en0 = enabled;
        axi_write(R_WORD, (N << 16) | 32'd29, 4'hF);               // WORD names a half that is none: nothing is written
        command(DO_PUT);
        command(STOP);
        axi_write(R_WORD, 32'h0002_001D, 4'hF);
        command(STOP | DO_PUT);                                    // nor with the clock stopped
        command(DO_PUT);                                           // nor by the write that opens the clock
        repeat (12) @(negedge clk);
        check(enabled == en0, "a memory was enabled for a word of the host's to a half that is none, or with the clock stopped");
        command(DO_CHECK | 32'd25);
        other(SHOW_DIFFER);       check(got === 32'd1, "a word was written to a half that is none, or with the clock stopped");
        put_word(7'd2, 10'd29, one_w25[4]);
        command(DO_CHECK | 32'd25);
        other(SHOW_DIFFER);       check(got === 32'd0, "the word the host wrote back is not there");

        // ---- a transfer behind a command waits for it, and no longer
        @(negedge clk); t0 = $time;
        command(DO_FILL | 32'd24);
        axi_read(R_COMMAND, 1);
        check(got === (DO_FILL | 32'd24), "COMMAND does not read as written");
        check(($time - t0) / 10 >= PASS_EDGES && ($time - t0) / 10 < PASS_EDGES + 40, "a read behind a fill was not answered just when the fill was done");

        // ---- the sweep
        en0 = enabled;
        command(DO_FORGET);
        command(DO_SWEEP | 32'd24);
        axi_read(R_COMMAND, 1);   check(got === (32'h1_0000 | DO_SWEEP | 32'd24), "the sweep is not said to be going");
        axi_write(R_WORD, 32'd5, 4'hF);                            // not taken as a read while the sweep goes
        command(DO_FILL | 32'd0);                                  // and no fill is begun
        command(DO_PUT);                                           // and no word written
        repeat (2 * PASS_EDGES + 100) @(negedge clk);
        @(negedge clk); t0 = $time;
        command(DO_END | SHOW_PASSES);
        axi_read(R_OTHER, 1);     check(got === 32'd3, "the sweep did not make three whole passes");
        check(($time - t0) / 10 < PASS_EDGES + 40, "the sweep did not end at the end of its pass");
        axi_read(R_COMMAND, 1);   check(got === (DO_END | SHOW_PASSES), "the sweep is still said to be going");
        other(SHOW_DIFFER);       check(got === 32'd0, "the sweep found a word that differs, or the fill or the write under it was begun");
        axi_read(R_SIGNATURE, 1); check(got === fill_sig[AS_LOADED], "the signature of the sweep's last pass");
        check(enabled == en0 + 3 * PASS_WORDS, "the sweep enabled a memory more or less than once a word a pass");
        other(SHOW_RECORD);       check(got === 32'd0, "a sweep that found nothing unlike counted an event");
        command(DO_SWEEP | 32'd25);
        repeat (PASS_EDGES / 2) @(negedge clk);
        command(DO_END);
        other(SHOW_PASSES);       check(got === 32'd1, "a sweep that was ended in its first pass did not finish that pass");
        other(SHOW_DIFFER);       check(got === fill_d[AS_LOADED], "the sweep against another content does not count what differs");
        other(SHOW_RECORD);       check(got === fill_d[AS_LOADED], "the sweep did not count an event for each word it found unlike");
        other(SHOW_RECORD | 32'd9); check(got === 32'd64, "the log does not hold the first 64 of more events");
        log_entry(6'd0);          c0 = l0;
        check(l1 === 32'h8000_0000 && l2 === {14'd0, one_w0[0]}, "the first entry of the log is not: the sweep, half 0, address 0, the word it got");
        log_entry(6'd1);
        check(l1 === 32'h8000_0001 && l2 === {14'd0, one_w0[1]}, "the second entry of the log is not: the sweep, half 0, address 1, the word it got");
        check(l0 === c0 + 32'd4, "the entries of the log are not four edges of COUNT apart, as the words of the sweep are");
        log_entry(6'd63);
        check(l1 === LOG_LAST, "the last entry of the log is not the 64th word the sweep found unlike");
        other(SHOW_STATE);        check(got === 32'd4, "a word the sweep found unlike is said to be an output that moved");
        command(DO_FORGET);
        other(SHOW_RECORD);       check(got === 32'd0, "the events are not forgotten when told");
        other(SHOW_RECORD | 32'd9); check(got === 32'd0, "the log is not emptied when told");
        log_entry(6'd0);          check(l0 === 32'd0 && l1 === 32'd0 && l2 === 32'd0, "an entry the log does not hold does not read zero");

        // ---- the clock of the memories stopped: nothing is begun
        en0 = enabled; enb0 = enabled_b;
        command(STOP | SHOW_STATE);
        axi_read(R_OTHER, 1);     check(got === 32'd6, "the state does not say that the memories' clock is stopped");
        command(STOP | DO_FILL | 32'd0);
        command(STOP | DO_CHECK | 32'd0);
        command(STOP | DO_CHECK_B | 32'd0);
        axi_write(R_WORD, 32'd9, 4'hF);
        axi_write(R_WORD, THROUGH_B | 32'd9, 4'hF);
        check(enabled == en0 && enabled_b == enb0, "a memory was enabled while its clock was stopped");
        command(DO_FILL | 32'd0);                                  // the write that opens the clock begins nothing
        repeat (12) @(negedge clk);
        check(enabled == en0, "the write that opened the clock began a fill");
        command(DO_CHECK | 32'd24);
        other(SHOW_DIFFER);       check(got === 32'd0, "a fill was made while the memories' clock was stopped");

        // ---- an output that moves while nothing is enabled: half by half, port by port, and into the log
        other(SHOW_STATE);        check(got === 32'd4, "an output is said to have moved, and none did");
        other(SHOW_RECORD);       check(got === 32'd0, "an event is counted, and nothing moved");
        repeat (12) @(negedge clk);
        axi_read(R_COUNT, 1);     c0 = got;
        force regs.at[1].there.d = 16'hBEEF;
        repeat (140) @(negedge clk);
        release regs.at[1].there.d;
        repeat (140) @(negedge clk);
        force regs.at[3].there.db = 16'h00A5;
        repeat (140) @(negedge clk);
        axi_read(R_COUNT, 1);     c1 = got;
        other(SHOW_STATE);        check(got === 32'd5, "an output moved while nothing was enabled, and it is not said");
        other(SHOW_RECORD);       check(got === 32'd3, "an output that moved, moved back, and one of port B are not three events");
        other(SHOW_RECORD | 32'd1); check(got === 32'd2, "the record does not say that port A of half 1 moved, and of no other");
        other(SHOW_RECORD | 32'd2); check(got === 32'd0, "the record says that port A of a half that is none moved");
        other(SHOW_RECORD | 32'd5); check(got === 32'd8, "the record does not say that port B of half 3 moved, and of no other");
        other(SHOW_RECORD | 32'd9); check(got === 32'd3, "the log does not hold the three events");
        log_entry(6'd0);
        check(l1 === 32'h2000_0400 && l2[15:0] === 16'hBEEF && l2[31:27] === 5'd0, "the first entry is not: port A of half 1 moved, and what it showed");
        check(l0 - c0 < 32'd200 && c1 - l0 < 32'd500, "the first entry was not written when the output moved");
        log_entry(6'd1);
        check(l1 === 32'h2000_0400 && l2[15:0] !== 16'hBEEF, "the second entry is not: port A of half 1 moved back");
        log_entry(6'd2);
        check(l1 === 32'h4000_0C00 && l2[25:18] === 8'hA5, "the third entry is not: port B of half 3 moved, and what it showed");
        release regs.at[3].there.db;
        repeat (140) @(negedge clk);
        command(DO_FORGET | SHOW_STATE);
        axi_read(R_OTHER, 1);     check(got === 32'd4, "what moved is not forgotten when told");
        other(SHOW_RECORD | 32'd1); check(got === 32'd0, "the record of port A is not forgotten when told");
        other(SHOW_RECORD | 32'd5); check(got === 32'd0, "the record of port B is not forgotten when told");
        command(DO_CHECK | 32'd24);
        command(DO_CHECK_B | 32'd24);
        one_word(7'd1, 10'd3, w);
        repeat (300) @(negedge clk);
        other(SHOW_STATE);        check(got === 32'd4, "an output that the machine moved is said to have moved while nothing was enabled");

        check(two_at_once == 0, "two ports were enabled at one edge");
        check(regs.busy === 1'b0, "the machine is not at rest at the end");

        if (failures == 0) $display("BRAM_B BENCH PASS: %0d checks", checks);
        else               $display("BRAM_B BENCH FAIL: %0d of %0d checks", failures, checks);
        $finish;
    end

    initial begin #40_000_000_000; $display("BRAM_B BENCH FAIL: the bench did not come to its end"); $finish; end
endmodule

`default_nettype wire
