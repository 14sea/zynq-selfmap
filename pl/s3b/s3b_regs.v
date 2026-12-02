// zynq-selfmap probe design s3b — the register file, the flip-flops it stands in front of, and
// the capture primitive. docs/s3_plan.md, sections 41 to 43; the registers, the sites and the
// probes are listed in pl/s3b/design.json.
//
// Eight flip-flops at each of N_SITES sites — the probes, 8 x N_SITES of them — behind the eight
// registers of s3a at the same offsets, so that the prober's image, which knows a design by its
// offsets alone, runs this design too. PROBES is not s3a's:
//
//   0x00 ID        the fixed word "S3B1"
//   0x04 SCRATCH   read, write: a word
//   0x08 COUNT     a counter of the clock; it stands while STOP is set
//   0x0c STOP      bit 0: the counter stands
//   0x10 PROBES    write: ONE OPERATION ON EVERY PROBE AT ONCE, named by the word written —
//                    bits 10..8  the operation
//                    bits  7..0  its argument
//                    bits 31..11 zero
//                      0  BYTE     argument b: probe k of every site takes bit k of b
//                      1  CODE     argument j (0 to 10): probe p takes bit j of p
//                      2  CODE_N   argument j (0 to 10): probe p takes the opposite of bit j of p
//                      3  INIT     argument 0: every probe takes its initial value
//                      4  DRIVE    argument 0: nothing is loaded; for one clock the R of every
//                                  FDRE, the S of every FDSE, the CLR of every FDCE and the PRE
//                                  of every FDPE is raised
//                    A word that is none of these does nothing to the probes and sets bit 30 of
//                    what PROBES reads, for good.
//                  read: made from the probes in the clock of the read —
//                    bits  7..0  position k: one site at least holds a one there
//                    bits 15..8  position k: every site holds a one there
//                    bits 23..16 position k: the parity of what the sites hold there
//                    bit  30     a word that names no operation was written, at some time
//                    bit  31     after some operation a probe did not hold what the operation
//                                names for it, at some time
//   0x14 —         no register: reads zero, a write does nothing
//   0x18 CAPTURE   a write is one pulse of one clock on the capture primitive's CAP
//   0x1c COUNTS    operations made on the probes (bits 15..0), pulses on CAP (bits 31..16)
//
// Probe p is probe k of site s, p = 8 s + k. The kind of a site is its number's remainder by
// four — 0 FDRE, 1 FDSE, 2 FDCE, 3 FDPE — and its eight initial values are the low byte of
// init_of(s + 1), the arithmetic of s2b; but site SITE_AS_S3A is eight FDRE with the initial
// values 0x69, as the one slice of s3a was. pl/s3b/make_s3b.py makes the same numbers and writes
// them into design.json; a test holds the two alike.
//
// EVERY TRANSFER IS ANSWERED. A write is taken whenever no response is pending and no operation
// is in hand, and answered in the next cycle; a read likewise. An operation is in hand for three
// clocks, so no transfer waits longer than that for it. No address, no strobe and no value can
// leave a channel waiting: an address that is no register reads zero and a write to it does
// nothing. A slave that does not answer stalls the processor until the board is switched off
// and on.
//
// AN OPERATION TAKES THREE CLOCKS after the one that took its write. In the first the probes
// take what it names (`load`), or are driven (`drive`). In the second (`look`) what the eight of
// each site hold is held against what it named, and whether they differ is kept, a flip-flop a
// site (`differs_at`). In the third (`weigh`) bit 31 is set if any site's did. What the
// operation is (`op`, `arg`) is in the design for the first two and is zero in every other
// clock; `differs_at` is zero in every clock but the third, and in that one too unless a probe
// did not hold what it should. (The look and the weighing were one clock until the first build,
// 2026-12-02: that path alone did not meet the clock. docs/s3_plan.md, section 44.)
//
// NOTHING ELSE HOLDS WHAT THE PROBES HOLD. A capture takes every flip-flop of the design, and a
// flip-flop that held the same as a probe at every capture could not be told from the probe
// (docs/s3_plan.md, section 21). So: no register keeps what was written; what a read of PROBES
// gives is made from the probes in the clock of the read and goes into the read data register
// and nowhere else — there is no register in it (section 42, point 3); and a write of CAPTURE
// is taken only when no operation is in hand, so `op`, `arg`, `load`, `drive`, `look`, `weigh`
// and `differs_at` are zero at every capture. `differs_at` says of a site that its probes were
// not what they should be: with a design that works it is zero in every clock, whatever the
// probes hold. What else of the design is alike or not from one capture to the next
// is the lists' to keep: the last word read before a capture stays in the read data register,
// and the counts of operations and of captures count.
//
// THE CAPTURE: one CAPTUREE2, ONESHOT "FALSE". A write of CAPTURE raises CAP for one clock —
// the clock after the one that took the write, the same in which the write is answered. No
// other thing in the design raises it.
//
// THE DESIGN HAS NO MEMORY BUT FLIP-FLOPS: no RAM, no shift register (every register is kept
// from being turned into one, `shreg_extract`), no array in this file.

`default_nettype none

module s3b_regs #(
    parameter [31:0] ID_WORD = 32'h5333_4231,          // "S3B1"
    parameter integer N_SITES = 222,
    parameter integer SITE_AS_S3A = 110
) (
    input  wire        clk,
    input  wire        rst_n,

    input  wire [15:0] s_awaddr,
    input  wire        s_awvalid,
    output wire        s_awready,
    input  wire [31:0] s_wdata,
    input  wire [3:0]  s_wstrb,
    input  wire        s_wvalid,
    output wire        s_wready,
    output wire [1:0]  s_bresp,
    output reg         s_bvalid,
    input  wire        s_bready,

    input  wire [15:0] s_araddr,
    input  wire        s_arvalid,
    output wire        s_arready,
    output reg  [31:0] s_rdata,
    output wire [1:0]  s_rresp,
    output reg         s_rvalid,
    input  wire        s_rready
);
    localparam [2:0] R_ID = 3'd0, R_SCRATCH = 3'd1, R_COUNT = 3'd2, R_STOP = 3'd3,
                     R_PROBES = 3'd4, R_NONE = 3'd5, R_CAPTURE = 3'd6, R_COUNTS = 3'd7;
    localparam [2:0] OP_BYTE = 3'd0, OP_CODE = 3'd1, OP_CODE_N = 3'd2, OP_INIT = 3'd3, OP_DRIVE = 3'd4;
    localparam integer CODE_BITS = 11;                  // a probe's number has eleven bits

    // the arithmetic of pl/s2b/s2b_regs.v, and of pl/s3b/make_s3b.py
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
    // the eight initial values of site s, bit k for probe k
    function [7:0] site_init(input integer s);
        reg [63:0] x;
        begin
            x = init_of(s + 1);
            site_init = (s == SITE_AS_S3A) ? 8'h69 : x[7:0];
        end
    endfunction
    // the kind of site s: 0 FDRE, 1 FDSE, 2 FDCE, 3 FDPE
    function [1:0] site_kind(input integer s);
        site_kind = (s == SITE_AS_S3A) ? 2'd0 : s % 4;
    endfunction

    (* shreg_extract = "no" *) reg [31:0] scratch;
    (* shreg_extract = "no" *) reg [31:0] count;
    // The stop is kept as it is written here: left alone, the tools keep its opposite in a flip-flop of another
    // name (2026-12-02), and the build holds every flip-flop to the name the source gives it.
    (* shreg_extract = "no", DONT_TOUCH = "yes" *) reg        stop;
    // The operation in hand: one register and one net each for every probe. A copy made of one of
    // them for its many loads would be a flip-flop the source does not declare; the build counts.
    (* shreg_extract = "no", DONT_TOUCH = "yes" *) reg [2:0]  op;
    (* shreg_extract = "no", DONT_TOUCH = "yes" *) reg [7:0]  arg;
    (* shreg_extract = "no", DONT_TOUCH = "yes" *) reg        load;
    (* shreg_extract = "no", DONT_TOUCH = "yes" *) reg        drive;
    (* shreg_extract = "no" *) reg        look, weigh;
    (* shreg_extract = "no" *) reg [N_SITES-1:0] differs_at;   // site s: after the operation in hand, one of its eight did not hold what it names
    (* shreg_extract = "no" *) reg        differed, no_operation;
    (* shreg_extract = "no" *) reg        cap;
    (* shreg_extract = "no" *) reg [15:0] operations, captures;

    wire [N_SITES-1:0] site_differs;                    // site s, now: one of its eight does not hold what the operation in hand names
    wire [7:0] any_one, every_one, parity;              // by position, over all sites

    // ---------------------------------------------------------------- the two channels
    // A write is taken when the address and the data are both there, no response waits and no
    // operation is in hand. The front holds both valid until both are ready, so nothing is lost
    // by waiting.
    wire busy = load || drive || look || weigh;
    wire wr = s_awvalid && s_wvalid && !s_bvalid && !busy;
    assign s_awready = wr;
    assign s_wready  = wr;
    assign s_bresp   = 2'b00;

    wire rd = s_arvalid && !s_rvalid && !busy;
    assign s_arready = rd;
    assign s_rresp   = 2'b00;

    // only the eight words at the bottom of the address space are registers, and only a write
    // of the whole word is one
    wire        wr_reg = wr && (s_awaddr[15:5] == 11'd0) && (s_awaddr[1:0] == 2'b00) && (s_wstrb == 4'hF);
    wire [2:0]  wr_sel = s_awaddr[4:2];
    wire        rd_reg = (s_araddr[15:5] == 11'd0) && (s_araddr[1:0] == 2'b00);
    wire [2:0]  rd_sel = s_araddr[4:2];

    // the word written to PROBES: which operation, and whether it is one
    wire [2:0]  w_op  = s_wdata[10:8];
    wire [7:0]  w_arg = s_wdata[7:0];
    wire        w_is  = (s_wdata[31:11] == 21'd0) &&
                        ((w_op == OP_BYTE) ||
                         ((w_op == OP_CODE || w_op == OP_CODE_N) && (w_arg < CODE_BITS)) ||
                         ((w_op == OP_INIT || w_op == OP_DRIVE) && (w_arg == 8'd0)));

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_bvalid     <= 1'b0;
            s_rvalid     <= 1'b0;
            s_rdata      <= 32'd0;
            scratch      <= 32'd0;
            count        <= 32'd0;
            stop         <= 1'b0;
            op           <= 3'd0;
            arg          <= 8'd0;
            load         <= 1'b0;
            drive        <= 1'b0;
            look         <= 1'b0;
            weigh        <= 1'b0;
            differs_at   <= {N_SITES{1'b0}};
            differed     <= 1'b0;
            no_operation <= 1'b0;
            cap          <= 1'b0;
            operations   <= 16'd0;
            captures     <= 16'd0;
        end else begin
            if (!stop) count <= count + 32'd1;
            load  <= 1'b0;                               // one clock each, and only when asked
            drive <= 1'b0;
            cap   <= 1'b0;
            look  <= load || drive;                      // the clock after the probes took it
            weigh <= look;                               // and the one after that
            differs_at <= look ? site_differs : {N_SITES{1'b0}};   // held against the probes, site by site: kept for one clock
            if (look) begin                              // what the operation was is gone
                op  <= 3'd0;
                arg <= 8'd0;
            end
            if (weigh && (|differs_at)) differed <= 1'b1;

            if (s_bvalid && s_bready) s_bvalid <= 1'b0;
            if (wr) begin
                s_bvalid <= 1'b1;
                if (wr_reg) begin
                    case (wr_sel)
                        R_SCRATCH: scratch <= s_wdata;
                        R_STOP:    stop    <= s_wdata[0];
                        R_PROBES:  if (w_is) begin
                                       op <= w_op; arg <= w_arg; operations <= operations + 16'd1;
                                       if (w_op == OP_DRIVE) drive <= 1'b1; else load <= 1'b1;
                                   end else no_operation <= 1'b1;
                        R_CAPTURE: begin cap <= 1'b1; captures <= captures + 16'd1; end
                        default: ;
                    endcase
                end
            end

            if (s_rvalid && s_rready) s_rvalid <= 1'b0;
            if (rd) begin
                s_rvalid <= 1'b1;
                s_rdata  <= 32'd0;
                if (rd_reg) begin
                    case (rd_sel)
                        R_ID:      s_rdata <= ID_WORD;
                        R_SCRATCH: s_rdata <= scratch;
                        R_COUNT:   s_rdata <= count;
                        R_STOP:    s_rdata <= {31'd0, stop};
                        R_PROBES:  s_rdata <= {differed, no_operation, 6'd0, parity, every_one, any_one};
                        R_COUNTS:  s_rdata <= {captures, operations};
                        default:   s_rdata <= 32'd0;
                    endcase
                end
            end
        end
    end

    // ------------------------------------------------------------------- the probes
    // At every site eight flip-flops of the site's kind, with the one clock and the one clock
    // enable. Nothing loads them but an operation, on the clock edge at which `load` is seen
    // set; no reset of the design reaches them, and their R, S, CLR or PRE is `drive` and
    // nothing else: what they hold after configuration is their INIT.
    genvar s, k;
    generate
        for (s = 0; s < N_SITES; s = s + 1) begin : at
            localparam [7:0] INIT = site_init(s);
            localparam [1:0] KIND = site_kind(s);
            wire [7:0] q;                               // what the eight hold
            wire [7:0] d;                               // what the operation in hand names for each
            assign site_differs[s] = (q != d);
            for (k = 0; k < 8; k = k + 1) begin : probe
                localparam [15:0] NUMBER = 8 * s + k;   // the probe's number; bits 11 and above are zero
                wire [15:0] number = NUMBER;
                wire in_code = number[arg[3:0]];
                assign d[k] = (op == OP_BYTE)   ? arg[k]   :
                              (op == OP_CODE)   ? in_code  :
                              (op == OP_CODE_N) ? !in_code :
                              (op == OP_INIT)   ? INIT[k]  :
                                                  KIND[0];     // driven: zero by R and CLR, one by S and PRE
                if (KIND == 2'd0) begin : is
                    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .R(drive));
                end else if (KIND == 2'd1) begin : is
                    (* DONT_TOUCH = "yes" *) FDSE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .S(drive));
                end else if (KIND == 2'd2) begin : is
                    (* DONT_TOUCH = "yes" *) FDCE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .CLR(drive));
                end else begin : is
                    (* DONT_TOUCH = "yes" *) FDPE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .PRE(drive));
                end
            end
        end
        // what a read of PROBES is made from: position k at every site
        for (k = 0; k < 8; k = k + 1) begin : position
            wire [N_SITES-1:0] held;
            for (s = 0; s < N_SITES; s = s + 1) begin : of
                assign held[s] = at[s].q[k];
            end
            assign any_one[k]   = |held;
            assign every_one[k] = &held;
            assign parity[k]    = ^held;
        end
    endgenerate

    // ------------------------------------------------------------------ the capture
    (* DONT_TOUCH = "yes" *) CAPTUREE2 #(.ONESHOT("FALSE")) capture (.CAP(cap), .CLK(clk));
endmodule

`default_nettype wire
