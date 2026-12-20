// zynq-selfmap probe design s5b — the register file, in front of the LUTs it reads.
// docs/s5_plan.md, section 21; the registers and the sites are listed in pl/s5b/design.json.
//
// 64 LUT6 (s5b_luts.v), each input on a bit of the address register or on another of the LUTs, behind
// eight registers at the offsets of the designs before, so that the prober's image runs this design too:
//
//   0x00 ID        the fixed word "S5B1"
//   0x04 WORD      bit 0: which 32 LUTs a read of LUT_DATA answers for
//   0x08 COUNT     a counter of the clock, free running
//   0x0c LUT_ADDR  six bits: what the inputs of the LUTs hang on, where they hang on no LUT
//   0x10 LUT_DATA  read only: the outputs of LUTs 32 x WORD + 31 .. 32 x WORD
//   0x14 ONE       bits 5..0, written: the number of a LUT; read: that number, and in bit 31 what that
//                  LUT gives — one LUT alone, so that what it must read can be said without the nets
//   0x18 DNA_LOW   read only: bits 31..0 of the 57 bits DNA_PORT gave
//   0x1c DNA_HIGH  read only: bits 24..0 are bits 56..32 of the 57; bit 31: all 57 are in
//
// The design reads what every LUT gives, and cannot change what one holds: that comes with the
// bitstream, or through the configuration port.
//
// What a read of LUT_DATA or of ONE gives is taken at every clock edge and kept one edge. A LUT may be
// fed through several others, across the device, and that way is longer than one period of the clock
// the design is constrained to. So the design itself waits: after a write that a register takes, no
// read is answered before four edges have gone by, and what is then read was taken three periods or
// more after the write. The constraints give the way from the address through the LUTs two periods
// (s5b.xdc). A read is still answered, a few edges later.
//
// DNA_PORT: READ for the edges before the first shift, then 57 edges of SHIFT, the output taken at
// each; the first bit out is kept highest. It is done once after the design is loaded or reset, 58
// edges in all, and then stands.
//
// EVERY TRANSFER IS ANSWERED, as in s2a. THE DESIGN HAS NO MEMORY: no LUT RAM, no shift register, no
// array of registers.

`default_nettype none

module s5b_regs #(
    parameter [31:0] ID_WORD = 32'h5335_4231,          // "S5B1"
    parameter [56:0] SIM_DNA = 57'h0                    // simulation only: what the model of DNA_PORT gives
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
    localparam [2:0] R_ID = 3'd0, R_WORD = 3'd1, R_COUNT = 3'd2, R_LUT_ADDR = 3'd3,
                     R_LUT_DATA = 3'd4, R_ONE = 3'd5, R_DNA_LOW = 3'd6, R_DNA_HIGH = 3'd7;
    localparam [1:0] D_READ = 2'd0, D_SHIFT = 2'd1, D_DONE = 2'd2;

    (* shreg_extract = "no" *) reg        word;
    (* shreg_extract = "no" *) reg [31:0] count;
    (* shreg_extract = "no" *) reg [5:0]  lut_addr;
    (* shreg_extract = "no" *) reg [5:0]  one;
    (* shreg_extract = "no" *) reg [31:0] data_r;
    (* shreg_extract = "no" *) reg        one_r;
    (* shreg_extract = "no" *) reg [56:0] dna;
    (* shreg_extract = "no" *) reg [5:0]  dna_n;
    (* shreg_extract = "no" *) reg [1:0]  dna_at;
    (* shreg_extract = "no" *) reg [2:0]  settle;      // edges still to wait before a read is answered

    wire [63:0] o;                                      // the output of LUT number l
    wire        dna_out;

    // ---------------------------------------------------------------- the two channels
    wire wr = s_awvalid && s_wvalid && !s_bvalid;
    assign s_awready = wr;
    assign s_wready  = wr;
    assign s_bresp   = 2'b00;

    wire rd = s_arvalid && !s_rvalid && (settle == 3'd0);
    assign s_arready = rd;
    assign s_rresp   = 2'b00;

    wire        wr_reg = wr && (s_awaddr[15:5] == 11'd0) && (s_awaddr[1:0] == 2'b00) && (s_wstrb == 4'hF);
    wire [2:0]  wr_sel = s_awaddr[4:2];
    wire        rd_reg = (s_araddr[15:5] == 11'd0) && (s_araddr[1:0] == 2'b00);
    wire [2:0]  rd_sel = s_araddr[4:2];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_bvalid <= 1'b0;
            s_rvalid <= 1'b0;
            s_rdata  <= 32'd0;
            word     <= 1'b0;
            count    <= 32'd0;
            lut_addr <= 6'd0;
            one      <= 6'd0;
            data_r   <= 32'd0;
            one_r    <= 1'b0;
            dna      <= 57'd0;
            dna_n    <= 6'd0;
            dna_at   <= D_READ;
            settle   <= 3'd0;
        end else begin
            count  <= count + 32'd1;
            if (settle != 3'd0) settle <= settle - 3'd1;
            data_r <= o[{word, 5'd0} +: 32];
            one_r  <= o[one];

            case (dna_at)
                D_READ:  dna_at <= D_SHIFT;
                D_SHIFT: begin
                    dna   <= {dna[55:0], dna_out};
                    dna_n <= dna_n + 6'd1;
                    if (dna_n == 6'd56) dna_at <= D_DONE;
                end
                default: ;
            endcase

            if (s_bvalid && s_bready) s_bvalid <= 1'b0;
            if (wr) begin
                s_bvalid <= 1'b1;
                if (wr_reg) begin
                    settle <= 3'd4;
                    case (wr_sel)
                        R_WORD:     word     <= s_wdata[0];
                        R_LUT_ADDR: lut_addr <= s_wdata[5:0];
                        R_ONE:      one      <= s_wdata[5:0];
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
                        R_ID:       s_rdata <= ID_WORD;
                        R_WORD:     s_rdata <= {31'd0, word};
                        R_COUNT:    s_rdata <= count;
                        R_LUT_ADDR: s_rdata <= {26'd0, lut_addr};
                        R_LUT_DATA: s_rdata <= data_r;
                        R_ONE:      s_rdata <= {one_r, 25'd0, one};
                        R_DNA_LOW:  s_rdata <= dna[31:0];
                        R_DNA_HIGH: s_rdata <= {dna_at == D_DONE, 6'd0, dna[56:32]};
                        default:    s_rdata <= 32'd0;
                    endcase
                end
            end
        end
    end

    // ------------------------------------------------------------------ the LUTs, and the die's number
    s5b_luts luts (.a(lut_addr), .o(o));

    (* DONT_TOUCH = "yes" *) DNA_PORT #(.SIM_DNA_VALUE(SIM_DNA)) dna_port (
        .DOUT(dna_out), .CLK(clk), .DIN(1'b0), .READ(dna_at == D_READ), .SHIFT(dna_at == D_SHIFT));
endmodule

`default_nettype wire
