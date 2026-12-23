// zynq-selfmap probe design bram_b — the register file, the block RAMs it stands in front of, and the machine
// that fills and checks them. docs/bram_plan.md, sections 23 and 24; the registers and the sites are listed in
// pl/bram_b/design.json.
//
// bram_a with every site of 36 Kb cut in two: a block RAM of 18 Kb (RAMB18E1) at every one of the N_HALVES sites of
// pl/bram_b/ramb18_sites.txt. PORT A of each is 1,024 words of 18 bits — 16 of data and the 2 the primitive calls
// parity — and is the port the machine fills, checks and sweeps through. PORT B is read only and of another width:
// 1, 2, 4 or 9 bits, by the half's number modulo 4. Behind the eight register offsets of s2a and of bram_a, so that
// the prober's image — which knows a design by its offsets alone — runs this one:
//
//   0x00 ID         the fixed word "BRB1"
//   0x04 COMMAND    write: bits 5..0 a content k, or which word OTHER shows; bits 7..6 which word of a log entry;
//                   bits 11..8 what to do —
//                       0 nothing; 1 fill every memory with k; 2 check every memory against k through port A;
//                       3 begin the sweep: check against k through port A over and over; 4 end the sweep at the end
//                       of its pass; 5 forget what moved: the record and the log are emptied; 6 check every memory
//                       against k through port B; 7 write the word in DATA and PARITY to the word WORD names;
//                   bits 14..12 what OTHER shows; bit 15: the clock of the memories is stopped.
//                   read: bits 15..0 as last written; bit 16: the sweep is going
//   0x08 COUNT      a counter of the clock, free running
//   0x0c WORD       write: bits 9..0 an address, bits 22..16 a half — and that word of that memory is read once,
//                   through port A; with bit 31, through port B: the word of port B that holds bit (bits 15..12) of
//                   the data of that word of port A. read: as last written
//   0x10 DATA       read: the data bits of the word last read through WORD — 16 of port A, or as many as port B has;
//                   write: bits 15..0, the data bits of the word command 7 writes
//   0x14 PARITY     read: its parity bits — 2 of port A; 1 of port B at 9 bits, none at the other widths;
//                   write: bits 1..0, the parity bits of the word command 7 writes
//   0x18 SIGNATURE  read only: of the last check, or of the last whole pass of the sweep — over every word read, in
//                   the order half 0 address 0, half 0 address 1, ...: s <- rotl(s, 5) + data + parity, from 0;
//                   through port B the words of port B in their order, the parity bit of a word of 9 as its bit 8
//   0x1c OTHER      read only, by bits 14..12 of COMMAND: 0 the words that differed in the last check, or in the
//                   sweep since it began; 1 the passes of the sweep that are whole; 2 bit 0: an output moved while
//                   no memory was enabled, bit 1: the clock of the memories is stopped, bit 2: the 57 bits of
//                   DNA_PORT are in; 3 bits 31..0 of those 57; 4 bits 56..32 of them;
//                   5 the record, by bits 5..0 of COMMAND: 0 how many events there were; 1 to 4 a bit for each
//                   half whose output of port A moved (halves 0 to 31, 32 to 63, ...); 5 to 8 the same of port B;
//                   9 how many entries the log holds;
//                   6 the log: entry (bits 5..0 of COMMAND), word (bits 7..6): 0 COUNT at the event; 1 bit 31 the
//                   kind (0 an output moved, 1 the sweep found a word unlike), bit 30 port B moved, bit 29 port A
//                   moved, bits 16..10 the half, bits 9..0 the address the sweep asked; 2 bits 17..0 what port A
//                   then showed (kind 0) or the word the sweep got (kind 1), bits 26..18 what port B then showed.
//                   An entry the log does not hold reads zero.
//
// THE CONTENTS. Cell b of the word at address i of half h has the number n = h << 15 | i << 5 | b, 22 binary digits.
// Content 0: every cell 0. Content 1: every cell 1. Content 2 + j (j = 0..21): every cell holds digit j of its
// number. Content 24 + m (m = 0..19): the word at address i of half h is word_of(m, h, i), the arithmetic of bram_a
// on 36 bits, folded to 18. Every memory is LOADED with content 24, through the primitive's INIT values.
// pl/bram_b/make_bram_b.py has the same arithmetic; a test holds the two alike.
//
// PORT B. Its address is the address of port A and four bits more: the word of port B at (i, t) holds bit t of
// the data of word i of port A as its bit 0 at width 1; bits 2 (t / 2) and up at width 2; bits 4 (t / 4) and up at
// width 4; bits 8 (t / 8) and up at width 9, with parity bit t / 8 as its parity bit (UG473, the table of port
// aspect ratios). The low bits of t that a width does not use are held high. A check through port B reads every
// word of port B once: 16, 8, 4 or 2 for each word of port A.
//
// THE MACHINE takes one memory after the other and a word in four clock edges, as in bram_a. WHILE IT WORKS NO
// TRANSFER IS TAKEN. The sweep alone goes on behind transfers, until it is told to end. EVERY TRANSFER IS ANSWERED:
// what is no register reads zero and takes a write that does nothing.
//
// A MEMORY IS ENABLED ONLY IN THE ONE CLOCK EDGE IN WHICH THE MACHINE READS OR WRITES IT, one port of one memory.
// The output of a memory moves only when it is read (WRITE_MODE "NO_CHANGE"). THE RECORD: the design keeps what
// every output of both ports last gave, and looks at the halves in turn, one an edge; where an output is not what it
// was and no memory has been enabled for seven edges, it sets the half's bit, counts an event, and writes the first
// 64 into the log with what the outputs then show. In the sweep an event is a word found unlike.
//
// THE ONLY CHANGEABLE MEMORY CELLS OF THE DESIGN ARE THE N_HALVES BLOCK RAMS BELOW, each instantiated by name and
// placed by the constraints. There is no LUT RAM and no shift register: every array of registers — the log among
// them — is kept from being turned into one.

`default_nettype none

module bram_b_regs #(
    parameter [31:0] ID_WORD = 32'h4252_4231,          // "BRB1"
    parameter integer N_HALVES = 120,
    parameter [9:0] LAST_ADDRESS = 10'd1023,            // simulation only: the bench lets a pass end at an earlier address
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
    localparam [3:0] DO_FILL = 4'd1, DO_CHECK = 4'd2, DO_SWEEP = 4'd3, DO_END = 4'd4, DO_FORGET = 4'd5, DO_CHECK_B = 4'd6, DO_PUT = 4'd7;
    localparam [5:0] N_CONTENTS = 6'd44, FIRST_DIGIT = 6'd2, FIRST_WORD = 6'd24;
    localparam [3:0] E_IDLE = 4'd0, E_FILL = 4'd1, E_CHECK = 4'd2, E_SWEEP = 4'd3, E_ONE = 4'd4, E_CHECK_B = 4'd5, E_ONE_B = 4'd6, E_PUT = 4'd7;
    localparam [1:0] D_READ = 2'd0, D_SHIFT = 2'd1, D_DONE = 2'd2;
    localparam integer LOG = 64;

    // ---------------------------------------------------------------- the contents: the arithmetic of make_bram_b.py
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
    function [35:0] first_half(input [5:0] m, input [6:0] half, input [9:0] index);
        reg [35:0] s;
        begin
            s = {13'd0, m, half, index} ^ 36'h9_E377_9B97;
            s = round(s, 7, 11, 36'h7_F4A7_C159);
            first_half = round(s, 13, 17, 36'hB_F584_76D1);
        end
    endfunction
    function [17:0] second_half(input [35:0] s);
        reg [35:0] t;
        begin
            t = round(round(s, 19, 9, 36'h1_CE4E_5B94), 5, 15, 36'h9_4D04_9BB1);
            second_half = t[17:0] ^ t[35:18];
        end
    endfunction
    function [17:0] word_of(input [5:0] m, input [6:0] half, input [9:0] index);
        word_of = second_half(first_half(m, half, index));
    endfunction
    // digit j of the number of cell b, for the digits that lie in b: the same in every word
    function [17:0] digit_of_bit(input [2:0] j);
        integer b;
        begin
            digit_of_bit = 18'd0;
            for (b = 0; b < 18; b = b + 1) digit_of_bit[b] = (b >> j) & 1;
        end
    endfunction
    // what a memory is loaded with: INIT_yy holds the data bits of the words 16 yy to 16 yy + 15, INITP_yy the parity
    // bits of the words 128 yy to 128 yy + 127 (UG473, "Content Initialization")
    function [255:0] init_data(input integer half, input integer yy);
        integer j;
        reg [17:0] p;
        begin
            for (j = 0; j < 16; j = j + 1) begin
                p = word_of(6'd0, half, 16 * yy + j);
                init_data[16 * j +: 16] = p[15:0];
            end
        end
    endfunction
    function [255:0] init_par(input integer half, input integer yy);
        integer j;
        reg [17:0] p;
        begin
            for (j = 0; j < 128; j = j + 1) begin
                p = word_of(6'd0, half, 128 * yy + j);
                init_par[2 * j +: 2] = p[17:16];
            end
        end
    endfunction

    // ---------------------------------------------------------------- registers
    (* shreg_extract = "no" *) reg [15:0] command;
    (* shreg_extract = "no" *) reg [31:0] count;
    (* shreg_extract = "no" *) reg [6:0]  w_half;
    (* shreg_extract = "no" *) reg [9:0]  w_index;
    (* shreg_extract = "no" *) reg [3:0]  w_sub;
    (* shreg_extract = "no" *) reg        w_b;
    (* shreg_extract = "no" *) reg [17:0] one_r, put;
    (* shreg_extract = "no" *) reg [31:0] sig, signature, differ;
    (* shreg_extract = "no" *) reg [31:0] passes;
    (* shreg_extract = "no" *) reg        moved;
    (* shreg_extract = "no" *) reg [56:0] dna;
    (* shreg_extract = "no" *) reg [5:0]  dna_n;
    (* shreg_extract = "no" *) reg [1:0]  dna_at;
    wire        dna_out;

    // the machine
    (* shreg_extract = "no" *) reg [3:0]  eng;
    (* shreg_extract = "no" *) reg [1:0]  phase;
    (* shreg_extract = "no" *) reg [6:0]  e_half;
    (* shreg_extract = "no" *) reg [127:0] at_half;    // one bit for each memory: the one the machine is at, as e_half says it
    (* shreg_extract = "no" *) reg [5:0]  e_k;
    (* shreg_extract = "no" *) reg [9:0]  e_index;
    (* shreg_extract = "no" *) reg [3:0]  e_sub;
    (* shreg_extract = "no" *) reg        ending;
    (* shreg_extract = "no" *) reg [35:0] half_r;
    (* shreg_extract = "no" *) reg [17:0] want, got;
    (* shreg_extract = "no" *) reg [2:0]  quiet;       // edges since a memory was last enabled, up to 7

    assign mem_stop = command[15];
    wire sweeping = (eng == E_SWEEP);
    wire busy = (eng != E_IDLE && !sweeping) || (sweeping && ending);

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
    wire [17:0] dout_a [0:127];                         // what port A of each memory gives; the numbers past N_HALVES give zero
    wire [8:0]  dout_b [0:127];                         // and port B: its data bits, and at 9 bits its parity bit as bit 8
    wire [N_HALVES-1:0] en_a, en_b;
    wire        through_b  = (eng == E_CHECK_B || eng == E_ONE_B);
    wire        reads_now  = (phase == 2'd0) && (eng == E_CHECK || eng == E_SWEEP || eng == E_ONE);
    wire        reads_b_now = (phase == 2'd0) && through_b;
    wire        writes_now = (phase == 2'd3) && (eng == E_FILL || eng == E_PUT);
    wire        last_address = (e_index == LAST_ADDRESS);
    wire        last_word  = (e_half == N_HALVES - 1) && last_address;
    wire [17:0] goes_in    = (eng == E_PUT) ? put : want;

    // port B: how far the address goes on from one word to the next, by the width, and the word wanted there
    wire [1:0]  e_class = e_half[1:0];
    wire [4:0]  sub_step = (e_class == 2'd0) ? 5'd1 : (e_class == 2'd1) ? 5'd2 : (e_class == 2'd2) ? 5'd4 : 5'd8;
    wire [4:0]  sub_next = {1'b0, e_sub} + sub_step;
    wire        last_sub = sub_next[4];
    reg  [8:0]  want_b;
    always @* begin
        case (e_class)
            2'd0:    want_b = {8'd0, want[e_sub]};
            2'd1:    want_b = {7'd0, want[{e_sub[3:1], 1'b0} +: 2]};
            2'd2:    want_b = {5'd0, want[{e_sub[3:2], 2'b00} +: 4]};
            default: want_b = {want[16 + e_sub[3]], want[{e_sub[3], 3'b000} +: 8]};
        endcase
    end

    // the content the machine is at: half of the arithmetic in one edge, half in the next
    wire [5:0]  e_m = e_k - FIRST_WORD;
    wire [5:0]  e_j = e_k - FIRST_DIGIT;
    reg  [17:0] content;
    always @* begin
        if (e_k == 6'd0)            content = 18'd0;
        else if (e_k == 6'd1)       content = {18{1'b1}};
        else if (e_k >= FIRST_WORD) content = second_half(half_r);
        else if (e_j < 6'd5)        content = digit_of_bit(e_j[2:0]);
        else if (e_j < 6'd15)       content = {18{e_index[e_j - 6'd5]}};
        else                        content = {18{e_half[e_j - 6'd15]}};
    end

    // what the memories give, on its way to the machine (registered below)
    (* shreg_extract = "no" *) reg [17:0] part_a [0:7];
    (* shreg_extract = "no" *) reg [8:0]  part_b [0:7];
    integer p;

    // ---------------------------------------------------------------- the record of the outputs
    // held: what each output last gave. While a memory was enabled within the last seven edges every one follows its
    // output; after that it is kept, and the halves are looked at in turn. The comparing is beside each memory; what is
    // taken through the long multiplexers comes from registers.
    (* ram_style = "registers" *) reg [26:0] held [0:127];
    reg  [127:0] unlike_a, unlike_b;
    (* shreg_extract = "no" *) reg [6:0]   scan;
    (* shreg_extract = "no" *) reg         cap, cap2, cap_a, cap_b, cap2_a, cap2_b;
    (* shreg_extract = "no" *) reg [6:0]   cap_h, cap2_h;
    (* shreg_extract = "no" *) reg [26:0]  cap2_v;
    (* shreg_extract = "no" *) reg         found;                 // the sweep found a word unlike, an edge ago
    (* shreg_extract = "no" *) reg [6:0]   found_h;
    (* shreg_extract = "no" *) reg [9:0]   found_i;
    (* shreg_extract = "no" *) reg [17:0]  found_v;
    (* shreg_extract = "no" *) reg [127:0] moved_a, moved_b;
    (* shreg_extract = "no" *) reg [31:0]  events;
    (* shreg_extract = "no" *) reg [6:0]   logged;
    (* ram_style = "registers" *) reg [31:0] log_count [0:LOG-1];
    (* ram_style = "registers" *) reg [19:0] log_what  [0:LOG-1];     // kind, port B, port A, the half, the address
    (* ram_style = "registers" *) reg [26:0] log_value [0:LOG-1];
    wire        quiet7 = (quiet == 3'd7);
    wire        an_event = cap2 || found;
    wire [19:0] event_what  = found ? {1'b1, 2'b00, found_h, found_i} : {1'b0, cap2_b, cap2_a, cap2_h, 10'd0};
    wire [26:0] event_value = found ? {9'd0, found_v} : cap2_v;
    wire [5:0]  l_at = command[5:0];
    wire        l_there = ({1'b0, l_at} < logged);
    integer h;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_bvalid  <= 1'b0;
            s_rvalid  <= 1'b0;
            s_rdata   <= 32'd0;
            command   <= 16'd0;
            count     <= 32'd0;
            w_half    <= 7'd0;
            w_index   <= 10'd0;
            w_sub     <= 4'd0;
            w_b       <= 1'b0;
            one_r     <= 18'd0;
            put       <= 18'd0;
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
            e_half    <= 7'd0;
            at_half   <= 128'd1;
            e_k       <= 6'd0;
            e_index   <= 10'd0;
            e_sub     <= 4'd0;
            ending    <= 1'b0;
            half_r    <= 36'd0;
            want      <= 18'd0;
            got       <= 18'd0;
            quiet     <= 3'd0;
            unlike_a  <= 128'd0;
            unlike_b  <= 128'd0;
            scan      <= 7'd0;
            cap       <= 1'b0;
            cap2      <= 1'b0;
            cap_a     <= 1'b0;
            cap_b     <= 1'b0;
            cap2_a    <= 1'b0;
            cap2_b    <= 1'b0;
            cap_h     <= 7'd0;
            cap2_h    <= 7'd0;
            cap2_v    <= 27'd0;
            found     <= 1'b0;
            found_h   <= 7'd0;
            found_i   <= 10'd0;
            found_v   <= 18'd0;
            moved_a   <= 128'd0;
            moved_b   <= 128'd0;
            events    <= 32'd0;
            logged    <= 7'd0;
            for (h = 0; h < N_HALVES; h = h + 1) held[h] <= 27'd0;
            for (h = 0; h < LOG; h = h + 1) begin
                log_count[h] <= 32'd0;
                log_what[h]  <= 20'd0;
                log_value[h] <= 27'd0;
            end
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

            // ---- what the outputs give, and which moved while all was quiet
            if (reads_now || reads_b_now || writes_now) quiet <= 3'd0;
            else if (!quiet7)                           quiet <= quiet + 3'd1;
            scan <= scan + 7'd1;
            // one half an edge: where its outputs are not what was held, that is taken, and what is held follows
            cap   <= quiet7 && (unlike_a[scan] || unlike_b[scan]);
            cap_h <= scan;
            cap_a <= unlike_a[scan];
            cap_b <= unlike_b[scan];
            // an edge later what is held there is what the outputs showed
            cap2   <= cap;
            cap2_h <= cap_h;
            cap2_a <= cap_a;
            cap2_b <= cap_b;
            cap2_v <= held[cap_h];
            found   <= sweeping && (phase == 2'd3) && (got != want);
            found_h <= e_half;
            found_i <= e_index;
            found_v <= got;
            for (h = 0; h < N_HALVES; h = h + 1) begin
                unlike_a[h] <= (dout_a[h] != held[h][17:0]);
                unlike_b[h] <= (dout_b[h] != held[h][26:18]);
                if (!quiet7 || (scan == h && (unlike_a[h] || unlike_b[h]))) held[h] <= {dout_b[h], dout_a[h]};
            end
            if (cap2) begin
                moved <= 1'b1;
                if (cap2_a) moved_a[cap2_h] <= 1'b1;
                if (cap2_b) moved_b[cap2_h] <= 1'b1;
            end
            if (an_event) begin
                events <= events + 32'd1;
                if (logged != LOG) begin
                    log_count[logged[5:0]] <= count;
                    log_what[logged[5:0]]  <= event_what;
                    log_value[logged[5:0]] <= event_value;
                    logged <= logged + 7'd1;
                end
            end

            // ---- the machine: a word in four edges
            if (eng != E_IDLE) begin
                phase <= phase + 2'd1;
                case (phase)
                    2'd0: half_r <= first_half(e_m, e_half, e_index);
                    2'd1: want <= content;
                    2'd2: got <= through_b ? {9'd0, part_b[e_half[6:4]]} : part_a[e_half[6:4]];
                    default: begin
                        if (eng == E_ONE) begin
                            one_r <= got;
                            eng   <= E_IDLE;
                        end else if (eng == E_ONE_B) begin
                            one_r <= {1'b0, got[8], 8'd0, got[7:0]};
                            eng   <= E_IDLE;
                        end else if (eng == E_PUT) begin
                            eng   <= E_IDLE;
                        end else if (eng == E_CHECK_B) begin
                            sig <= {sig[26:0], sig[31:27]} + {23'd0, got[8:0]};
                            if (got[8:0] != want_b) differ <= differ + 32'd1;
                            e_sub <= sub_next[3:0];
                            if (last_sub) begin
                                e_index <= last_address ? 10'd0 : e_index + 10'd1;
                                if (last_address) begin
                                    e_half  <= last_word ? 7'd0 : e_half + 7'd1;
                                    at_half <= last_word ? 128'd1 : {at_half[126:0], 1'b0};
                                end
                                if (last_word) begin
                                    signature <= {sig[26:0], sig[31:27]} + {23'd0, got[8:0]};
                                    sig       <= 32'd0;
                                    eng       <= E_IDLE;
                                end
                            end
                        end else begin
                            if (eng != E_FILL) begin
                                sig <= {sig[26:0], sig[31:27]} + {16'd0, got[15:0]} + {30'd0, got[17:16]};
                                if (got != want) differ <= differ + 32'd1;
                            end
                            e_index <= last_address ? 10'd0 : e_index + 10'd1;
                            if (last_address) begin
                                e_half  <= last_word ? 7'd0 : e_half + 7'd1;
                                at_half <= last_word ? 128'd1 : {at_half[126:0], 1'b0};
                            end
                            if (last_word) begin
                                if (eng != E_FILL) begin
                                    signature <= {sig[26:0], sig[31:27]} + {16'd0, got[15:0]} + {30'd0, got[17:16]};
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
                            if (s_wdata[11:8] == DO_FORGET) begin
                                moved   <= 1'b0;
                                moved_a <= 128'd0;
                                moved_b <= 128'd0;
                                events  <= 32'd0;
                                logged  <= 7'd0;
                            end
                            if (s_wdata[11:8] == DO_END && sweeping) ending <= 1'b1;
                            if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS
                                    && (s_wdata[11:8] == DO_FILL || s_wdata[11:8] == DO_CHECK || s_wdata[11:8] == DO_SWEEP || s_wdata[11:8] == DO_CHECK_B)) begin
                                eng     <= (s_wdata[11:8] == DO_FILL) ? E_FILL : (s_wdata[11:8] == DO_CHECK) ? E_CHECK : (s_wdata[11:8] == DO_SWEEP) ? E_SWEEP : E_CHECK_B;
                                e_k     <= s_wdata[5:0];
                                e_half  <= 7'd0;
                                at_half <= 128'd1;
                                e_index <= 10'd0;
                                e_sub   <= 4'd0;
                                phase   <= 2'd0;
                                ending  <= 1'b0;
                                if (s_wdata[11:8] != DO_FILL) begin
                                    sig    <= 32'd0;
                                    differ <= 32'd0;
                                end
                                if (s_wdata[11:8] == DO_SWEEP) passes <= 32'd0;
                            end
                            if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[11:8] == DO_PUT && w_half < N_HALVES) begin
                                eng     <= E_PUT;
                                e_half  <= w_half;
                                at_half <= 128'd1 << w_half;
                                e_index <= w_index;
                                phase   <= 2'd0;
                            end
                        end
                        R_WORD: begin
                            w_half  <= s_wdata[22:16];
                            w_index <= s_wdata[9:0];
                            w_sub   <= s_wdata[15:12];
                            w_b     <= s_wdata[31];
                            if (eng == E_IDLE && !command[15] && s_wdata[22:16] < N_HALVES) begin
                                eng     <= s_wdata[31] ? E_ONE_B : E_ONE;
                                e_half  <= s_wdata[22:16];
                                at_half <= 128'd1 << s_wdata[22:16];
                                e_index <= s_wdata[9:0];
                                e_sub   <= s_wdata[15:12];
                                phase   <= 2'd0;
                            end
                        end
                        R_DATA:   put[15:0]  <= s_wdata[15:0];
                        R_PARITY: put[17:16] <= s_wdata[1:0];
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
                        R_WORD:      s_rdata <= {w_b, 8'd0, w_half, w_sub, 2'd0, w_index};
                        R_DATA:      s_rdata <= {16'd0, one_r[15:0]};
                        R_PARITY:    s_rdata <= {30'd0, one_r[17:16]};
                        R_SIGNATURE: s_rdata <= signature;
                        default: begin
                            case (command[14:12])
                                3'd0:    s_rdata <= differ;
                                3'd1:    s_rdata <= passes;
                                3'd2:    s_rdata <= {29'd0, dna_at == D_DONE, command[15], moved};
                                3'd3:    s_rdata <= dna[31:0];
                                3'd4:    s_rdata <= {7'd0, dna[56:32]};
                                3'd5: begin
                                    case (l_at)
                                        6'd0:    s_rdata <= events;
                                        6'd1:    s_rdata <= moved_a[31:0];
                                        6'd2:    s_rdata <= moved_a[63:32];
                                        6'd3:    s_rdata <= moved_a[95:64];
                                        6'd4:    s_rdata <= moved_a[127:96];
                                        6'd5:    s_rdata <= moved_b[31:0];
                                        6'd6:    s_rdata <= moved_b[63:32];
                                        6'd7:    s_rdata <= moved_b[95:64];
                                        6'd8:    s_rdata <= moved_b[127:96];
                                        6'd9:    s_rdata <= {25'd0, logged};
                                        default: s_rdata <= 32'd0;
                                    endcase
                                end
                                3'd6: begin
                                    if (l_there) begin
                                        case (command[7:6])
                                            2'd0:    s_rdata <= log_count[l_at];
                                            2'd1:    s_rdata <= {log_what[l_at][19:17], 12'd0, log_what[l_at][16:0]};
                                            2'd2:    s_rdata <= {5'd0, log_value[l_at]};
                                            default: s_rdata <= 32'd0;
                                        endcase
                                    end
                                end
                                default: s_rdata <= 32'd0;
                            endcase
                        end
                    endcase
                end
            end
        end
    end

    // what the memories give, on its way to the machine: sixteen to one in an edge, eight to one in the next
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (p = 0; p < 8; p = p + 1) begin
                part_a[p] <= 18'd0;
                part_b[p] <= 9'd0;
            end
        end else begin
            for (p = 0; p < 8; p = p + 1) begin
                part_a[p] <= dout_a[{p[2:0], e_half[3:0]}];
                part_b[p] <= dout_b[{p[2:0], e_half[3:0]}];
            end
        end
    end

    (* DONT_TOUCH = "yes" *) DNA_PORT #(.SIM_DNA_VALUE(SIM_DNA)) dna_port (
        .DOUT(dna_out), .CLK(clk), .DIN(1'b0), .READ(dna_at == D_READ), .SHIFT(dna_at == D_SHIFT));

    // ------------------------------------------------------------------ the block RAMs
    // Port A: 1,024 words of 18 bits at ADDRARDADDR[13:4]. Port B: the same ten bits and e_sub below them, the low
    // bits its width does not use held high. No output register, no reset of the latches. Port B is never written.
    genvar g;
    generate
        for (g = 0; g < 128; g = g + 1) begin : at
            if (g < N_HALVES) begin : there
                localparam integer WB = (g % 4 == 0) ? 1 : (g % 4 == 1) ? 2 : (g % 4 == 2) ? 4 : 9;
                localparam [3:0] LOW = (WB == 1) ? 4'b0000 : (WB == 2) ? 4'b0001 : (WB == 4) ? 4'b0011 : 4'b0111;
                wire [15:0] d, db;
                wire [1:0]  q, qb;
                assign en_a[g]   = at_half[g] && (reads_now || writes_now);
                assign en_b[g]   = at_half[g] && reads_b_now;
                assign dout_a[g] = {q, d};
                assign dout_b[g] = (WB == 1) ? {8'd0, db[0]} : (WB == 2) ? {7'd0, db[1:0]} : (WB == 4) ? {5'd0, db[3:0]} : {qb[0], db[7:0]};
                (* DONT_TOUCH = "yes" *) RAMB18E1 #(
                    .RAM_MODE("TDP"), .READ_WIDTH_A(18), .WRITE_WIDTH_A(18), .READ_WIDTH_B(WB), .WRITE_WIDTH_B(WB),
                    .DOA_REG(0), .DOB_REG(0), .WRITE_MODE_A("NO_CHANGE"), .WRITE_MODE_B("NO_CHANGE"),
                    .INIT_A(18'h0), .INIT_B(18'h0), .SRVAL_A(18'h0), .SRVAL_B(18'h0),
                    .RDADDR_COLLISION_HWCONFIG("DELAYED_WRITE"), .SIM_COLLISION_CHECK("ALL"), .SIM_DEVICE("7SERIES"),
                    .INITP_00(init_par(g, 0)),  .INITP_01(init_par(g, 1)),  .INITP_02(init_par(g, 2)),  .INITP_03(init_par(g, 3)),
                    .INITP_04(init_par(g, 4)),  .INITP_05(init_par(g, 5)),  .INITP_06(init_par(g, 6)),  .INITP_07(init_par(g, 7)),
                    .INIT_00(init_data(g, 0)),  .INIT_01(init_data(g, 1)),  .INIT_02(init_data(g, 2)),  .INIT_03(init_data(g, 3)),
                    .INIT_04(init_data(g, 4)),  .INIT_05(init_data(g, 5)),  .INIT_06(init_data(g, 6)),  .INIT_07(init_data(g, 7)),
                    .INIT_08(init_data(g, 8)),  .INIT_09(init_data(g, 9)),  .INIT_0A(init_data(g, 10)),  .INIT_0B(init_data(g, 11)),
                    .INIT_0C(init_data(g, 12)),  .INIT_0D(init_data(g, 13)),  .INIT_0E(init_data(g, 14)),  .INIT_0F(init_data(g, 15)),
                    .INIT_10(init_data(g, 16)),  .INIT_11(init_data(g, 17)),  .INIT_12(init_data(g, 18)),  .INIT_13(init_data(g, 19)),
                    .INIT_14(init_data(g, 20)),  .INIT_15(init_data(g, 21)),  .INIT_16(init_data(g, 22)),  .INIT_17(init_data(g, 23)),
                    .INIT_18(init_data(g, 24)),  .INIT_19(init_data(g, 25)),  .INIT_1A(init_data(g, 26)),  .INIT_1B(init_data(g, 27)),
                    .INIT_1C(init_data(g, 28)),  .INIT_1D(init_data(g, 29)),  .INIT_1E(init_data(g, 30)),  .INIT_1F(init_data(g, 31)),
                    .INIT_20(init_data(g, 32)),  .INIT_21(init_data(g, 33)),  .INIT_22(init_data(g, 34)),  .INIT_23(init_data(g, 35)),
                    .INIT_24(init_data(g, 36)),  .INIT_25(init_data(g, 37)),  .INIT_26(init_data(g, 38)),  .INIT_27(init_data(g, 39)),
                    .INIT_28(init_data(g, 40)),  .INIT_29(init_data(g, 41)),  .INIT_2A(init_data(g, 42)),  .INIT_2B(init_data(g, 43)),
                    .INIT_2C(init_data(g, 44)),  .INIT_2D(init_data(g, 45)),  .INIT_2E(init_data(g, 46)),  .INIT_2F(init_data(g, 47)),
                    .INIT_30(init_data(g, 48)),  .INIT_31(init_data(g, 49)),  .INIT_32(init_data(g, 50)),  .INIT_33(init_data(g, 51)),
                    .INIT_34(init_data(g, 52)),  .INIT_35(init_data(g, 53)),  .INIT_36(init_data(g, 54)),  .INIT_37(init_data(g, 55)),
                    .INIT_38(init_data(g, 56)),  .INIT_39(init_data(g, 57)),  .INIT_3A(init_data(g, 58)),  .INIT_3B(init_data(g, 59)),
                    .INIT_3C(init_data(g, 60)),  .INIT_3D(init_data(g, 61)),  .INIT_3E(init_data(g, 62)),  .INIT_3F(init_data(g, 63)),
                    .RSTREG_PRIORITY_A("RSTREG"), .RSTREG_PRIORITY_B("RSTREG")
                ) ram (
                    .CLKARDCLK(clk_mem), .ENARDEN(en_a[g]), .REGCEAREGCE(1'b0), .RSTRAMARSTRAM(1'b0), .RSTREGARSTREG(1'b0),
                    .ADDRARDADDR({e_index, 4'b1111}), .WEA({2{writes_now}}),
                    .DIADI(goes_in[15:0]), .DIPADIP(goes_in[17:16]), .DOADO(d), .DOPADOP(q),
                    .CLKBWRCLK(clk_mem), .ENBWREN(en_b[g]), .REGCEB(1'b0), .RSTRAMB(1'b0), .RSTREGB(1'b0),
                    .ADDRBWRADDR({e_index, e_sub | LOW}), .WEBWE(4'h0), .DIBDI(16'h0), .DIPBDIP(2'h0), .DOBDO(db), .DOPBDOP(qb));
            end else begin : none
                assign dout_a[g] = 18'd0;
                assign dout_b[g] = 9'd0;
            end
        end
    endgenerate
endmodule

`default_nettype wire
