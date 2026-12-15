// zynq-selfmap probe design s5a — the register file, and the LUTs it reads.
// docs/s5_plan.md, sections 4 and 11; the registers and the sites are listed in pl/s5a/design.json.
//
// N_SITES sites of four LUT6 each, all with the same six inputs — the address register — behind eight
// registers at the offsets of s2a and s2b, so that the prober's image runs this design too:
//
//   0x00 ID        the fixed word "S5A1"
//   0x04 WORD      bits 3..0: which 32 LUTs a read of LUT_DATA answers for
//   0x08 COUNT     a counter of the clock, free running
//   0x0c LUT_ADDR  the address of every LUT, six bits; bit i is the input I<i>
//   0x10 LUT_DATA  read only: the outputs of LUTs 32 x WORD + 31 .. 32 x WORD at that address
//   0x14 —         no register: reads zero
//   0x18 CHECK     read only, over all the LUTs at that address: bit 0: one gives a one; bit 1:
//                  every one does; bit 2: the parity of their outputs
//   0x1c —         no register: reads zero
//
// So the design reads out every cell of every LUT, and cannot change one: what a LUT holds comes with
// the bitstream, or through the configuration port.
//
// What a read of LUT_DATA gives is taken at every clock edge and kept one edge, CHECK two: the address
// must have stood for three edges before the read, which it has behind any master that takes a transfer
// at a time (the bench reads right after the write).
//
// EVERY TRANSFER IS ANSWERED, as in s2a. THE DESIGN HAS NO MEMORY: no LUT RAM, no shift register, no
// array of registers.
//
// What the LUTs hold here is the member w16 (pl/s5a/make_s5a.py): LUT number l has init_of(512 x 16 + l).
// The build script routes the design with it and then changes the contents for the other members.

`default_nettype none

module s5a_regs #(
    parameter [31:0] ID_WORD = 32'h5335_4131,          // "S5A1"
    parameter integer N_SITES = 128,                    // a multiple of eight: LUT_DATA has whole words
    parameter integer FIRST = 8192                      // 512 x 16: the number of the word of LUT 0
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
    localparam integer N_WORDS = N_SITES / 8;
    localparam [2:0] R_ID = 3'd0, R_WORD = 3'd1, R_COUNT = 3'd2, R_LUT_ADDR = 3'd3,
                     R_LUT_DATA = 3'd4, R_NONE = 3'd5, R_CHECK = 3'd6, R_NONE2 = 3'd7;

    // the word of number n: the same arithmetic as pl/s5a/make_s5a.py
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

    (* shreg_extract = "no" *) reg [3:0]  word;
    (* shreg_extract = "no" *) reg [31:0] count;
    (* shreg_extract = "no" *) reg [5:0]  lut_addr;
    (* shreg_extract = "no" *) reg [31:0] data_r;
    (* shreg_extract = "no" *) reg [N_WORDS-1:0] any_r, all_r, par_r;
    (* shreg_extract = "no" *) reg [2:0]  check_r;

    wire [4*N_SITES-1:0] o;                             // the output of LUT number l

    // ---------------------------------------------------------------- the two channels
    wire wr = s_awvalid && s_wvalid && !s_bvalid;
    assign s_awready = wr;
    assign s_wready  = wr;
    assign s_bresp   = 2'b00;

    wire rd = s_arvalid && !s_rvalid;
    assign s_arready = rd;
    assign s_rresp   = 2'b00;

    wire        wr_reg = wr && (s_awaddr[15:5] == 11'd0) && (s_awaddr[1:0] == 2'b00) && (s_wstrb == 4'hF);
    wire [2:0]  wr_sel = s_awaddr[4:2];
    wire        rd_reg = (s_araddr[15:5] == 11'd0) && (s_araddr[1:0] == 2'b00);
    wire [2:0]  rd_sel = s_araddr[4:2];

    integer i;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_bvalid <= 1'b0;
            s_rvalid <= 1'b0;
            s_rdata  <= 32'd0;
            word     <= 4'd0;
            count    <= 32'd0;
            lut_addr <= 6'd0;
            data_r   <= 32'd0;
            any_r    <= {N_WORDS{1'b0}};
            all_r    <= {N_WORDS{1'b0}};
            par_r    <= {N_WORDS{1'b0}};
            check_r  <= 3'd0;
        end else begin
            count  <= count + 32'd1;
            data_r <= o[{word, 5'd0} +: 32];
            for (i = 0; i < N_WORDS; i = i + 1) begin
                any_r[i] <= |o[32*i +: 32];
                all_r[i] <= &o[32*i +: 32];
                par_r[i] <= ^o[32*i +: 32];
            end
            check_r <= {^par_r, &all_r, |any_r};

            if (s_bvalid && s_bready) s_bvalid <= 1'b0;
            if (wr) begin
                s_bvalid <= 1'b1;
                if (wr_reg) begin
                    case (wr_sel)
                        R_WORD:     word     <= s_wdata[3:0];
                        R_LUT_ADDR: lut_addr <= s_wdata[5:0];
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
                        R_WORD:     s_rdata <= {28'd0, word};
                        R_COUNT:    s_rdata <= count;
                        R_LUT_ADDR: s_rdata <= {26'd0, lut_addr};
                        R_LUT_DATA: s_rdata <= data_r;
                        R_CHECK:    s_rdata <= {29'd0, check_r};
                        default:    s_rdata <= 32'd0;
                    endcase
                end
            end
        end
    end

    // ------------------------------------------------------------------ the LUTs
    genvar s;
    generate
        for (s = 0; s < N_SITES; s = s + 1) begin : at
            (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(init_of(FIRST + 4 * s + 0))) lut0 (.O(o[4*s+0]),
                .I0(lut_addr[0]), .I1(lut_addr[1]), .I2(lut_addr[2]), .I3(lut_addr[3]), .I4(lut_addr[4]), .I5(lut_addr[5]));
            (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(init_of(FIRST + 4 * s + 1))) lut1 (.O(o[4*s+1]),
                .I0(lut_addr[0]), .I1(lut_addr[1]), .I2(lut_addr[2]), .I3(lut_addr[3]), .I4(lut_addr[4]), .I5(lut_addr[5]));
            (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(init_of(FIRST + 4 * s + 2))) lut2 (.O(o[4*s+2]),
                .I0(lut_addr[0]), .I1(lut_addr[1]), .I2(lut_addr[2]), .I3(lut_addr[3]), .I4(lut_addr[4]), .I5(lut_addr[5]));
            (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(init_of(FIRST + 4 * s + 3))) lut3 (.O(o[4*s+3]),
                .I0(lut_addr[0]), .I1(lut_addr[1]), .I2(lut_addr[2]), .I3(lut_addr[3]), .I4(lut_addr[4]), .I5(lut_addr[5]));
        end
    endgenerate
endmodule

`default_nettype wire
