// zynq-selfmap probe design s3a — the register file, the eight flip-flops it stands in front
// of, and the capture primitive. docs/s3_plan.md, sections 6 and 17; the registers are listed
// in pl/s3a/design.json.
//
// An AXI4-Lite slave of eight registers, on the offsets of s2a. It is driven by the AXI3 front
// copied from zynq-fabricmap (imported/fabricmap/carrier_axi3_lite.v), which presents the write
// address and the write data together and passes the read channel through.
//
// EVERY TRANSFER IS ANSWERED. A write is taken whenever no response is pending and answered
// in the next cycle; a read likewise. No address, no strobe and no value can leave a channel
// waiting: an address that is no register reads zero and a write to it does nothing. A slave
// that does not answer stalls the processor until the board is switched off and on.
//
// THE PROBES are eight FDRE, each instantiated by name and placed by the constraints. No reset
// reaches them (R is tied low) and nothing loads them but a write of PROBES: what they hold
// after configuration is their INIT, bit k of PROBES_INIT for probe k.
//
// NOTHING ELSE HOLDS WHAT THE PROBES HOLD. A capture takes every flip-flop of the design, and a
// flip-flop that held the same as a probe at every capture could not be told from the probe.
// The word written to PROBES is in the design for one clock — the one at whose end the probes
// take it — and is zero in every other, so at every capture. (Until 2026-11-30 it stayed; the
// external review of S3.1 found it: docs/s3_plan.md, section 21.) What else of the design is
// alike or not from one capture to the next is the lists' to keep: the last word read before a
// capture stays in the read data register, and the counts of loads and of captures count.
//
// THE CAPTURE: one CAPTUREE2, ONESHOT "FALSE". A write of CAPTURE raises CAP for one clock —
// the clock after the one that took the write, the same in which the write is answered. No
// other thing in the design raises it.
//
// THE DESIGN HAS NO MEMORY BUT FLIP-FLOPS: no RAM, no shift register (every register is kept
// from being turned into one, `shreg_extract`), no array in this file.

`default_nettype none

module s3a_regs #(
    parameter [31:0] ID_WORD = 32'h5333_4131,          // "S3A1"
    parameter [7:0]  PROBES_INIT = 8'h69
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

    (* shreg_extract = "no" *) reg [31:0] scratch;
    (* shreg_extract = "no" *) reg [31:0] count;
    (* shreg_extract = "no" *) reg        stop;
    (* shreg_extract = "no" *) reg [7:0]  probe_d;
    (* shreg_extract = "no" *) reg        probe_ce, cap;
    (* shreg_extract = "no" *) reg [15:0] loads, captures;

    wire [7:0] probe_q;

    // ---------------------------------------------------------------- the two channels
    // A write is taken when the address and the data are both there and no response waits.
    // The front holds both valid until both are ready, so nothing is lost by waiting for both.
    wire wr = s_awvalid && s_wvalid && !s_bvalid;
    assign s_awready = wr;
    assign s_wready  = wr;
    assign s_bresp   = 2'b00;

    wire rd = s_arvalid && !s_rvalid;
    assign s_arready = rd;
    assign s_rresp   = 2'b00;

    // only the eight words at the bottom of the address space are registers, and only a write
    // of the whole word is one
    wire        wr_reg = wr && (s_awaddr[15:5] == 11'd0) && (s_awaddr[1:0] == 2'b00) && (s_wstrb == 4'hF);
    wire [2:0]  wr_sel = s_awaddr[4:2];
    wire        rd_reg = (s_araddr[15:5] == 11'd0) && (s_araddr[1:0] == 2'b00);
    wire [2:0]  rd_sel = s_araddr[4:2];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_bvalid <= 1'b0;
            s_rvalid <= 1'b0;
            s_rdata  <= 32'd0;
            scratch  <= 32'd0;
            count    <= 32'd0;
            stop     <= 1'b0;
            probe_d  <= 8'd0;
            probe_ce <= 1'b0;
            cap      <= 1'b0;
            loads    <= 16'd0;
            captures <= 16'd0;
        end else begin
            if (!stop) count <= count + 32'd1;
            probe_ce <= 1'b0;                            // one clock each, and only when asked
            cap      <= 1'b0;
            probe_d  <= 8'd0;                            // what was written: for the clock the probes take it in, and no longer

            if (s_bvalid && s_bready) s_bvalid <= 1'b0;
            if (wr) begin
                s_bvalid <= 1'b1;
                if (wr_reg) begin
                    case (wr_sel)
                        R_SCRATCH: scratch <= s_wdata;
                        R_STOP:    stop    <= s_wdata[0];
                        R_PROBES:  begin probe_d <= s_wdata[7:0]; probe_ce <= 1'b1; loads <= loads + 16'd1; end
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
                        R_PROBES:  s_rdata <= {24'd0, probe_q};
                        R_COUNTS:  s_rdata <= {captures, loads};
                        default:   s_rdata <= 32'd0;
                    endcase
                end
            end
        end
    end

    // ------------------------------------------------------------------- the probes
    // Eight flip-flops with one clock, one clock enable and no reset; bit k of the data
    // register goes into probe k, on the clock edge at which probe_ce is seen set: the edge
    // after the one that took the register write.
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[0])) probe0 (.Q(probe_q[0]), .C(clk), .CE(probe_ce), .D(probe_d[0]), .R(1'b0));
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[1])) probe1 (.Q(probe_q[1]), .C(clk), .CE(probe_ce), .D(probe_d[1]), .R(1'b0));
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[2])) probe2 (.Q(probe_q[2]), .C(clk), .CE(probe_ce), .D(probe_d[2]), .R(1'b0));
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[3])) probe3 (.Q(probe_q[3]), .C(clk), .CE(probe_ce), .D(probe_d[3]), .R(1'b0));
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[4])) probe4 (.Q(probe_q[4]), .C(clk), .CE(probe_ce), .D(probe_d[4]), .R(1'b0));
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[5])) probe5 (.Q(probe_q[5]), .C(clk), .CE(probe_ce), .D(probe_d[5]), .R(1'b0));
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[6])) probe6 (.Q(probe_q[6]), .C(clk), .CE(probe_ce), .D(probe_d[6]), .R(1'b0));
    (* DONT_TOUCH = "yes" *) FDRE #(.INIT(PROBES_INIT[7])) probe7 (.Q(probe_q[7]), .C(clk), .CE(probe_ce), .D(probe_d[7]), .R(1'b0));

    // ------------------------------------------------------------------ the capture
    (* DONT_TOUCH = "yes" *) CAPTUREE2 #(.ONESHOT("FALSE")) capture (.CAP(cap), .CLK(clk));
endmodule

`default_nettype wire
