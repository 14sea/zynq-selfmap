// zynq-selfmap probe design s3b — bench: an AXI3 master, as M_AXI_GP0 is one, in front of the
// copied AXI3 front and the register file, with Vivado's simulation models of FDRE, FDSE, FDCE,
// FDPE and CAPTUREE2. The master's tasks are those of pl/s3a/tb_s3a.v, word for word.
//
// What it holds: every register does what pl/s3b/design.json says; every probe of every site
// holds its initial value until an operation is made; every operation puts into every probe what
// it names, and nothing else does (looked at inside the models, site by site, not only through
// the register); what PROBES reads is the three things made from the probes and the two bits that
// stay; an operation is in the design for three clocks and no longer, and never at a capture; the
// four kinds are four kinds — the clear and the preset do not wait for the clock, the reset and
// the set do; one write of CAPTURE makes one pulse of one clock on CAP; and every transfer is
// answered — every wait here is bounded, and running out of cycles is a failure with the place
// named, never a bench that stands still. The capture itself is not simulated: Vivado's model of
// CAPTUREE2 does nothing.
//
// A second, small register file (`tight`, four sites) stands behind no front and is given
// transfers with no clock between them, which the front never does: a transfer that arrives
// while an operation is in hand waits for it.
//
// For the tests, the bench prints what every site holds after the operations a run will make
// ("HELD <label> <site> <byte>"), to be held against what pl/s3b/make_s3b.py says.

`timescale 1ns/1ps
`default_nettype none

module tb_s3b;
    localparam integer TIMEOUT = 200;
    localparam integer N_SITES = 222, AS_S3A = 110, CODE_BITS = 11;
    localparam [1:0] OKAY = 2'b00;
    localparam [31:0] R_ID = 32'h00, R_SCRATCH = 32'h04, R_COUNT = 32'h08, R_STOP = 32'h0C,
                      R_PROBES = 32'h10, R_NONE = 32'h14, R_CAPTURE = 32'h18, R_COUNTS = 32'h1C;
    localparam [2:0] OP_BYTE = 3'd0, OP_CODE = 3'd1, OP_CODE_N = 3'd2, OP_INIT = 3'd3, OP_DRIVE = 3'd4;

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

    s3b_regs regs (
        .clk(clk), .rst_n(rst_n),
        .s_awaddr(m_awaddr), .s_awvalid(m_awvalid), .s_awready(m_awready), .s_wdata(m_wdata), .s_wstrb(m_wstrb), .s_wvalid(m_wvalid), .s_wready(m_wready),
        .s_bresp(m_bresp), .s_bvalid(m_bvalid), .s_bready(m_bready),
        .s_araddr(m_araddr), .s_arvalid(m_arvalid), .s_arready(m_arready), .s_rdata(m_rdata), .s_rresp(m_rresp), .s_rvalid(m_rvalid), .s_rready(m_rready));

    task fail(input [8*128-1:0] what);
        begin
            failures = failures + 1; $display("FAIL at %0t: %0s", $time, what);
            // a design that is wrong in one thing is wrong at every operation: the first failures say what, and the rest say it again
            if (failures >= 25) begin $display("S3B BENCH FAIL: %0d failures, and the bench goes no further", failures); $finish; end
        end
    endtask
    task check(input ok, input [8*128-1:0] what);
        begin checks = checks + 1; if (!ok) fail(what); end
    endtask

    // A channel's handshake, as a clocked master sees it: the valid is raised after a falling edge, and at each
    // rising edge the ready is looked at as it stood before that edge. Every wait is bounded.
    reg seen;
    // one write of one beat, as the general-purpose master makes it
    reg [11:0] next_id = 12'h5A0;
    integer bready_delay = 0;                            // how many clocks the master lets a write response wait before it takes it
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
            @(negedge clk); wvalid = 0; wlast = 0;
            repeat (bready_delay) @(negedge clk);
            bready = 1;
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

    // ------------------------------------------------- what every probe should hold, by the bench's own reckoning
    // The arithmetic of the initial values, written out here once more.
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
    function [7:0] low_byte(input [63:0] x);
        low_byte = x[7:0];
    endfunction

    reg [2:0] x_op  = OP_INIT;                           // the operation whose result the probes should hold now: as loaded, their initial values
    reg [7:0] x_arg = 8'd0;
    reg [7:0] before_drive = 8'd0;                       // what every site held when DRIVE was written (a BYTE before it)
    reg       dump = 0;                                  // toggled: every site prints what it holds
    reg [8*12-1:0] label;
    wire [N_SITES-1:0] wrong_at, mid_wrong_at;
    wire [7:0] x_any, x_every, x_parity;
    genvar s, k;
    generate
        for (s = 0; s < N_SITES; s = s + 1) begin : want
            localparam [7:0] INIT = (s == AS_S3A) ? 8'h69 : low_byte(init_of(s + 1));
            localparam integer KIND = (s == AS_S3A) ? 0 : s % 4;      // 0 FDRE, 1 FDSE, 2 FDCE, 3 FDPE
            wire [7:0] w;
            for (k = 0; k < 8; k = k + 1) begin : probe
                localparam integer P = 8 * s + k;
                assign w[k] = (x_op == OP_BYTE)   ? x_arg[k] :
                              (x_op == OP_CODE)   ? ((P >> x_arg) & 1) :
                              (x_op == OP_CODE_N) ? !((P >> x_arg) & 1) :
                              (x_op == OP_INIT)   ? INIT[k] :
                                                    (KIND == 1 || KIND == 3);
            end
            assign wrong_at[s] = (regs.at[s].q !== w);
            // in the middle of the clock in which the probes are driven: a clear and a preset have acted, a reset and a set have not
            reg [7:0] mid = 8'hxx;
            always @(negedge clk) if (regs.drive) mid <= regs.at[s].q;
            assign mid_wrong_at[s] = (mid !== ((KIND == 2) ? 8'h00 : (KIND == 3) ? 8'hFF : before_drive));
            always @(dump) $display("HELD %0s %0d %h", label, s, regs.at[s].q);
        end
        for (k = 0; k < 8; k = k + 1) begin : col
            wire [N_SITES-1:0] c;
            for (s = 0; s < N_SITES; s = s + 1) begin : of
                assign c[s] = want[s].w[k];
            end
            assign x_any[k] = |c; assign x_every[k] = &c; assign x_parity[k] = ^c;
        end
    endgenerate
    reg x_differed = 0, x_no_operation = 0;              // the two bits that stay, as the bench expects them
    wire [31:0] x_read = {x_differed, x_no_operation, 6'd0, x_parity, x_every, x_any};

    // one operation: written, read back through the register, and looked at inside the models
    task operation(input [2:0] o, input [7:0] a, input [8*128-1:0] what);
        begin
            axi_write(R_PROBES, {21'd0, o, a}, 4'hF);
            x_op = o; x_arg = a;
            axi_read(R_PROBES, 1);
            check(got === x_read, what);
            check(wrong_at === {N_SITES{1'b0}}, "every probe of every site holds what the operation names for it");
        end
    endtask
    task say(input [8*12-1:0] l);
        begin label = l; dump = ~dump; #1; end
    endtask
    // a word that names no operation: nothing moves, nothing is counted, and bit 30 says so from then on
    reg [31:0] counts_before;
    task no_operation(input [31:0] word, input [8*128-1:0] what);
        begin
            axi_read(R_COUNTS, 1); counts_before = got;
            axi_write(R_PROBES, word, 4'hF);
            x_no_operation = 1;
            axi_read(R_PROBES, 1);
            check(got === x_read && got[30] === 1'b1, what);
            check(wrong_at === {N_SITES{1'b0}}, "a word that names no operation leaves every probe as it was");
            axi_read(R_COUNTS, 1); check(got === counts_before, "and is not counted as one");
        end
    endtask

    // CAP: how many clocks it was seen high at, and whether it was ever high for two in a row
    integer cap_clocks = 0; reg cap_before = 0, cap_twice = 0, cap_with_response = 1;
    always @(posedge clk) begin
        if (regs.cap) begin
            cap_clocks = cap_clocks + 1;
            if (cap_before) cap_twice = 1;
            if (!m_bvalid) cap_with_response = 0;
        end
        cap_before = regs.cap;
    end

    // the operation in hand: in the design for three clocks — the one the probes take it in, the one it is held
    // against them in, and the one in which that is weighed — and zero in every other; never at a capture; and no
    // transfer is taken while it is there. What the operation is, is gone after the second; whether a site differed is
    // kept for the third alone, and is zero there too unless a probe was held against the operation.
    integer hand_clocks = 0, look_clocks = 0, differs_clocks = 0;
    reg stayed = 0, at_a_capture = 0, taken_in_hand = 0, both = 0, look_not_after = 0, hand_before = 0, look_before = 0;
    reg differs_outside = 0;
    wire in_hand = regs.load || regs.drive || regs.look || regs.weigh;
    always @(posedge clk) begin
        if (rst_n) begin
            if (in_hand) hand_clocks = hand_clocks + 1;
            if (regs.look) look_clocks = look_clocks + 1;
            if (!(regs.load || regs.drive || regs.look) && (regs.op !== 3'd0 || regs.arg !== 8'd0)) stayed = 1;
            if (regs.cap && (in_hand || regs.op !== 3'd0 || regs.arg !== 8'd0 || regs.differs_at !== {N_SITES{1'b0}})) at_a_capture = 1;
            if (in_hand && (m_awready || m_wready || m_arready)) taken_in_hand = 1;
            if (regs.load && regs.drive) both = 1;
            if (regs.look !== hand_before || regs.weigh !== look_before) look_not_after = 1;
            if (regs.differs_at !== {N_SITES{1'b0}}) begin
                differs_clocks = differs_clocks + 1;
                if (!regs.weigh) differs_outside = 1;
            end
        end
        hand_before = rst_n && (regs.load || regs.drive);
        look_before = rst_n && regs.look;
    end

    // ------------------------------------------------------ the small register file, with no clock between transfers
    reg  [15:0] t_awaddr = 0, t_araddr = 0;
    reg  [31:0] t_wdata = 0;
    reg         t_awvalid = 0, t_wvalid = 0, t_arvalid = 0;
    wire        t_awready, t_wready, t_bvalid, t_arready, t_rvalid;
    wire [31:0] t_rdata;
    wire [1:0]  t_bresp, t_rresp;
    s3b_regs #(.N_SITES(4), .SITE_AS_S3A(3)) tight (
        .clk(clk), .rst_n(rst_n),
        .s_awaddr(t_awaddr), .s_awvalid(t_awvalid), .s_awready(t_awready), .s_wdata(t_wdata), .s_wstrb(4'hF), .s_wvalid(t_wvalid), .s_wready(t_wready),
        .s_bresp(t_bresp), .s_bvalid(t_bvalid), .s_bready(1'b1),
        .s_araddr(t_araddr), .s_arvalid(t_arvalid), .s_arready(t_arready), .s_rdata(t_rdata), .s_rresp(t_rresp), .s_rvalid(t_rvalid), .s_rready(1'b1));
    wire t_in_hand = tight.load || tight.drive || tight.look || tight.weigh;
    reg t_taken_in_hand = 0, t_cap_in_hand = 0;
    integer t_caps = 0;
    always @(posedge clk) begin
        if (t_in_hand && (t_awready || t_arready)) t_taken_in_hand = 1;
        if (tight.cap) begin t_caps = t_caps + 1; if (t_in_hand || tight.op !== 3'd0 || tight.arg !== 8'd0 || tight.differs_at !== 4'd0) t_cap_in_hand = 1; end
    end
    // a write whose valids are raised and held until it is taken; how many clocks it waited is returned
    integer waited;
    task tight_write(input [15:0] addr, input [31:0] data);
        begin
            t_awaddr = addr; t_wdata = data; t_awvalid = 1; t_wvalid = 1; waited = 0; #1;
            while (!t_awready && waited < TIMEOUT) begin @(posedge clk); #1; waited = waited + 1; end
            if (!t_awready) fail("a write to the small register file was never taken");
            @(posedge clk); #1; t_awvalid = 0; t_wvalid = 0;
        end
    endtask
    reg [31:0] t_got;
    task tight_read(input [15:0] addr);
        begin
            t_araddr = addr; t_arvalid = 1; waited = 0; #1;
            while (!t_arready && waited < TIMEOUT) begin @(posedge clk); #1; waited = waited + 1; end
            if (!t_arready) fail("a read of the small register file was never taken");
            @(posedge clk); #1; t_arvalid = 0; t_got = t_rdata;
        end
    endtask

    integer j, n, was_caps, was_hand;
    reg [31:0] c0, c1;
    initial begin
        repeat (4) @(negedge clk);
        check(wrong_at === {N_SITES{1'b0}}, "the probes hold their initial values while the reset is held");
        rst_n = 1; repeat (2) @(negedge clk);

        // the identification, the scratch register, the counter
        axi_read(R_ID, 1);       check(got === 32'h53334231, "the identification register");
        axi_write(R_ID, 32'hFFFFFFFF, 4'hF);
        axi_read(R_ID, 1);       check(got === 32'h53334231, "the identification register after a write to it");
        axi_read(R_SCRATCH, 1);  check(got === 32'h0, "the scratch register after reset");
        axi_write(R_SCRATCH, 32'hFFFFFFFF, 4'hF); axi_read(R_SCRATCH, 1); check(got === 32'hFFFFFFFF, "scratch all ones");
        axi_write(R_SCRATCH, 32'hA5A55A5A, 4'hF); axi_read(R_SCRATCH, 1); check(got === 32'hA5A55A5A, "scratch a pattern");
        axi_write(R_SCRATCH, 32'h5A5AA5A5, 4'hF); axi_read(R_SCRATCH, 1); check(got === 32'h5A5AA5A5, "scratch its complement");
        axi_write(R_SCRATCH, 32'h00000000, 4'h3); axi_read(R_SCRATCH, 1); check(got === 32'h5A5AA5A5, "a write of part of a word changes nothing");
        axi_read(R_COUNT, 1); c0 = got; axi_read(R_COUNT, 1); c1 = got;
        check(c1 !== c0 && c1 - c0 < 32'd100, "the counter goes on between two reads");

        // the probes as loaded: the initial values, and nothing counted
        axi_read(R_PROBES, 1); check(got === x_read, "PROBES reads what the initial values make it before anything is written");
        check(got[15:8] === 8'h00 && got[7:0] === 8'hFF, "as loaded no position holds the same at every site");
        check(wrong_at === {N_SITES{1'b0}}, "every probe holds its initial value before anything is written");
        say("loaded");
        axi_read(R_COUNTS, 1); check(got === 32'h0, "no operation and no capture counted before any was made");
        check(cap_clocks == 0, "CAP was not raised by anything so far");
        check(hand_clocks == 0, "and no operation was in hand");

        // the stop: the counter stands, and goes on again
        axi_read(R_STOP, 1);  check(got === 32'h0, "the stop is clear after reset");
        axi_write(R_STOP, 32'h00000001, 4'hF);
        axi_read(R_STOP, 1);  check(got === 32'h1, "the stop reads back");
        axi_read(R_COUNT, 1); c0 = got; repeat (20) @(negedge clk); axi_read(R_COUNT, 1); c1 = got;
        check(c1 === c0, "the counter stands while the stop is set");
        axi_write(R_STOP, 32'hFFFFFFFE, 4'hF);
        axi_read(R_STOP, 1);  check(got === 32'h0, "only bit 0 of what is written is the stop");
        axi_read(R_COUNT, 1); c1 = got; check(c1 !== c0 && c1 - c0 < 32'd100, "and goes on when it is cleared");
        axi_write(R_STOP, 32'h00000001, 4'hF);

        // BYTE: every one of 256 bytes, into the eight of every site
        for (n = 0; n < 256; n = n + 1) begin
            operation(OP_BYTE, n[7:0], "BYTE: PROBES reads the byte as held at every site, and its parity over an even number of sites");
            check(got === {16'd0, n[7:0], n[7:0]}, "BYTE: one site holds a one where every site does, and the parity is even");
        end
        say("byte ff");
        axi_write(R_PROBES, 32'h000000A5, 4'h7);
        axi_read(R_PROBES, 1); check(got === x_read && wrong_at === {N_SITES{1'b0}}, "a write of part of a word is no operation and loads nothing");
        axi_read(R_COUNTS, 1); check(got === 32'h0000_0100, "256 operations counted, and no capture");

        // CODE and CODE_N: probe p takes bit j of p, or its opposite
        for (j = 0; j < CODE_BITS; j = j + 1) begin
            operation(OP_CODE, j[7:0], "CODE: PROBES reads what bit j of every probe's number makes it");
            if (j < 3) check(got === {16'd0, {8{1'b1}} & (j == 0 ? 8'hAA : j == 1 ? 8'hCC : 8'hF0), (j == 0 ? 8'hAA : j == 1 ? 8'hCC : 8'hF0)},
                             "CODE 0 to 2: bit j of the position, the same at every site");
            else       check(got[15:0] === 16'h00FF, "CODE 3 and above: every position holds a one at some sites and a zero at others");
            label = {"code ", 8'd48 + j[7:0] / 8'd10, 8'd48 + j[7:0] % 8'd10}; dump = ~dump; #1;
            operation(OP_CODE_N, j[7:0], "CODE_N: PROBES reads what the opposite of bit j makes it");
            label = {"code_n ", 8'd48 + j[7:0] / 8'd10, 8'd48 + j[7:0] % 8'd10}; dump = ~dump; #1;
        end

        // INIT: the initial values again
        operation(OP_INIT, 8'd0, "INIT: PROBES reads what it read as loaded");
        say("init");

        // DRIVE: nothing loaded; the reset and the clear leave zero, the set and the preset one — the clear and the
        // preset in the clock they are raised in, without its edge; the reset and the set at its edge
        operation(OP_BYTE, 8'hA5, "a byte before the kinds are driven");
        before_drive = 8'hA5;
        operation(OP_DRIVE, 8'd0, "DRIVE: PROBES reads zero at the sites of FDRE and FDCE and one at those of FDSE and FDPE");
        check(mid_wrong_at === {N_SITES{1'b0}}, "DRIVE, in the middle of its clock: the clear and the preset have acted, the reset and the set not yet");
        say("drive");
        operation(OP_BYTE, 8'h5A, "the opposite byte before the kinds are driven");
        before_drive = 8'h5A;
        operation(OP_DRIVE, 8'd0, "DRIVE from the opposite byte: the same");
        check(mid_wrong_at === {N_SITES{1'b0}}, "DRIVE from the opposite byte, in the middle of its clock");
        repeat (50) @(negedge clk);
        check(wrong_at === {N_SITES{1'b0}}, "the probes hold while nothing is asked");
        axi_read(R_COUNTS, 1); check(got === 32'h0000_011B, "283 operations counted, and no capture");
        check(cap_clocks == 0, "CAP was not raised by any of it");

        // the capture: one write, one pulse of one clock, with the response; and nothing else moves
        axi_read(R_COUNT, 1); c0 = got;
        axi_write(R_CAPTURE, 32'h00000001, 4'hF);
        repeat (3) @(negedge clk);
        check(cap_clocks == 1 && !cap_twice, "one write of CAPTURE is one clock of CAP");
        check(cap_with_response, "in the clock in which the write is answered");
        check(wrong_at === {N_SITES{1'b0}}, "the probes are as they were after the capture");
        axi_read(R_PROBES, 1);  check(got === x_read, "and PROBES reads so");
        axi_read(R_COUNT, 1);   check(got === c0, "the stopped counter stands across it");
        axi_read(R_COUNTS, 1);  check(got === 32'h0001_011B, "the design counted the capture");
        axi_read(R_CAPTURE, 1); check(got === 32'h0, "CAPTURE reads zero");
        check(cap_clocks == 1, "and a read of it raises nothing");
        axi_write(R_CAPTURE, 32'h00000000, 4'hF);
        axi_write(R_CAPTURE, 32'hFFFFFFFF, 4'hF);
        repeat (3) @(negedge clk);
        check(cap_clocks == 3 && !cap_twice, "whatever is written: one pulse a write, each of one clock");
        axi_write(R_CAPTURE, 32'h00000001, 4'h1);
        repeat (3) @(negedge clk);
        check(cap_clocks == 3, "a write of part of a word is no capture");
        bready_delay = 5;
        axi_write(R_CAPTURE, 32'h00000001, 4'hF);
        bready_delay = 0;
        repeat (3) @(negedge clk);
        check(cap_clocks == 4 && !cap_twice, "a response taken five clocks late: still one clock of CAP");
        axi_read(R_COUNTS, 1);  check(got === 32'h0004_011B, "four captures counted");
        repeat (50) @(negedge clk);
        check(cap_clocks == 4, "and CAP stays low while nothing is asked");

        // nothing but the probes holds what the probes hold
        check(hand_clocks == 3 * 283 && look_clocks == 283, "an operation is in hand for three clocks, the second of them the look");
        check(!stayed, "what an operation is, is zero in every clock but the first two of them");
        check(differs_clocks == 0, "no site was ever said to differ: those flip-flops were zero in every clock");
        check(!at_a_capture, "and zero at every capture");
        check(!taken_in_hand, "no transfer is taken while an operation is in hand");
        check(!both && !look_not_after, "the probes are loaded or driven, never both; looked at in the clock after, weighed in the one after that, and in no other");
        check(regs.op === 3'd0 && regs.arg === 8'd0 && !in_hand, "nothing is in hand now");

        // words that name no operation: nothing moves, and bit 30 stays
        axi_read(R_PROBES, 1); check(got[31:30] === 2'b00, "neither of the two bits that stay is set so far");
        no_operation(32'h0000_0500, "operation 5 is none");
        no_operation(32'h0000_0600, "operation 6 is none");
        no_operation(32'h0000_07FF, "operation 7 is none");
        no_operation(32'h0000_010B, "CODE of bit 11 is none: a probe's number has eleven bits");
        no_operation(32'h0000_02FF, "CODE_N of bit 255 is none");
        no_operation(32'h0000_0301, "INIT with an argument is none");
        no_operation(32'h0000_0480, "DRIVE with an argument is none");
        no_operation(32'h0000_0800, "a word with bit 11 set is none");
        no_operation(32'h8000_0000, "a word with bit 31 set is none");
        no_operation(32'hFFFF_F8A5, "a byte under upper bits that are set is none");
        operation(OP_BYTE, 8'h3C, "an operation after them is made as before, and bit 30 stays");
        was_hand = hand_clocks;

        // a probe that does not hold what an operation names: bit 31, for good; and the parity says where.
        // (The simulator leaves a net at what it was held to until its driver changes again, so after each of the
        // two the probes are written to the opposite and back.)
        force regs.at[77].q[2] = 1'b1;
        axi_write(R_PROBES, 32'h0000_0000, 4'hF);          // BYTE 00
        x_op = OP_BYTE; x_arg = 8'h00; x_differed = 1;
        axi_read(R_PROBES, 1);
        check(got === (x_read | 32'h0004_0004), "one probe held at one against an operation: bit 31, the parity of its position, and one site holds a one there");
        release regs.at[77].q[2];
        check(differs_clocks == 1 && !differs_outside && regs.differs_at === {N_SITES{1'b0}}, "that site was said to differ for one clock, the third of the operation, and no longer");
        operation(OP_BYTE, 8'hFF, "every probe one, and bit 31 stays");
        operation(OP_BYTE, 8'h00, "the operation made again with nothing held: the probes read zero, and bit 31 stays");
        operation(OP_BYTE, 8'hFF, "every probe one again");
        force regs.at[200].q[7] = 1'b0;
        #1; axi_read(R_PROBES, 1);
        check(got === (x_read ^ 32'h0080_8000), "one probe at zero among 1,776 at one: not every site holds a one there, and the parity says so");
        release regs.at[200].q[7];
        operation(OP_BYTE, 8'h00, "every probe zero");
        operation(OP_BYTE, 8'hFF, "and one: every probe is its own again");
        check(hand_clocks == was_hand + 3 * 6, "six operations since");
        check(differs_clocks == 1 && !differs_outside && !at_a_capture, "and no site was said to differ but that once");

        // the offset that is nothing, and what is no register: reads zero, takes a write and does nothing — and answers
        was_caps = cap_clocks;
        axi_read(R_COUNTS, 1); c0 = got;
        axi_write(R_NONE, 32'hFFFFFFFF, 4'hF);
        axi_read(R_NONE, 1);        check(got === 32'h0, "the unused offset reads zero after a write to it");
        axi_write(R_COUNT, 32'h0, 4'hF); axi_write(R_COUNTS, 32'h0, 4'hF);
        axi_read(R_COUNTS, 1);      check(got === c0, "writes to the counter and to the counts do nothing");
        axi_read(32'h0000_0020, 1); check(got === 32'h0, "an address above the eight registers reads zero");
        axi_read(32'h0000_8010, 1); check(got === 32'h0, "a far address does not read the probes");
        axi_write(32'h0000_8010, 32'h00000000, 4'hF);
        axi_write(32'h0000_8018, 32'h00000001, 4'hF);
        repeat (3) @(negedge clk);
        check(wrong_at === {N_SITES{1'b0}}, "nor does a write there make an operation");
        check(cap_clocks == was_caps, "nor one to the far address of CAPTURE raise CAP");
        axi_read(R_COUNTS, 1);      check(got === c0, "and nothing was counted");
        axi_read(R_SCRATCH, 1);     check(got === 32'h5A5AA5A5, "the scratch register is as it was left");
        axi_read(R_ID, 2);          check(got === 32'h5A5AA5A5, "a read of two beats: the second beat is the next register");

        // the small register file: transfers with no clock between them wait for the operation in hand
        @(posedge clk); #1;
        tight_read(16'h0000);  check(t_got === 32'h53334231, "the small register file answers");
        tight_write(16'h0010, 32'h0000_00FF); check(waited == 0, "an operation is taken at once when none is in hand");
        tight_write(16'h0018, 32'h0000_0001); check(waited >= 3, "a write of CAPTURE right behind an operation waits for it");
        tight_read(16'h0010);  check(t_got === 32'h0000_FFFF, "and a read behind them reads the operation's result");
        tight_write(16'h0010, 32'h0000_0400);
        tight_read(16'h0010);  check(waited >= 3 && t_got === 32'h00FF_00FF, "a read right behind DRIVE waits for it, and reads its result: one site of the four holds ones");
        tight_write(16'h0010, 32'h0000_0103);
        tight_write(16'h0010, 32'h0000_0203); check(waited >= 3, "an operation right behind an operation waits for it");
        tight_write(16'h0018, 32'h0000_0001);
        tight_read(16'h001C);  check(t_got === 32'h0002_0004, "four operations and two captures counted");
        repeat (4) @(posedge clk);
        check(t_caps == 2 && !t_cap_in_hand, "CAP was raised twice, and never with an operation in hand");
        check(!t_taken_in_hand, "no transfer was taken while an operation was in hand");

        if (failures == 0) $display("S3B BENCH PASS: %0d checks", checks);
        else               $display("S3B BENCH FAIL: %0d of %0d checks", failures, checks);
        $finish;
    end

    initial begin #400_000_000; $display("S3B BENCH FAIL: the bench did not come to its end"); $finish; end
endmodule

`default_nettype wire
