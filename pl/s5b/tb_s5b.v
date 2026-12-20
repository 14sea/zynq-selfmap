// zynq-selfmap probe design s5b — bench: an AXI3 master, as M_AXI_GP0 is one, in front of the
// copied AXI3 front and the register file, with Vivado's simulation models of the LUT and of DNA_PORT.
// The master's tasks are those of pl/s2a/tb_s2a.v, word for word.
//
// What it holds: every register does what pl/s5b/design.json says; at each of the 64 addresses every
// LUT gives what the nets of pl/s5b/nets.json and the words the design is routed with make it give —
// worked out here from s5b_nets.vh, each LUT in its turn until nothing changes; ONE reads each LUT
// alone; the 57 bits of DNA_PORT come in whole and in order, and not before they are all in; nothing
// written changes what the LUTs give; and every transfer is answered — every wait here is bounded,
// and the bench ends by itself after 25 failures.

`timescale 1ns/1ps
`default_nettype none

module tb_s5b;
    localparam integer TIMEOUT = 200;
    localparam [1:0] OKAY = 2'b00;
    localparam [31:0] R_ID = 32'h00, R_WORD = 32'h04, R_COUNT = 32'h08, R_LUT_ADDR = 32'h0C,
                      R_LUT_DATA = 32'h10, R_ONE = 32'h14, R_DNA_LOW = 32'h18, R_DNA_HIGH = 32'h1C;
    localparam integer N = 64;                          // LUTs
    localparam [56:0] DNA = 57'h1A5_C3F0_9B6E_2D47;     // what the model of DNA_PORT is given here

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

    s5b_regs #(.SIM_DNA(DNA)) regs (
        .clk(clk), .rst_n(rst_n),
        .s_awaddr(m_awaddr), .s_awvalid(m_awvalid), .s_awready(m_awready), .s_wdata(m_wdata), .s_wstrb(m_wstrb), .s_wvalid(m_wvalid), .s_wready(m_wready),
        .s_bresp(m_bresp), .s_bvalid(m_bvalid), .s_bready(m_bready),
        .s_araddr(m_araddr), .s_arvalid(m_arvalid), .s_arready(m_arready), .s_rdata(m_rdata), .s_rresp(m_rresp), .s_rvalid(m_rvalid), .s_rready(m_rready));

    // A design that fails at all fails often, and a slave that does not answer makes every transfer run out its
    // wait: after 25 failures the bench says where it stands and ends.
    task fail(input [8*96-1:0] what);
        begin
            failures = failures + 1; $display("FAIL at %0t: %0s", $time, what);
            if (failures >= 25) begin $display("S5B BENCH FAIL: %0d failures, and the bench goes no further", failures); $finish; end
        end
    endtask
    task check(input ok, input [8*96-1:0] what);
        begin checks = checks + 1; if (!ok) fail(what); end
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

    // the register file once more, alone and without the front, for what the front's own pace hides
    reg  [15:0] d_awaddr = 0, d_araddr = 0;
    reg  [31:0] d_wdata = 0;
    reg         d_awvalid = 0, d_wvalid = 0, d_arvalid = 0;
    wire        d_awready, d_wready, d_bvalid, d_arready, d_rvalid;
    wire [31:0] d_rdata;
    wire [1:0]  d_bresp, d_rresp;
    s5b_regs #(.SIM_DNA(DNA)) bare (
        .clk(clk), .rst_n(rst_n),
        .s_awaddr(d_awaddr), .s_awvalid(d_awvalid), .s_awready(d_awready), .s_wdata(d_wdata), .s_wstrb(4'hF), .s_wvalid(d_wvalid), .s_wready(d_wready),
        .s_bresp(d_bresp), .s_bvalid(d_bvalid), .s_bready(1'b1),
        .s_araddr(d_araddr), .s_arvalid(d_arvalid), .s_arready(d_arready), .s_rdata(d_rdata), .s_rresp(d_rresp), .s_rvalid(d_rvalid), .s_rready(1'b1));
    integer waited;

    // the nets and the words, as make_s5b.py wrote them for this bench
    integer    on [0:6*N-1];
    reg [63:0] holds [0:N-1];
    `include "s5b_nets.vh"

    // what the 64 LUTs give at an address: each in its turn, until nothing changes
    reg [N-1:0] gives, was;
    reg [5:0]   at;
    integer     y, j, turn;
    task work_out(input [5:0] a);
        begin
            gives = {N{1'b0}}; was = {N{1'b1}}; turn = 0;
            while (gives !== was && turn <= N) begin
                was = gives;
                for (y = 0; y < N; y = y + 1) begin
                    for (j = 0; j < 6; j = j + 1) at[j] = (on[6 * y + j] >= 64) ? was[on[6 * y + j] - 64] : a[on[6 * y + j]];
                    gives[y] = holds[y][at];
                end
                turn = turn + 1;
            end
            if (gives !== was) fail("the nets of the bench go round");
        end
    endtask

    integer w, a, l, pass, hung;
    reg [31:0] c0, c1;

    initial begin
        // the die's number is not in before 58 edges have gone by, and says so
        repeat (4) @(negedge clk); rst_n = 1; repeat (2) @(negedge clk);
        axi_read(R_DNA_HIGH, 1); check(got[31] === 1'b0, "DNA_HIGH says the number is in before it can be");
        repeat (70) @(negedge clk);
        axi_read(R_DNA_HIGH, 1); check(got === {1'b1, 6'd0, DNA[56:32]}, "DNA_HIGH: the high 25 bits, and that all are in");
        axi_read(R_DNA_LOW, 1);  check(got === DNA[31:0], "DNA_LOW: the low 32 bits");

        // the identification, the three registers, the counter
        axi_read(R_ID, 1);       check(got === 32'h53354231, "the identification register");
        axi_write(R_ID, 32'hFFFFFFFF, 4'hF);
        axi_read(R_ID, 1);       check(got === 32'h53354231, "the identification register after a write to it");
        axi_read(R_WORD, 1);     check(got === 32'h0, "the word register after reset");
        axi_read(R_LUT_ADDR, 1); check(got === 32'h0, "the address after reset");
        axi_read(R_ONE, 1);      check(got[5:0] === 6'd0 && got[30:6] === 25'd0, "the number of the one LUT after reset");
        axi_write(R_WORD, 32'hFFFFFFFF, 4'hF);     axi_read(R_WORD, 1);     check(got === 32'h00000001, "the word register keeps one bit");
        axi_write(R_LUT_ADDR, 32'hFFFFFFFF, 4'hF); axi_read(R_LUT_ADDR, 1); check(got === 32'h0000003F, "the address keeps six bits");
        axi_write(R_ONE, 32'hFFFFFFFF, 4'hF);      axi_read(R_ONE, 1);      check(got[30:0] === 31'h0000003F, "the number of the one LUT keeps six bits");
        axi_write(R_WORD, 32'h00000000, 4'h3);     axi_read(R_WORD, 1);     check(got === 32'h00000001, "a write of part of a word changes nothing");
        axi_read(R_COUNT, 1); c0 = got; axi_read(R_COUNT, 1); c1 = got;
        check(c1 !== c0 && c1 - c0 < 32'd100, "the counter goes on between two reads");

        // every LUT at every address, twice: the second time after writes to everything that takes none
        hung = 0;
        for (l = 0; l < 6 * N; l = l + 1) if (on[l] >= 64) hung = hung + 1;
        check(hung == 92, "92 inputs of the bench hang on LUTs");
        for (pass = 0; pass < 2; pass = pass + 1) begin
            for (a = 0; a < 64; a = a + 1) begin
                axi_write(R_LUT_ADDR, a, 4'hF);
                work_out(a);
                for (w = 0; w < 2; w = w + 1) begin
                    axi_write(R_WORD, w, 4'hF);
                    axi_read(R_LUT_DATA, 1);
                    check(got === gives[32 * w +: 32], "32 LUTs give what the nets and the words make them give");
                end
                for (l = (5 * a + pass) % 8; l < N; l = l + 8) begin
                    axi_write(R_ONE, l, 4'hF);
                    axi_read(R_ONE, 1);
                    check(got === {gives[l], 25'd0, l[5:0]}, "ONE reads the LUT of its number, alone");
                end
            end
            axi_write(R_LUT_DATA, 32'hFFFFFFFF, 4'hF);
            axi_write(R_DNA_LOW, 32'hFFFFFFFF, 4'hF);
            axi_write(R_DNA_HIGH, 32'hFFFFFFFF, 4'hF);
            axi_write(R_COUNT, 32'hFFFFFFFF, 4'hF);
        end
        axi_read(R_DNA_HIGH, 1); check(got === {1'b1, 6'd0, DNA[56:32]}, "DNA_HIGH stands, and takes no write");
        axi_read(R_DNA_LOW, 1);  check(got === DNA[31:0], "DNA_LOW stands, and takes no write");

        // ONE, where every LUT but one gives alike, which no address has: the outputs forced
        axi_write(R_ONE, 32'd37, 4'hF);
        force regs.o = {64{1'b0}}; repeat (4) @(negedge clk); axi_read(R_ONE, 1); check(got === 32'h00000025, "ONE: every LUT gives zero");
        force regs.o = 64'd1 << 37; repeat (4) @(negedge clk); axi_read(R_ONE, 1); check(got === 32'h80000025, "ONE: its LUT alone gives one");
        force regs.o = ~(64'd1 << 37); repeat (4) @(negedge clk); axi_read(R_ONE, 1); check(got === 32'h00000025, "ONE: its LUT alone gives zero");
        release regs.o;

        // what is no register: reads zero, takes a write and does nothing — and answers
        axi_write(R_WORD, 32'd1, 4'hF);
        axi_read(32'h0000_0020, 1); check(got === 32'h0, "an address above the eight registers reads zero");
        axi_read(32'h0000_8004, 1); check(got === 32'h0, "a far address does not read the word register");
        axi_write(32'h0000_8004, 32'h00000000, 4'hF);
        axi_read(R_WORD, 1);        check(got === 32'd1, "nor does a write there reach it");
        axi_read(R_ID, 2);          check(got === 32'd1, "a read of two beats: the second beat is the next register");

        // the register file alone: a read that comes right behind a write is answered at the fifth edge after the write, with what the write left
        @(negedge clk); d_awaddr = R_LUT_ADDR[15:0]; d_wdata = 32'd21; d_awvalid = 1; d_wvalid = 1; d_araddr = R_LUT_ADDR[15:0];
        @(negedge clk); d_awvalid = 0; d_wvalid = 0; d_arvalid = 1;
        waited = 0;
        while (!d_rvalid && waited < 20) begin @(negedge clk); waited = waited + 1; end
        d_arvalid = 0;
        check(waited == 5, "a read right behind a write waits until four edges have gone by");
        check(d_rdata === 32'd21, "and reads what the write left");
        repeat (8) @(negedge clk); d_arvalid = 1;
        waited = 0;
        while (!d_rvalid && waited < 20) begin @(negedge clk); waited = waited + 1; end
        d_arvalid = 0;
        check(waited == 1, "a read long after a write is answered at once");

        if (failures == 0) $display("S5B BENCH PASS: %0d checks", checks);
        else               $display("S5B BENCH FAIL: %0d of %0d checks", failures, checks);
        $finish;
    end

    initial begin #400_000_000; $display("S5B BENCH FAIL: the bench did not come to its end"); $finish; end
endmodule

`default_nettype wire
