// zynq-selfmap probe design s5a — bench: an AXI3 master, as M_AXI_GP0 is one, in front of the
// copied AXI3 front and the register file, with Vivado's simulation model of the LUT.
// The master's tasks are those of pl/s2a/tb_s2a.v, word for word.
//
// What it holds: every register does what pl/s5a/design.json says; every one of the 32,768 cells of
// the 512 LUTs is read through its LUT's word and bit and its address, and is the cell the member w16
// has there; CHECK says of all the LUTs together what they give; nothing written changes what they
// give; and every transfer is answered — every wait here is bounded, and the bench ends by itself
// after 25 failures.

`timescale 1ns/1ps
`default_nettype none

module tb_s5a;
    localparam integer TIMEOUT = 200;
    localparam [1:0] OKAY = 2'b00;
    localparam [31:0] R_ID = 32'h00, R_WORD = 32'h04, R_COUNT = 32'h08, R_LUT_ADDR = 32'h0C,
                      R_LUT_DATA = 32'h10, R_NONE = 32'h14, R_CHECK = 32'h18, R_NONE2 = 32'h1C;
    localparam integer W = 16;                          // words of 32 LUTs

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

    s5a_regs regs (
        .clk(clk), .rst_n(rst_n),
        .s_awaddr(m_awaddr), .s_awvalid(m_awvalid), .s_awready(m_awready), .s_wdata(m_wdata), .s_wstrb(m_wstrb), .s_wvalid(m_wvalid), .s_wready(m_wready),
        .s_bresp(m_bresp), .s_bvalid(m_bvalid), .s_bready(m_bready),
        .s_araddr(m_araddr), .s_arvalid(m_arvalid), .s_arready(m_arready), .s_rdata(m_rdata), .s_rresp(m_rresp), .s_rvalid(m_rvalid), .s_rready(m_rready));

    // A design that fails at all fails often, and a slave that does not answer makes every transfer run out its
    // wait: after 25 failures the bench says where it stands and ends.
    task fail(input [8*96-1:0] what);
        begin
            failures = failures + 1; $display("FAIL at %0t: %0s", $time, what);
            if (failures >= 25) begin $display("S5A BENCH FAIL: %0d failures, and the bench goes no further", failures); $finish; end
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

    // the word of number n: written here again, not taken from the design
    function [63:0] init_of(input integer n);
        reg [63:0] x;
        begin
            x = 64'h9E3779B97F4A7C15 * n;
            x = x ^ (x >> 29);
            x = x * 64'hBF58476D1CE4E5B9;
            x = x ^ (x >> 32);
            init_of = x;
        end
    endfunction

    reg [63:0] holds [0:32*W-1];
    integer w, a, l, pass;
    reg [31:0] want, c0, c1;
    reg any1, all1, par;

    initial begin
        for (l = 0; l < 32 * W; l = l + 1) holds[l] = init_of(512 * 16 + l);
        repeat (4) @(negedge clk); rst_n = 1; repeat (2) @(negedge clk);

        // the identification, the two registers, the counter, what is no register
        axi_read(R_ID, 1);       check(got === 32'h53354131, "the identification register");
        axi_write(R_ID, 32'hFFFFFFFF, 4'hF);
        axi_read(R_ID, 1);       check(got === 32'h53354131, "the identification register after a write to it");
        axi_read(R_WORD, 1);     check(got === 32'h0, "the word register after reset");
        axi_read(R_LUT_ADDR, 1); check(got === 32'h0, "the address after reset");
        axi_write(R_WORD, 32'hFFFFFFFF, 4'hF);     axi_read(R_WORD, 1);     check(got === 32'h0000000F, "the word register keeps four bits");
        axi_write(R_LUT_ADDR, 32'hFFFFFFFF, 4'hF); axi_read(R_LUT_ADDR, 1); check(got === 32'h0000003F, "the address keeps six bits");
        axi_write(R_WORD, 32'h00000000, 4'h3);     axi_read(R_WORD, 1);     check(got === 32'h0000000F, "a write of part of a word changes nothing");
        axi_read(R_COUNT, 1); c0 = got; axi_read(R_COUNT, 1); c1 = got;
        check(c1 !== c0 && c1 - c0 < 32'd100, "the counter goes on between two reads");
        axi_read(R_NONE, 1);     check(got === 32'h0, "the offset 0x14 is no register and reads zero");
        axi_read(R_NONE2, 1);    check(got === 32'h0, "the offset 0x1c is no register and reads zero");

        // every cell, twice: the second time after writes to everything that takes none
        for (pass = 0; pass < 2; pass = pass + 1) begin
            for (w = 0; w < W; w = w + 1) begin
                axi_write(R_WORD, w, 4'hF);
                for (a = 0; a < 64; a = a + 1) begin
                    axi_write(R_LUT_ADDR, a, 4'hF);
                    axi_read(R_LUT_DATA, 1);
                    for (l = 0; l < 32; l = l + 1) want[l] = holds[32 * w + l][a];
                    check(got === want, "32 LUTs give what they hold at the address");
                end
            end
            for (a = 0; a < 64; a = a + 1) begin
                axi_write(R_LUT_ADDR, a, 4'hF);
                axi_read(R_CHECK, 1);
                any1 = 0; all1 = 1; par = 0;
                for (l = 0; l < 32 * W; l = l + 1) begin any1 = any1 | holds[l][a]; all1 = all1 & holds[l][a]; par = par ^ holds[l][a]; end
                check(got === {29'd0, par, all1, any1}, "CHECK at the address");
            end
            axi_write(R_LUT_DATA, 32'hFFFFFFFF, 4'hF);
            axi_write(R_CHECK, 32'hFFFFFFFF, 4'hF);
            axi_write(R_NONE, 32'hFFFFFFFF, 4'hF);
            axi_write(R_NONE2, 32'hFFFFFFFF, 4'hF);
        end

        // CHECK where all the LUTs give alike and where one does not, which no address of w16 has: the outputs forced
        force regs.o = {512{1'b0}}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h0, "CHECK: every LUT gives zero");
        force regs.o = {512{1'b1}}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h3, "CHECK: every LUT gives one");
        force regs.o = {{511{1'b0}}, 1'b1}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h5, "CHECK: one LUT gives a one, the first");
        force regs.o = {1'b1, {511{1'b0}}}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h5, "CHECK: one LUT gives a one, the last");
        force regs.o = {{200{1'b0}}, 1'b1, {311{1'b0}}}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h5, "CHECK: one LUT gives a one, number 311");
        force regs.o = {{511{1'b1}}, 1'b0}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h5, "CHECK: one LUT gives a zero, the first");
        force regs.o = {1'b0, {511{1'b1}}}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h5, "CHECK: one LUT gives a zero, the last");
        force regs.o = {{200{1'b1}}, 1'b0, {311{1'b1}}}; repeat (4) @(negedge clk); axi_read(R_CHECK, 1); check(got === 32'h5, "CHECK: one LUT gives a zero, number 311");
        release regs.o;

        // what is no register: reads zero, takes a write and does nothing — and answers
        axi_write(R_WORD, 32'd9, 4'hF);
        axi_read(32'h0000_0020, 1); check(got === 32'h0, "an address above the eight registers reads zero");
        axi_read(32'h0000_8004, 1); check(got === 32'h0, "a far address does not read the word register");
        axi_write(32'h0000_8004, 32'h00000005, 4'hF);
        axi_read(R_WORD, 1);        check(got === 32'd9, "nor does a write there reach it");
        axi_read(R_ID, 2);          check(got === 32'd9, "a read of two beats: the second beat is the next register");

        if (failures == 0) $display("S5A BENCH PASS: %0d checks", checks);
        else               $display("S5A BENCH FAIL: %0d of %0d checks", failures, checks);
        $finish;
    end

    initial begin #400_000_000; $display("S5A BENCH FAIL: the bench did not come to its end"); $finish; end
endmodule

`default_nettype wire
