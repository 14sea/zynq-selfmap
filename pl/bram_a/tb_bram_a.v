// zynq-selfmap probe design bram_a — bench: an AXI3 master, as M_AXI_GP0 is one, in front of the copied AXI3 front
// and the register file, with Vivado's simulation models of the block RAM and of DNA_PORT. The master's tasks are
// those of pl/s2a/tb_s2a.v, word for word, with a longer wait: this design answers a transfer that comes behind a
// command only when the command is done.
//
// Two memories, not sixty: a fill of sixty is a quarter of a million clock edges, and the machine is the same.
// What it holds, against values pl/bram_a/make_bram_a.py wrote from its own arithmetic (bram_a_bench.vh):
//   - every register does what pl/bram_a/design.json says;
//   - the memories as loaded are content 24, by the signature, by a check, and word by word where it is asked;
//   - a fill with each of eight contents — the two uniform ones, digits that lie in the bit, in the address and in
//     the site, and words — is that content by the signature and by a check; a check against another content counts
//     the words that differ, and changes nothing;
//   - a transfer behind a fill or a check is answered when it is done and not before; the sweep goes on behind
//     transfers, counts its passes, and ends at the end of a pass;
//   - a memory is enabled in one clock edge for each word the machine reads or writes and in no other, one memory
//     at a time; with the clock of the memories stopped nothing is begun;
//   - an output that moves while nothing is enabled is said, and forgotten when told;
//   - the 57 bits of DNA_PORT come in whole and in order;
//   - every transfer is answered — every wait here is bounded, and the bench ends by itself after 25 failures (after the first, when it
//     is run with +first: a test that looks for one failure need not wait for the rest).

`timescale 1ns/1ps
`default_nettype none

module tb_bram_a;
    localparam integer TIMEOUT = 40000;
    localparam [1:0] OKAY = 2'b00;
    localparam [31:0] R_ID = 32'h00, R_COMMAND = 32'h04, R_COUNT = 32'h08, R_WORD = 32'h0C,
                      R_DATA = 32'h10, R_PARITY = 32'h14, R_SIGNATURE = 32'h18, R_OTHER = 32'h1C;
    localparam [31:0] DO_FILL = 32'h100, DO_CHECK = 32'h200, DO_SWEEP = 32'h300, DO_END = 32'h400, DO_FORGET = 32'h500;
    localparam [31:0] SHOW_DIFFER = 32'h0000, SHOW_PASSES = 32'h1000, SHOW_STATE = 32'h2000, SHOW_DNA_LOW = 32'h3000, SHOW_DNA_HIGH = 32'h4000;
    localparam [31:0] STOP = 32'h8000;
    localparam [56:0] DNA = 57'h1A5_C3F0_9B6E_2D47;     // what the model of DNA_PORT is given here
`include "bram_a_bench.vh"
    localparam integer PASS_WORDS = 1024 * N, PASS_EDGES = 4 * 1024 * N;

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
    bram_a_regs #(.N_SITES(N), .SIM_DNA(DNA)) regs (
        .clk(clk), .clk_mem(clk_mem), .mem_stop(mem_stop), .rst_n(rst_n),
        .s_awaddr(m_awaddr), .s_awvalid(m_awvalid), .s_awready(m_awready), .s_wdata(m_wdata), .s_wstrb(m_wstrb), .s_wvalid(m_wvalid), .s_wready(m_wready),
        .s_bresp(m_bresp), .s_bvalid(m_bvalid), .s_bready(m_bready),
        .s_araddr(m_araddr), .s_arvalid(m_arvalid), .s_arready(m_arready), .s_rdata(m_rdata), .s_rresp(m_rresp), .s_rvalid(m_rvalid), .s_rready(m_rready));

    // A design that fails at all fails often, and a slave that does not answer makes every transfer run out its
    // wait: after 25 failures the bench says where it stands and ends.
    task fail(input [8*96-1:0] what);
        begin
            failures = failures + 1; $display("FAIL at %0t: %0s", $time, what);
            if (failures >= 25 || $test$plusargs("first")) begin $display("BRAM_A BENCH FAIL: %0d failures, and the bench goes no further", failures); $finish; end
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


    // every edge at which a memory is enabled is counted, and no two memories are ever enabled at one edge
    integer enabled = 0, two_at_once = 0, e;
    integer ones;
    always @(posedge clk) begin
        ones = 0;
        for (e = 0; e < N; e = e + 1) if (regs.en[e] !== 1'b0) ones = ones + 1;     // an enable that is not known to be low counts
        if (!rst_n) ones = 0;
        if (ones > 1) two_at_once = two_at_once + 1;
        enabled = enabled + ones;
    end

    task command(input [31:0] v); axi_write(R_COMMAND, v, 4'hF); endtask
    task other(input [31:0] show); begin command(show); axi_read(R_OTHER, 1); end endtask
    task one_word(input [5:0] site, input [9:0] index, output [35:0] w);
        begin
            axi_write(R_WORD, {10'd0, site, 6'd0, index}, 4'hF);
            axi_read(R_DATA, 1); w[31:0] = got;
            axi_read(R_PARITY, 1); w[35:32] = got[3:0];
            if (got[31:4] !== 28'd0) fail("PARITY has more than four bits");
        end
    endtask

    integer x, en0, t0;
    reg [35:0] w;
    reg [31:0] c0;
    initial begin
        repeat (4) @(negedge clk); rst_n = 1; repeat (70) @(negedge clk);

        // ---- the registers
        axi_read(R_ID, 1);        check(got === 32'h4252_4131, "ID is not BRA1");
        axi_read(R_COUNT, 1);     c0 = got;
        axi_read(R_COUNT, 1);     check(got !== c0, "COUNT does not count");
        axi_read(R_COMMAND, 1);   check(got === 32'd0, "COMMAND is not zero after the reset");
        axi_read(32'h20, 1);      check(got === 32'd0, "what is no register does not read zero");
        axi_write(32'h20, 32'hFFFF_FFFF, 4'hF);
        axi_write(R_ID, 32'hFFFF_FFFF, 4'hF);
        axi_read(R_ID, 1);        check(got === 32'h4252_4131, "a write changed ID");
        other(SHOW_STATE);        check(got === 32'd4, "the state is not: nothing moved, the clock runs, the 57 bits are in");
        other(SHOW_DNA_LOW);      check(got === DNA[31:0], "the low bits of DNA_PORT");
        other(SHOW_DNA_HIGH);     check(got === {7'd0, DNA[56:32]}, "the high bits of DNA_PORT");
        check(enabled == 0, "a memory was enabled before anything was asked");

        // ---- as loaded: content 24, word by word, by a check and by the signature
        for (x = 0; x < N_ONES; x = x + 1) begin
            one_word(one_s[x], one_i[x], w);
            check(w === one_w0[x], "a word as loaded is not content 24");
        end
        check(enabled == N_ONES, "a word read through WORD enabled a memory more than once, or not at all");
        axi_read(R_WORD, 1);      check(got === {10'd0, one_s[N_ONES-1], 6'd0, one_i[N_ONES-1]}, "WORD does not read as written");
        en0 = enabled;
        axi_write(R_WORD, (N << 16) | 32'd3, 4'hF);      // a site there is none of: nothing is read
        axi_read(R_DATA, 1);      check(got === one_w0[N_ONES-1][31:0], "a site that is none changed DATA");
        check(enabled == en0, "a site that is none enabled a memory");
        command(DO_CHECK | 32'd24);
        axi_read(R_SIGNATURE, 1); check(got === fill_sig[AS_LOADED], "the signature as loaded is not that of content 24");
        other(SHOW_DIFFER);       check(got === 32'd0, "as loaded, a word differs from content 24");
        check(enabled == en0 + PASS_WORDS, "a check enabled a memory more or less than once a word");

        // ---- each content: filled, checked, and held against another
        for (x = 0; x < N_FILLS; x = x + 1) begin
            en0 = enabled;
            command(DO_FILL | fill_k[x]);
            command(DO_CHECK | fill_k[x]);
            axi_read(R_SIGNATURE, 1); check(got === fill_sig[x], "the signature of a content that was filled");
            other(SHOW_DIFFER);       check(got === 32'd0, "a word differs from the content that was filled");
            command(DO_CHECK | fill_o[x]);
            other(SHOW_DIFFER);       check(got === fill_d[x], "the words that differ from another content");
            axi_read(R_SIGNATURE, 1); check(got === fill_sig[x], "a check against another content changed what the memories hold");
            check(enabled == en0 + 3 * PASS_WORDS, "a fill and two checks enabled a memory more or less than once a word each");
        end
        command(DO_FILL | 32'd25);
        for (x = 0; x < N_ONES; x = x + 1) begin
            one_word(one_s[x], one_i[x], w);
            check(w === one_w25[x], "a word of content 25 after the fill");
        end
        command(DO_FILL | 32'd44);                                 // a content there is none of: nothing is begun
        command(DO_CHECK | 32'd25);
        other(SHOW_DIFFER);       check(got === 32'd0, "a content that is none was filled");

        // ---- a transfer behind a command waits for it, and no longer
        @(negedge clk); t0 = $time;
        command(DO_FILL | 32'd24);
        axi_read(R_COMMAND, 1);
        check(got === (DO_FILL | 32'd24), "COMMAND does not read as written");
        check(($time - t0) / 10 >= PASS_EDGES && ($time - t0) / 10 < PASS_EDGES + 40, "a read behind a fill was not answered just when the fill was done");

        // ---- the sweep
        en0 = enabled;
        command(DO_SWEEP | 32'd24);
        axi_read(R_COMMAND, 1);   check(got === (32'h1_0000 | DO_SWEEP | 32'd24), "the sweep is not said to be going");
        axi_write(R_WORD, 32'd5, 4'hF);                            // not taken as a read while the sweep goes
        command(DO_FILL | 32'd0);                                  // and no fill is begun
        repeat (2 * PASS_EDGES + 100) @(negedge clk);
        @(negedge clk); t0 = $time;
        command(DO_END | SHOW_PASSES);
        axi_read(R_OTHER, 1);     check(got === 32'd3, "the sweep did not make three whole passes");
        check(($time - t0) / 10 < PASS_EDGES + 40, "the sweep did not end at the end of its pass");
        axi_read(R_COMMAND, 1);   check(got === (DO_END | SHOW_PASSES), "the sweep is still said to be going");
        other(SHOW_DIFFER);       check(got === 32'd0, "the sweep found a word that differs, or the fill under it was begun");
        axi_read(R_SIGNATURE, 1); check(got === fill_sig[AS_LOADED], "the signature of the sweep's last pass");
        check(enabled == en0 + 3 * PASS_WORDS, "the sweep enabled a memory more or less than once a word a pass");
        command(DO_SWEEP | 32'd25);
        repeat (PASS_EDGES / 2) @(negedge clk);
        command(DO_END);
        other(SHOW_PASSES);       check(got === 32'd1, "a sweep that was ended in its first pass did not finish that pass");
        other(SHOW_DIFFER);       check(got === fill_d[AS_LOADED], "the sweep against another content does not count what differs");

        // ---- the clock of the memories stopped: nothing is begun
        en0 = enabled;
        command(STOP | SHOW_STATE);
        axi_read(R_OTHER, 1);     check(got === 32'd6, "the state does not say that the memories' clock is stopped");
        command(STOP | DO_FILL | 32'd0);
        command(STOP | DO_CHECK | 32'd0);
        axi_write(R_WORD, 32'd9, 4'hF);
        check(enabled == en0, "a memory was enabled while its clock was stopped");
        command(DO_FILL | 32'd0);                                  // the write that opens the clock begins nothing
        repeat (12) @(negedge clk);
        check(enabled == en0, "the write that opened the clock began a fill");
        command(DO_CHECK | 32'd24);
        other(SHOW_DIFFER);       check(got === 32'd0, "a fill was made while the memories' clock was stopped");

        // ---- an output that moves while nothing is enabled
        other(SHOW_STATE);        check(got === 32'd4, "an output is said to have moved, and none did");
        repeat (12) @(negedge clk);
        force regs.at[1].there.d = 32'hDEAD_BEEF;
        repeat (4) @(negedge clk);
        release regs.at[1].there.d;
        other(SHOW_STATE);        check(got === 32'd5, "an output moved while nothing was enabled, and it is not said");
        command(DO_FORGET | SHOW_STATE);
        axi_read(R_OTHER, 1);     check(got === 32'd4, "what moved is not forgotten when told");

        check(two_at_once == 0, "two memories were enabled at one edge");
        check(regs.busy === 1'b0, "the machine is not at rest at the end");

        if (failures == 0) $display("BRAM_A BENCH PASS: %0d checks", checks);
        else               $display("BRAM_A BENCH FAIL: %0d of %0d checks", failures, checks);
        $finish;
    end

    initial begin #4_000_000_000; $display("BRAM_A BENCH FAIL: the bench did not come to its end"); $finish; end
endmodule

`default_nettype wire
