// zynq-selfmap probe design bram_a — the register file, the block RAMs it stands in front of, and the machine
// that fills and checks them. docs/bram_plan.md, sections 3 and 11; the registers and the sites are listed in
// pl/bram_a/design.json.
//
// A block RAM of 36 Kb (RAMB36E1) at every one of the N_SITES sites of pl/bram_a/ramb36_sites.txt, each used through
// its port A alone as 1,024 words of 36 bits: 32 of data and the 4 the primitive calls parity. Behind eight register
// offsets, the eight of s2a, so that the prober's image — which knows a design by its offsets alone — runs this one:
//
//   0x00 ID         the fixed word "BRA1"
//   0x04 COMMAND    write: bits 5..0 a content k; bits 11..8 what to do with it —
//                       0 nothing; 1 fill every memory with k; 2 check every memory against k;
//                       3 begin the sweep: check against k over and over; 4 end the sweep at the end of its pass;
//                       5 forget that an output moved;
//                   bits 14..12 what OTHER shows; bit 15: the clock of the memories is stopped.
//                   read: bits 15..0 as last written; bit 16: the sweep is going
//   0x08 COUNT      a counter of the clock, free running
//   0x0c WORD       write: bits 9..0 an address, bits 21..16 a site — and that word of that memory is read once;
//                   read: as last written
//   0x10 DATA       read only: the 32 data bits of the word last read through WORD
//   0x14 PARITY     read only: its 4 parity bits
//   0x18 SIGNATURE  read only: of the last check, or of the last whole pass of the sweep — over every word read, in
//                   the order site 0 address 0, site 0 address 1, ...: s <- rotl(s, 5) + data + parity, from 0
//   0x1c OTHER      read only, by bits 14..12 of COMMAND: 0 the words that differed in the last check, or in the
//                   sweep since it began; 1 the passes of the sweep that are whole; 2 bit 0: an output moved while
//                   no memory was enabled, bit 1: the clock of the memories is stopped, bit 2: the 57 bits of
//                   DNA_PORT are in; 3 bits 31..0 of those 57; 4 bits 56..32 of them
//
// THE CONTENTS. Cell b of the word at address i of the memory at site s has the number n = s << 16 | i << 6 | b,
// 22 binary digits. Content 0: every cell 0. Content 1: every cell 1. Content 2 + j (j = 0..21): every cell holds
// digit j of its number. Content 24 + m (m = 0..19): the word at address i of site s is word_of(m, s, i), an
// arithmetic with carries in which no content follows from others by addition. Every memory is LOADED with content
// 24, through the primitive's INIT values. pl/bram_a/make_bram_a.py has the same arithmetic; a test holds the two alike.
//
// THE MACHINE takes one memory after the other and a word in four clock edges: 4 x 1,024 x N_SITES edges for a fill
// or a check, a fixed count whatever the memories give. WHILE IT WORKS NO TRANSFER IS TAKEN — so a read or a write
// that comes behind a command is answered when the command is done, and nothing has to be waited for by guessing.
// The sweep alone goes on behind transfers, until it is told to end; then, too, nothing is taken until its pass is
// over. EVERY TRANSFER IS ANSWERED, as in s2a: what is no register reads zero and takes a write that does nothing.
//
// A MEMORY IS ENABLED ONLY IN THE ONE CLOCK EDGE IN WHICH THE MACHINE READS OR WRITES IT. At every other edge both
// enables of every memory are low, and port B is never enabled at all. The output of a memory moves only when it is
// read (WRITE_MODE "NO_CHANGE"); the design keeps what every output last gave and says if one moved while none was
// enabled.
//
// THE ONLY CHANGEABLE MEMORY CELLS OF THE DESIGN ARE THE N_SITES BLOCK RAMS BELOW, each instantiated by name and
// placed by the constraints. There is no LUT RAM and no shift register: every array of registers is kept from
// being turned into one.

`default_nettype none

module bram_a_regs #(
    parameter [31:0] ID_WORD = 32'h4252_4131,          // "BRA1"
    parameter integer N_SITES = 60,
    parameter [56:0] SIM_DNA = 57'h0                    // simulation only: what the model of DNA_PORT gives
) (
    input  wire        clk,
    input  wire        clk_mem,                         // the same clock through a buffer that mem_stop closes
    output wire        mem_stop,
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
    localparam [2:0] R_ID = 3'd0, R_COMMAND = 3'd1, R_COUNT = 3'd2, R_WORD = 3'd3,
                     R_DATA = 3'd4, R_PARITY = 3'd5, R_SIGNATURE = 3'd6, R_OTHER = 3'd7;
    localparam [3:0] DO_FILL = 4'd1, DO_CHECK = 4'd2, DO_SWEEP = 4'd3, DO_END = 4'd4, DO_FORGET = 4'd5;
    localparam [5:0] N_CONTENTS = 6'd44, FIRST_DIGIT = 6'd2, FIRST_WORD = 6'd24;
    localparam [2:0] E_IDLE = 3'd0, E_FILL = 3'd1, E_CHECK = 3'd2, E_SWEEP = 3'd3, E_ONE = 3'd4;
    localparam [1:0] D_READ = 2'd0, D_SHIFT = 2'd1, D_DONE = 2'd2;

    // ---------------------------------------------------------------- the contents: the arithmetic of make_bram_a.py
    function [35:0] turn(input [35:0] s, input integer r);
        turn = (s << r) | (s >> (36 - r));
    endfunction
    function [35:0] round(input [35:0] s, input integer r, input integer down, input [35:0] k);
        reg [35:0] t;
        begin
            t = s + turn(s, r) + k;
            round = t ^ (t >> down);
        end
    endfunction
    function [35:0] first_half(input [5:0] m, input [5:0] site, input [9:0] index);
        reg [35:0] s;
        begin
            s = {14'd0, m, site, index} ^ 36'h9_E377_9B97;
            s = round(s, 7, 11, 36'h7_F4A7_C159);
            first_half = round(s, 13, 17, 36'hB_F584_76D1);
        end
    endfunction
    function [35:0] second_half(input [35:0] s);
        second_half = round(round(s, 19, 9, 36'h1_CE4E_5B94), 5, 15, 36'h9_4D04_9BB1);
    endfunction
    function [35:0] word_of(input [5:0] m, input [5:0] site, input [9:0] index);
        word_of = second_half(first_half(m, site, index));
    endfunction
    // digit j of the number of cell b, for the digits that lie in b: the same in every word
    function [35:0] digit_of_bit(input [2:0] j);
        integer b;
        begin
            digit_of_bit = 36'd0;
            for (b = 0; b < 36; b = b + 1) digit_of_bit[b] = (b >> j) & 1;
        end
    endfunction
    // what a memory is loaded with: INIT_yy holds the data bits of the words 8 yy to 8 yy + 7, INITP_yy the parity
    // bits of the words 64 yy to 64 yy + 63 (UG473, "Content Initialization")
    function [255:0] init_data(input integer site, input integer yy);
        integer j;
        reg [35:0] p;
        begin
            for (j = 0; j < 8; j = j + 1) begin
                p = word_of(6'd0, site, 8 * yy + j);
                init_data[32 * j +: 32] = p[31:0];
            end
        end
    endfunction
    function [255:0] init_par(input integer site, input integer yy);
        integer j;
        reg [35:0] p;
        begin
            for (j = 0; j < 64; j = j + 1) begin
                p = word_of(6'd0, site, 64 * yy + j);
                init_par[4 * j +: 4] = p[35:32];
            end
        end
    endfunction

    // ---------------------------------------------------------------- registers
    (* shreg_extract = "no" *) reg [15:0] command;
    (* shreg_extract = "no" *) reg [31:0] count;
    (* shreg_extract = "no" *) reg [5:0]  w_site;
    (* shreg_extract = "no" *) reg [9:0]  w_index;
    (* shreg_extract = "no" *) reg [35:0] one_r;
    (* shreg_extract = "no" *) reg [31:0] sig, signature, differ;
    (* shreg_extract = "no" *) reg [31:0] passes;
    (* shreg_extract = "no" *) reg        moved;
    (* shreg_extract = "no" *) reg [56:0] dna;
    (* shreg_extract = "no" *) reg [5:0]  dna_n;
    (* shreg_extract = "no" *) reg [1:0]  dna_at;
    wire        dna_out;

    // the machine
    (* shreg_extract = "no" *) reg [2:0]  eng;
    (* shreg_extract = "no" *) reg [1:0]  phase;
    (* shreg_extract = "no" *) reg [5:0]  e_site, e_k;
    (* shreg_extract = "no" *) reg [9:0]  e_index;
    (* shreg_extract = "no" *) reg        ending;
    (* shreg_extract = "no" *) reg [35:0] half_r, want, got;
    (* shreg_extract = "no" *) reg [35:0] part0, part1, part2, part3;
    (* shreg_extract = "no" *) reg [2:0]  quiet;       // edges since a memory was last enabled, up to 7
    (* shreg_extract = "no" *) reg        differs_r;

    assign mem_stop = command[15];
    wire sweeping = (eng == E_SWEEP);
    wire busy = (eng == E_FILL) || (eng == E_CHECK) || (eng == E_ONE) || (sweeping && ending);

    // ---------------------------------------------------------------- the two channels
    wire wr = s_awvalid && s_wvalid && !s_bvalid && !busy;
    assign s_awready = wr;
    assign s_wready  = wr;
    assign s_bresp   = 2'b00;

    wire rd = s_arvalid && !s_rvalid && !busy;
    assign s_arready = rd;
    assign s_rresp   = 2'b00;

    wire        wr_reg = wr && (s_awaddr[15:5] == 11'd0) && (s_awaddr[1:0] == 2'b00) && (s_wstrb == 4'hF);
    wire [2:0]  wr_sel = s_awaddr[4:2];
    wire        rd_reg = (s_araddr[15:5] == 11'd0) && (s_araddr[1:0] == 2'b00);
    wire [2:0]  rd_sel = s_araddr[4:2];

    // ---------------------------------------------------------------- the memories' side
    wire [35:0] dout [0:63];                            // what each memory gives; the numbers past N_SITES give zero
    wire [N_SITES-1:0] en;
    wire        reads_now  = (phase == 2'd0) && (eng == E_CHECK || eng == E_SWEEP || eng == E_ONE);
    wire        writes_now = (phase == 2'd3) && (eng == E_FILL);
    wire        last_word  = (e_site == N_SITES - 1) && (e_index == 10'd1023);

    // the content the machine is at: half of the arithmetic in one edge, half in the next
    wire [5:0]  e_m = e_k - FIRST_WORD;
    wire [5:0]  e_j = e_k - FIRST_DIGIT;
    reg  [35:0] content;
    always @* begin
        if (e_k == 6'd0)            content = 36'd0;
        else if (e_k == 6'd1)       content = {36{1'b1}};
        else if (e_k >= FIRST_WORD) content = second_half(half_r);
        else if (e_j < 6'd6)        content = digit_of_bit(e_j[2:0]);
        else if (e_j < 6'd16)       content = {36{e_index[e_j - 6'd6]}};
        else                        content = {36{e_site[e_j - 6'd16]}};
    end

    // an output that is not what it was: looked at only when no memory has been enabled for some edges
    reg  [35:0] held [0:63];
    reg  [63:0] unlike;
    integer h;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_bvalid  <= 1'b0;
            s_rvalid  <= 1'b0;
            s_rdata   <= 32'd0;
            command   <= 16'd0;
            count     <= 32'd0;
            w_site    <= 6'd0;
            w_index   <= 10'd0;
            one_r     <= 36'd0;
            sig       <= 32'd0;
            signature <= 32'd0;
            differ    <= 32'd0;
            passes    <= 32'd0;
            moved     <= 1'b0;
            dna       <= 57'd0;
            dna_n     <= 6'd0;
            dna_at    <= D_READ;
            eng       <= E_IDLE;
            phase     <= 2'd0;
            e_site    <= 6'd0;
            e_k       <= 6'd0;
            e_index   <= 10'd0;
            ending    <= 1'b0;
            half_r    <= 36'd0;
            want      <= 36'd0;
            got       <= 36'd0;
            part0     <= 36'd0;
            part1     <= 36'd0;
            part2     <= 36'd0;
            part3     <= 36'd0;
            quiet     <= 3'd0;
            differs_r <= 1'b0;
            unlike    <= 64'd0;
            for (h = 0; h < 64; h = h + 1) held[h] <= 36'd0;
        end else begin
            count <= count + 32'd1;

            case (dna_at)
                D_READ:  dna_at <= D_SHIFT;
                D_SHIFT: begin
                    dna   <= {dna[55:0], dna_out};
                    dna_n <= dna_n + 6'd1;
                    if (dna_n == 6'd56) dna_at <= D_DONE;
                end
                default: ;
            endcase

            // ---- what the outputs give, and whether one moved while all was quiet
            if (reads_now || writes_now) quiet <= 3'd0;
            else if (quiet != 3'd7)      quiet <= quiet + 3'd1;
            for (h = 0; h < 64; h = h + 1) begin
                unlike[h] <= (dout[h] != held[h]);
                if (quiet != 3'd7) held[h] <= dout[h];
            end
            if (quiet == 3'd7 && |unlike) moved <= 1'b1;

            // ---- the machine: a word in four edges
            part0 <= dout[{2'd0, e_site[3:0]}];
            part1 <= dout[{2'd1, e_site[3:0]}];
            part2 <= dout[{2'd2, e_site[3:0]}];
            part3 <= dout[{2'd3, e_site[3:0]}];
            if (eng != E_IDLE) begin
                phase <= phase + 2'd1;
                case (phase)
                    2'd0: half_r <= first_half(e_m, e_site, e_index);
                    2'd1: want <= content;
                    2'd2: begin
                        got <= (e_site[5:4] == 2'd0) ? part0 : (e_site[5:4] == 2'd1) ? part1 : (e_site[5:4] == 2'd2) ? part2 : part3;
                    end
                    default: begin
                        if (eng == E_ONE) begin
                            one_r <= got;
                            eng   <= E_IDLE;
                        end else begin
                            if (eng != E_FILL) begin
                                sig <= {sig[26:0], sig[31:27]} + got[31:0] + {28'd0, got[35:32]};
                                if (got != want) differ <= differ + 32'd1;
                            end
                            e_index <= e_index + 10'd1;
                            if (e_index == 10'd1023) e_site <= last_word ? 6'd0 : e_site + 6'd1;
                            if (last_word) begin
                                if (eng != E_FILL) begin
                                    signature <= {sig[26:0], sig[31:27]} + got[31:0] + {28'd0, got[35:32]};
                                    sig       <= 32'd0;
                                end
                                if (sweeping) passes <= passes + 32'd1;
                                if (!sweeping || ending) begin
                                    eng    <= E_IDLE;
                                    ending <= 1'b0;
                                end
                            end
                        end
                    end
                endcase
            end

            // ---- the bus
            if (s_bvalid && s_bready) s_bvalid <= 1'b0;
            if (wr) begin
                s_bvalid <= 1'b1;
                if (wr_reg) begin
                    case (wr_sel)
                        R_COMMAND: begin
                            command <= {(eng == E_IDLE) ? s_wdata[15] : command[15], s_wdata[14:0]};   // the clock is not stopped under the machine
                            if (s_wdata[11:8] == DO_FORGET) moved <= 1'b0;
                            if (s_wdata[11:8] == DO_END && sweeping) ending <= 1'b1;
                            if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS
                                    && (s_wdata[11:8] == DO_FILL || s_wdata[11:8] == DO_CHECK || s_wdata[11:8] == DO_SWEEP)) begin
                                eng     <= (s_wdata[11:8] == DO_FILL) ? E_FILL : (s_wdata[11:8] == DO_CHECK) ? E_CHECK : E_SWEEP;
                                e_k     <= s_wdata[5:0];
                                e_site  <= 6'd0;
                                e_index <= 10'd0;
                                phase   <= 2'd0;
                                ending  <= 1'b0;
                                if (s_wdata[11:8] != DO_FILL) begin
                                    sig    <= 32'd0;
                                    differ <= 32'd0;
                                end
                                if (s_wdata[11:8] == DO_SWEEP) passes <= 32'd0;
                            end
                        end
                        R_WORD: begin
                            w_site  <= s_wdata[21:16];
                            w_index <= s_wdata[9:0];
                            if (eng == E_IDLE && !command[15] && s_wdata[21:16] < N_SITES) begin
                                eng     <= E_ONE;
                                e_site  <= s_wdata[21:16];
                                e_index <= s_wdata[9:0];
                                phase   <= 2'd0;
                            end
                        end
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
                        R_ID:        s_rdata <= ID_WORD;
                        R_COMMAND:   s_rdata <= {15'd0, sweeping, command};
                        R_COUNT:     s_rdata <= count;
                        R_WORD:      s_rdata <= {10'd0, w_site, 6'd0, w_index};
                        R_DATA:      s_rdata <= one_r[31:0];
                        R_PARITY:    s_rdata <= {28'd0, one_r[35:32]};
                        R_SIGNATURE: s_rdata <= signature;
                        default: begin
                            case (command[14:12])
                                3'd0:    s_rdata <= differ;
                                3'd1:    s_rdata <= passes;
                                3'd2:    s_rdata <= {29'd0, dna_at == D_DONE, command[15], moved};
                                3'd3:    s_rdata <= dna[31:0];
                                3'd4:    s_rdata <= {7'd0, dna[56:32]};
                                default: s_rdata <= 32'd0;
                            endcase
                        end
                    endcase
                end
            end
        end
    end

    (* DONT_TOUCH = "yes" *) DNA_PORT #(.SIM_DNA_VALUE(SIM_DNA)) dna_port (
        .DOUT(dna_out), .CLK(clk), .DIN(1'b0), .READ(dna_at == D_READ), .SHIFT(dna_at == D_SHIFT));

    // ------------------------------------------------------------------ the block RAMs
    // Port A alone: 1,024 words of 36 bits at ADDRARDADDR[14:5]; A15 is for a cascade and is held high (UG473).
    // Port B is never enabled. No output register, no reset of the latches.
    genvar s;
    generate
        for (s = 0; s < 64; s = s + 1) begin : at
            if (s < N_SITES) begin : there
                wire [31:0] d;
                wire [3:0]  p;
                assign en[s]   = (e_site == s) && (reads_now || writes_now);
                assign dout[s] = {p, d};
                (* DONT_TOUCH = "yes" *) RAMB36E1 #(
                    .RAM_MODE("TDP"), .READ_WIDTH_A(36), .WRITE_WIDTH_A(36), .READ_WIDTH_B(0), .WRITE_WIDTH_B(0),
                    .DOA_REG(0), .DOB_REG(0), .WRITE_MODE_A("NO_CHANGE"), .WRITE_MODE_B("NO_CHANGE"),
                    .INIT_A(36'h0), .INIT_B(36'h0), .SRVAL_A(36'h0), .SRVAL_B(36'h0),
                    .RAM_EXTENSION_A("NONE"), .RAM_EXTENSION_B("NONE"), .EN_ECC_READ("FALSE"), .EN_ECC_WRITE("FALSE"),
                    .RDADDR_COLLISION_HWCONFIG("DELAYED_WRITE"), .SIM_COLLISION_CHECK("ALL"), .SIM_DEVICE("7SERIES"),
                .INITP_00(init_par(s, 0)),  .INITP_01(init_par(s, 1)),  .INITP_02(init_par(s, 2)),  .INITP_03(init_par(s, 3)),
                .INITP_04(init_par(s, 4)),  .INITP_05(init_par(s, 5)),  .INITP_06(init_par(s, 6)),  .INITP_07(init_par(s, 7)),
                .INITP_08(init_par(s, 8)),  .INITP_09(init_par(s, 9)),  .INITP_0A(init_par(s, 10)),  .INITP_0B(init_par(s, 11)),
                .INITP_0C(init_par(s, 12)),  .INITP_0D(init_par(s, 13)),  .INITP_0E(init_par(s, 14)),  .INITP_0F(init_par(s, 15)),
                .INIT_00(init_data(s, 0)),  .INIT_01(init_data(s, 1)),  .INIT_02(init_data(s, 2)),  .INIT_03(init_data(s, 3)),
                .INIT_04(init_data(s, 4)),  .INIT_05(init_data(s, 5)),  .INIT_06(init_data(s, 6)),  .INIT_07(init_data(s, 7)),
                .INIT_08(init_data(s, 8)),  .INIT_09(init_data(s, 9)),  .INIT_0A(init_data(s, 10)),  .INIT_0B(init_data(s, 11)),
                .INIT_0C(init_data(s, 12)),  .INIT_0D(init_data(s, 13)),  .INIT_0E(init_data(s, 14)),  .INIT_0F(init_data(s, 15)),
                .INIT_10(init_data(s, 16)),  .INIT_11(init_data(s, 17)),  .INIT_12(init_data(s, 18)),  .INIT_13(init_data(s, 19)),
                .INIT_14(init_data(s, 20)),  .INIT_15(init_data(s, 21)),  .INIT_16(init_data(s, 22)),  .INIT_17(init_data(s, 23)),
                .INIT_18(init_data(s, 24)),  .INIT_19(init_data(s, 25)),  .INIT_1A(init_data(s, 26)),  .INIT_1B(init_data(s, 27)),
                .INIT_1C(init_data(s, 28)),  .INIT_1D(init_data(s, 29)),  .INIT_1E(init_data(s, 30)),  .INIT_1F(init_data(s, 31)),
                .INIT_20(init_data(s, 32)),  .INIT_21(init_data(s, 33)),  .INIT_22(init_data(s, 34)),  .INIT_23(init_data(s, 35)),
                .INIT_24(init_data(s, 36)),  .INIT_25(init_data(s, 37)),  .INIT_26(init_data(s, 38)),  .INIT_27(init_data(s, 39)),
                .INIT_28(init_data(s, 40)),  .INIT_29(init_data(s, 41)),  .INIT_2A(init_data(s, 42)),  .INIT_2B(init_data(s, 43)),
                .INIT_2C(init_data(s, 44)),  .INIT_2D(init_data(s, 45)),  .INIT_2E(init_data(s, 46)),  .INIT_2F(init_data(s, 47)),
                .INIT_30(init_data(s, 48)),  .INIT_31(init_data(s, 49)),  .INIT_32(init_data(s, 50)),  .INIT_33(init_data(s, 51)),
                .INIT_34(init_data(s, 52)),  .INIT_35(init_data(s, 53)),  .INIT_36(init_data(s, 54)),  .INIT_37(init_data(s, 55)),
                .INIT_38(init_data(s, 56)),  .INIT_39(init_data(s, 57)),  .INIT_3A(init_data(s, 58)),  .INIT_3B(init_data(s, 59)),
                .INIT_3C(init_data(s, 60)),  .INIT_3D(init_data(s, 61)),  .INIT_3E(init_data(s, 62)),  .INIT_3F(init_data(s, 63)),
                .INIT_40(init_data(s, 64)),  .INIT_41(init_data(s, 65)),  .INIT_42(init_data(s, 66)),  .INIT_43(init_data(s, 67)),
                .INIT_44(init_data(s, 68)),  .INIT_45(init_data(s, 69)),  .INIT_46(init_data(s, 70)),  .INIT_47(init_data(s, 71)),
                .INIT_48(init_data(s, 72)),  .INIT_49(init_data(s, 73)),  .INIT_4A(init_data(s, 74)),  .INIT_4B(init_data(s, 75)),
                .INIT_4C(init_data(s, 76)),  .INIT_4D(init_data(s, 77)),  .INIT_4E(init_data(s, 78)),  .INIT_4F(init_data(s, 79)),
                .INIT_50(init_data(s, 80)),  .INIT_51(init_data(s, 81)),  .INIT_52(init_data(s, 82)),  .INIT_53(init_data(s, 83)),
                .INIT_54(init_data(s, 84)),  .INIT_55(init_data(s, 85)),  .INIT_56(init_data(s, 86)),  .INIT_57(init_data(s, 87)),
                .INIT_58(init_data(s, 88)),  .INIT_59(init_data(s, 89)),  .INIT_5A(init_data(s, 90)),  .INIT_5B(init_data(s, 91)),
                .INIT_5C(init_data(s, 92)),  .INIT_5D(init_data(s, 93)),  .INIT_5E(init_data(s, 94)),  .INIT_5F(init_data(s, 95)),
                .INIT_60(init_data(s, 96)),  .INIT_61(init_data(s, 97)),  .INIT_62(init_data(s, 98)),  .INIT_63(init_data(s, 99)),
                .INIT_64(init_data(s, 100)),  .INIT_65(init_data(s, 101)),  .INIT_66(init_data(s, 102)),  .INIT_67(init_data(s, 103)),
                .INIT_68(init_data(s, 104)),  .INIT_69(init_data(s, 105)),  .INIT_6A(init_data(s, 106)),  .INIT_6B(init_data(s, 107)),
                .INIT_6C(init_data(s, 108)),  .INIT_6D(init_data(s, 109)),  .INIT_6E(init_data(s, 110)),  .INIT_6F(init_data(s, 111)),
                .INIT_70(init_data(s, 112)),  .INIT_71(init_data(s, 113)),  .INIT_72(init_data(s, 114)),  .INIT_73(init_data(s, 115)),
                .INIT_74(init_data(s, 116)),  .INIT_75(init_data(s, 117)),  .INIT_76(init_data(s, 118)),  .INIT_77(init_data(s, 119)),
                .INIT_78(init_data(s, 120)),  .INIT_79(init_data(s, 121)),  .INIT_7A(init_data(s, 122)),  .INIT_7B(init_data(s, 123)),
                .INIT_7C(init_data(s, 124)),  .INIT_7D(init_data(s, 125)),  .INIT_7E(init_data(s, 126)),  .INIT_7F(init_data(s, 127)),
                    .RSTREG_PRIORITY_A("RSTREG"), .RSTREG_PRIORITY_B("RSTREG")
                ) ram (
                    .CLKARDCLK(clk_mem), .ENARDEN(en[s]), .REGCEAREGCE(1'b0), .RSTRAMARSTRAM(1'b0), .RSTREGARSTREG(1'b0),
                    .ADDRARDADDR({1'b1, e_index, 5'b11111}), .WEA({4{writes_now}}),
                    .DIADI(want[31:0]), .DIPADIP(want[35:32]), .DOADO(d), .DOPADOP(p),
                    .CLKBWRCLK(clk_mem), .ENBWREN(1'b0), .REGCEB(1'b0), .RSTRAMB(1'b0), .RSTREGB(1'b0),
                    .ADDRBWRADDR(16'hFFFF), .WEBWE(8'h00), .DIBDI(32'h0), .DIPBDIP(4'h0), .DOBDO(), .DOPBDOP(),
                    .CASCADEINA(1'b0), .CASCADEINB(1'b0), .CASCADEOUTA(), .CASCADEOUTB(),
                    .INJECTDBITERR(1'b0), .INJECTSBITERR(1'b0), .DBITERR(), .SBITERR(), .ECCPARITY(), .RDADDRECC());
            end else begin : none
                assign dout[s] = 36'd0;
            end
        end
    endgenerate
endmodule

`default_nettype wire
