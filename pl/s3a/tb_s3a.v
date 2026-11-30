// zynq-selfmap probe design s3a — bench: an AXI3 master, as M_AXI_GP0 is one, in front of the
// copied AXI3 front and the register file, with Vivado's simulation models of FDRE and CAPTUREE2.
//
// What it holds: every register does what pl/s3a/design.json says; the probes hold their initial
// values until PROBES is written, and bit k written goes into probe k and nowhere else (looked at
// inside the models, not only through the register); the counter stands while STOP is set; one
// write of CAPTURE makes one pulse of one clock on CAP, in the clock in which the write is
// answered — however long the master lets the answer wait — and nothing else makes one; and every transfer is answered — every wait here is
// bounded, and running out of cycles is a failure with the place named, never a bench that stands
// still. The capture itself is not simulated: Vivado's model of CAPTUREE2 does nothing.
//
// It is what stands in for the board before the board: a slave that does not answer cannot be
// met by the prober's twin, and on the board it costs a power cycle.

`timescale 1ns/1ps
`default_nettype none

module tb_s3a;
    localparam integer TIMEOUT = 200;
    localparam [1:0] OKAY = 2'b00;
    localparam [31:0] R_ID = 32'h00, R_SCRATCH = 32'h04, R_COUNT = 32'h08, R_STOP = 32'h0C,
                      R_PROBES = 32'h10, R_NONE = 32'h14, R_CAPTURE = 32'h18, R_COUNTS = 32'h1C;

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

    s3a_regs regs (
        .clk(clk), .rst_n(rst_n),
        .s_awaddr(m_awaddr), .s_awvalid(m_awvalid), .s_awready(m_awready), .s_wdata(m_wdata), .s_wstrb(m_wstrb), .s_wvalid(m_wvalid), .s_wready(m_wready),
        .s_bresp(m_bresp), .s_bvalid(m_bvalid), .s_bready(m_bready),
        .s_araddr(m_araddr), .s_arvalid(m_arvalid), .s_arready(m_arready), .s_rdata(m_rdata), .s_rresp(m_rresp), .s_rvalid(m_rvalid), .s_rready(m_rready));

    task fail(input [8*96-1:0] what);
        begin failures = failures + 1; $display("FAIL at %0t: %0s", $time, what); end
    endtask
    task check(input ok, input [8*96-1:0] what);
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

    // the probes as the models hold them, bit k from probe k
    wire [7:0] held = {regs.probe7.Q, regs.probe6.Q, regs.probe5.Q, regs.probe4.Q, regs.probe3.Q, regs.probe2.Q, regs.probe1.Q, regs.probe0.Q};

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

    // the word written to the probes: in the design only in the clock in which the probes take it, and never at a capture
    integer data_clocks = 0; reg data_stayed = 0, data_at_a_capture = 0;
    always @(posedge clk) begin
        if (rst_n && regs.probe_d !== 8'h00) begin               // from the release of the reset on
            data_clocks = data_clocks + 1;
            if (!regs.probe_ce) data_stayed = 1;
            if (regs.cap) data_at_a_capture = 1;
        end
    end

    integer k, was_caps;
    reg [31:0] c0, c1;
    reg [7:0]  p;
    initial begin
        repeat (4) @(negedge clk);
        check(held === 8'h69, "the probes hold their initial values while the reset is held");
        rst_n = 1; repeat (2) @(negedge clk);

        // the identification, the scratch register, the counter
        axi_read(R_ID, 1);       check(got === 32'h53334131, "the identification register");
        axi_write(R_ID, 32'hFFFFFFFF, 4'hF);
        axi_read(R_ID, 1);       check(got === 32'h53334131, "the identification register after a write to it");
        axi_read(R_SCRATCH, 1);  check(got === 32'h0, "the scratch register after reset");
        axi_write(R_SCRATCH, 32'hFFFFFFFF, 4'hF); axi_read(R_SCRATCH, 1); check(got === 32'hFFFFFFFF, "scratch all ones");
        axi_write(R_SCRATCH, 32'hA5A55A5A, 4'hF); axi_read(R_SCRATCH, 1); check(got === 32'hA5A55A5A, "scratch a pattern");
        axi_write(R_SCRATCH, 32'h5A5AA5A5, 4'hF); axi_read(R_SCRATCH, 1); check(got === 32'h5A5AA5A5, "scratch its complement");
        axi_write(R_SCRATCH, 32'h00000000, 4'h3); axi_read(R_SCRATCH, 1); check(got === 32'h5A5AA5A5, "a write of part of a word changes nothing");
        axi_read(R_COUNT, 1); c0 = got; axi_read(R_COUNT, 1); c1 = got;
        check(c1 !== c0 && c1 - c0 < 32'd100, "the counter goes on between two reads");

        // the probes as loaded: the initial values, and nothing counted
        axi_read(R_PROBES, 1); check(got === 32'h00000069, "the probes read their initial values before anything is written");
        axi_read(R_COUNTS, 1); check(got === 32'h0, "no load and no capture counted before any was made");
        check(cap_clocks == 0, "CAP was not raised by anything so far");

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

        // the probes: every one of 256 contents, written and read back through the register and inside the models
        for (k = 0; k < 256; k = k + 1) begin
            axi_write(R_PROBES, {24'hFFFFFF, k[7:0]}, 4'hF);
            axi_read(R_PROBES, 1);
            check(got === {24'd0, k[7:0]}, "the probes read back what was written, and the upper bits read zero");
            check(held === k[7:0], "bit k of what was written is in probe k");
        end
        axi_write(R_PROBES, 32'h000000A5, 4'h7);
        axi_read(R_PROBES, 1); check(got === 32'h000000FF, "a write of part of a word loads nothing");
        axi_write(R_PROBES, 32'h000000A5, 4'hF);
        repeat (50) @(negedge clk);
        check(held === 8'hA5, "the probes hold while nothing is asked");
        axi_read(R_COUNTS, 1); check(got === 32'h0000_0101, "the design counted 257 loads and no capture");
        check(cap_clocks == 0, "CAP was not raised by any of it");

        // the capture: one write, one pulse of one clock, with the response; and nothing else moves
        axi_read(R_COUNT, 1); c0 = got;
        axi_write(R_CAPTURE, 32'h00000001, 4'hF);
        repeat (3) @(negedge clk);
        check(cap_clocks == 1 && !cap_twice, "one write of CAPTURE is one clock of CAP");
        check(cap_with_response, "in the clock in which the write is answered");
        check(held === 8'hA5, "the probes are as they were after the capture");
        axi_read(R_PROBES, 1);  check(got === 32'h000000A5, "and read so");
        axi_read(R_COUNT, 1);   check(got === c0, "the stopped counter stands across it");
        axi_read(R_COUNTS, 1);  check(got === 32'h0001_0101, "the design counted the capture");
        axi_read(R_CAPTURE, 1); check(got === 32'h0, "CAPTURE reads zero");
        check(cap_clocks == 1, "and a read of it raises nothing");
        axi_write(R_CAPTURE, 32'h00000000, 4'hF);
        axi_write(R_CAPTURE, 32'hFFFFFFFF, 4'hF);
        repeat (3) @(negedge clk);
        check(cap_clocks == 3 && !cap_twice, "whatever is written: one pulse a write, each of one clock");
        axi_write(R_CAPTURE, 32'h00000001, 4'h1);
        repeat (3) @(negedge clk);
        check(cap_clocks == 3, "a write of part of a word is no capture");
        axi_read(R_COUNTS, 1);  check(got === 32'h0003_0101, "three captures counted");
        // a master that takes the response late: the pulse is one clock all the same, and the write is one capture.
        // (When the processor takes a response is not this design's to say. The front takes the register file's
        // response in the next clock whatever the master does; this shows the whole path with a master that waits.)
        bready_delay = 5;
        axi_write(R_CAPTURE, 32'h00000001, 4'hF);
        bready_delay = 0;
        repeat (3) @(negedge clk);
        check(cap_clocks == 4 && !cap_twice, "a response taken five clocks late: still one clock of CAP");
        axi_read(R_COUNTS, 1);  check(got === 32'h0004_0101, "and counted once");
        repeat (50) @(negedge clk);
        check(cap_clocks == 4, "and CAP stays low while nothing is asked");

        // nothing but the probes holds what the probes hold: 256 words were written that are not zero (the 255 of the
        // loop, and a5 once), each in the design for one clock
        check(data_clocks == 256, "a word written to the probes is in the data register for one clock");
        check(!data_stayed, "the data register is zero in every clock but the one the probes take it in");
        check(!data_at_a_capture, "the data register is zero at every capture");
        check(regs.probe_d === 8'h00 && held === 8'hA5, "the data register is zero now, and the probes are not");

        // the offset that is nothing, and what is no register: reads zero, takes a write and does nothing — and answers
        was_caps = cap_clocks;
        axi_write(R_NONE, 32'hFFFFFFFF, 4'hF);
        axi_read(R_NONE, 1);        check(got === 32'h0, "the unused offset reads zero after a write to it");
        axi_write(R_COUNT, 32'h0, 4'hF); axi_write(R_COUNTS, 32'h0, 4'hF);
        axi_read(R_COUNTS, 1);      check(got === 32'h0004_0101, "writes to the counter and to the counts do nothing");
        axi_read(32'h0000_0020, 1); check(got === 32'h0, "an address above the eight registers reads zero");
        axi_read(32'h0000_8010, 1); check(got === 32'h0, "a far address does not read the probes");
        axi_write(32'h0000_8010, 32'h00000000, 4'hF);
        axi_write(32'h0000_8018, 32'h00000001, 4'hF);
        repeat (3) @(negedge clk);
        check(held === 8'hA5, "nor does a write there load them");
        check(cap_clocks == was_caps, "nor one to the far address of CAPTURE raise CAP");
        axi_read(R_SCRATCH, 1);     check(got === 32'h5A5AA5A5, "the scratch register is as it was left");
        // a read of two beats is answered beat for beat, the last one marked
        axi_read(R_ID, 2);          check(got === 32'h5A5AA5A5, "a read of two beats: the second beat is the next register");

        if (failures == 0) $display("S3A BENCH PASS: %0d checks", checks);
        else               $display("S3A BENCH FAIL: %0d of %0d checks", failures, checks);
        $finish;
    end

    initial begin #40_000_000; $display("S3A BENCH FAIL: the bench did not come to its end"); $finish; end
endmodule

`default_nettype wire
