/* zynq-selfmap prober — shared definitions. See docs/s1a_plan.md. */
#ifndef SM_H
#define SM_H
#include <stdint.h>
#include <stddef.h>

/* ---- DEVCFG (UG585; imported/psmap/s0_derived_sequence.md section 1) ---- */
#define DEVCFG_CTRL        0xF8007000u
#define DEVCFG_INT_STS     0xF800700Cu
#define DEVCFG_STATUS      0xF8007014u
#define DEVCFG_DMA_SRC     0xF8007018u
#define DEVCFG_DMA_DST     0xF800701Cu
#define DEVCFG_DMA_SLEN    0xF8007020u
#define DEVCFG_DMA_DLEN    0xF8007024u
#define DEVCFG_MCTRL       0xF8007080u
#define CTRL_PCAP_MASK     0x0C000000u   /* PCAP_PR | PCAP_MODE, both required set */
#define CTRL_SEU_EN        0x00000100u   /* UG585: "enables an automatic lockdown of the PS when a PL SEU is detected".
                                            Never set by the prober; a gate of every stage: nothing is sent if it is set
                                            (of stages 6 to 10 until BRAM.15: docs/bram_plan.md, section 51.6) */
/* The control word of the L2 cache (the PL310 at 0xF8F02000; its register 1). A gate of every stage, read before
 * anything of the configuration port is: with the cache on, nothing here says that the device reads what the prober
 * stored. Read, never written (docs/bram_plan.md, section 51.4). */
#define L2C_CTRL           0xF8F02100u
#define L2C_ENABLE         0x00000001u
#define MCTRL_PCAP_LPBK    0x00000010u
#define STS_PCFG_DONE      0x00000004u
#define STS_D_P_DONE       0x00001000u
#define STS_ERR_MASK       0x00F4C840u
#define STS_CLEAR_MASK     0x00F4F840u   /* errors + D_P_DONE + DMA_DONE; never PCFG_DONE */
#define STS_DONE_MASK      0x00003000u   /* D_P_DONE + DMA_DONE: what stage 8 clears when a transfer begins, so that no error bit is ever cleared unread */
#define STS_SEU_ERR        0x00000020u   /* bit 5, PCFG_SEU_ERR: not a bit of a transfer. Stage 8 clears it, alone, where it shows */
#define PCAP_ENDPOINT      0xFFFFFFFFu
#define DMA_HOLD_TAG       0x1u

/* ---- configuration words (UG470 table 6-2, as imported) ---- */
#define W_DUMMY            0xFFFFFFFFu
#define W_SYNC             0xAA995566u
#define W_NOOP             0x20000000u
#define W_WR_CMD_1         0x30008001u
#define W_WR_FAR_1         0x30002001u
#define W_RD_FDRO_0        0x28006000u
#define W_T2_READ          0x48000000u
#define W_RD_FAR_1         0x28002001u   /* read the FAR register, one word (UG470 table 6-1 with the FAR address) */
/* S2.0 (docs/s2_plan.md, section 6): one word of three more registers, read the same way. The addresses are UG470's
 * table 5-23: IDCODE 01100, CTL0 00101, STAT 00111 (the last is the header table 6-1 itself prints). */
#define W_RD_IDCODE_1      0x28018001u
#define W_RD_CTL0_1        0x2800A001u
#define W_RD_STAT_1        0x2800E001u
/* S3.0 (docs/s3_plan.md, sections 5 and 12): one word of COR0 (01001, table 5-23), read the same way */
#define W_RD_COR0_1        0x28012001u
/* S4.0 (docs/s4_plan.md, sections 13 and 14): one word of COR1 (01110, table 5-23), read the same way */
#define W_RD_COR1_1        0x2801C001u
enum { REG_FAR, REG_IDCODE, REG_CTL0, REG_STAT, REG_COR0, REG_COR1, N_REGS };   /* which register an operation reads after its frame read */
#define CMD_RCFG           0x00000004u
#define CMD_DESYNC         0x0000000Du
/* S4 (docs/s4_plan.md, section 6): the words of a write, and of nothing else. No stage below 10 sends any of them. */
#define W_WR_IDCODE_1      0x30018001u   /* write the IDCODE register, one word (table 5-23: 01100) */
#define W_WR_FDRI_0        0x30004000u   /* the FDRI header of count 0 (table 5-19) */
#define W_T2_WRITE         0x50000000u   /* the type-2 header that carries the count */
#define CMD_WCFG           0x00000001u
#define CMD_RCRC           0x00000007u
#define FRAME_WORDS        101u
#define READ_WORDS         202u          /* (frames to read + 1) x 101: the first frame out is a pad */
#define STREAM_WORDS       43u
#define CLEANUP_WORDS      5u
#define FARRD_WORDS        4u            /* NOOP, the read header, NOOP, NOOP */
#define MAX_READ_FRAMES    3u            /* stages 2 and 3: frames per FDRO read */
#define N_NONE             0xFu          /* stage 3 only, as a frame count: no FDRO read at all; a count of 0 is the pad alone */
#define DATA2_WORDS        (FRAME_WORDS * (MAX_READ_FRAMES + 1u))   /* 404 */

/* ---- DDR areas ---- */
#define RESULT_ADDR        0x10000000u
#define RESULT_MAX_WORDS   0x00040000u   /* 1 MiB */
#define PARAM_ADDR         0x10100000u
#define PARAM_WORDS        32u
#define CMD_BUF            0x10200000u
#define DST_BUF            0x10300000u
#define SENTINEL           0xA5A55A5Au

/* ---- parameter block (written by the host) ---- */
#define PARAM_MAGIC        0x31504D53u   /* "SMP1" */
enum { P_MAGIC, P_VERSION, P_STAGE, P_FAR_LO, P_FAR_HI, P_REF_FAR, P_N_FARS, P_REPEATS,
       P_ANOMALY_BUDGET, P_POLL_LIMIT, P_FARS = 16 };
#define P_NFRAMES_LO       10u           /* stages 2 and 3: frames per read, 4 bits per entry, entries 0..7 */
#define P_NFRAMES_HI       11u           /*          entries 8..15 */
#define MAX_FARS           16u
/* stage 4 (the walk): P_FARS[0] is the starting address, P_REPEATS the number of passes */
#define P_WALK_LIMIT       12u           /* frames per pass, at most */
#define P_HEALTH_EVERY     13u           /* never more than this many frames delivered between two reference reads */
#define MAX_WALK           64u
#define MAX_PASSES         2u
/* stage 4, the end of a row (2026-11-16): at the last address of a row the pad alone leaves the register where it is,
 * and the read of that frame leaves it at the first address of the next row. A pass may cross this many such
 * standstills; 0: none — the walk stops there, as it did before. (The word the table-driven stages use for frames
 * per read; stage 4 has no table.) */
#define P_STANDSTILLS      10u
#define MAX_STANDSTILLS    4u
/* diagnostics (2026-11-14: the walk overflows the receive FIFO, stages 2 and 3 do not). Stage 5 is stage 3 with two
 * options; stage 4 takes the second as well. Both zero: nothing differs from before. */
#define P_DIAG_SEQ         14u           /* stage 5: instead of the table, a generated sequence — at each of this many
                                            addresses from P_FARS[0] on, the pad alone and then the frame */
#define P_DIAG_STACK       15u           /* stages 4 and 5. Low byte: this many more words of stack beneath each target
                                            read. Bits 8 and up: which loop waits for a transfer (below). */
#define MAX_DIAG_SEQ       32u
#define MAX_DIAG_STACK     64u
/* the loop that waits for a transfer (2026-11-15: the overflow follows where the read lies on the stack, and while a
 * transfer runs the only thing the prober does there is this loop: two stores and one load on every poll) */
#define DIAG_POLL_SHIFT    8u
#define POLL_AS_BEFORE     0u            /* status and count stored to the caller's stack on every poll, the limit loaded from it */
#define POLL_NO_STORES     1u            /* nothing stored until the transfer is over; the limit still loaded from the same slot */
#define POLL_NO_STACK      2u            /* nothing stored and nothing loaded: the loop touches no memory at all */
#define MAX_REPEATS        8u
/* stages 6 (S2.0) and 7 (S2.1): the table-driven stage with one thing more — the register read after each operation is
 * chosen by the host, four bits an operation, from the list above. At most eight operations, so the upper half of the
 * table of addresses is free; stage 7 has its second envelope there. Words these stages do not use must be zero. */
#define P_REGS             12u
#define MAX_REG_OPS        8u
#define P_PL_LO            24u           /* stage 7: the envelope of PL addresses, both ends included */
#define P_PL_HI            25u
#define P_PL_ID            26u           /*          what the design's identification register must read */
#define P_SLCR             28u           /*          four words: what the four SLCR registers below must read */

/* ---- stage 7 (S2.1): the first access to user logic (docs/s2_plan.md, section 7) ---- */
#define SLCR_LVL_SHFTR_EN  0xF8000900u   /* read, never written; the SLCR is locked and stays so */
#define SLCR_FPGA_RST_CTRL 0xF8000240u
#define SLCR_FPGA0_CLK     0xF8000170u
#define SLCR_PLL_STATUS    0xF800010Cu
#define N_SLCR             4u
/* the probe design s2a (pl/s2a): eight registers on M_AXI_GP0 */
#define PL_BASE            0x40000000u
#define PL_ID              0x00u         /* read: a fixed word */
#define PL_SCRATCH         0x04u         /* read, write */
#define PL_COUNT           0x08u         /* read: counts FCLK0 */
#define PL_RAM_ADDR        0x0Cu         /* read, write: the address of the LUT RAM, six bits */
#define PL_RAM_DATA        0x10u         /* write: one write of four bits at that address; read: the four outputs there */
#define PL_SRL_ADDR        0x14u         /* read, write: the address of the shift registers' outputs, five bits */
#define PL_SRL_DATA        0x18u         /* read: the four outputs there. A write shifts — and is not on this prober's list */
#define PL_WRITES          0x1Cu         /* read: RAM writes (low half) and shifts (high half) since the design was loaded */
#define PL_SPAN            0x20u
/* the registers this prober may write, one bit for each offset: the scratch register, the two addresses, the RAM's data */
#define PL_WRITABLE        ((1u << PL_SCRATCH) | (1u << PL_RAM_ADDR) | (1u << PL_RAM_DATA) | (1u << PL_SRL_ADDR))   /* 0x00111010 */
#define RAM_DEPTH          64u
#define SRL_DEPTH          32u
#define RAM_STATES         4u            /* all zero, all one, the address's low four bits, their complement */
/* the PL block of a stage-7 result: between the header and the records, counted with the header (H_HDR_WORDS) */
#define PLB_MAGIC_VALUE    0x4C504D53u   /* "SMPL" */
enum { PLB_MAGIC, PLB_N, PLB_CODE, PLB_AT, PLB_SLCR, PLB_LOG = 16 };
#define PL_LOG_MAX         1280u         /* accesses; each two words: the address (bit 0 set: a write), the value */
#define PLB_WORDS          (PLB_LOG + 2u * PL_LOG_MAX)                                    /* 2576 */
enum { PLC_OK, PLC_REFUSED, PLC_ID, PLC_SCRATCH, PLC_COUNT, PLC_RAM, PLC_SRL, PLC_WRITES, PLC_FULL,
       PLC_DISTURBED,                    /* stage 8: after frames were read, the RAM no longer holds the state it was given */
       PLC_EXPECT,                       /* stage 9: a reading was not what the host's list says it must be — before the frames of a state were read */
       PLC_EXPECT_AFTER };               /*          — after them */

/* ---- stage 8 (S2.2): is the RAM seen in readback (docs/s2_plan.md, section 19) ----
 * For each of the states the host names, the RAM is set through the design, every read of a list is made through
 * PCAP, and the RAM is read through the design again. The list is the host's: one word a read, written to LIST_ADDR
 * before the prober is started — the address in the low 28 bits, the number of frames (1 to 3) above them. The
 * prober does no arithmetic on addresses; it holds each to the envelope, as every stage does. */
#define LIST_ADDR          0x10180000u
#define LIST_MAX           178u          /* with three states: 538 records, which the result area holds */
/* A word of the list is read from memory again when its read is made, and is then held again to what the start
 * held it to, before a stream is built: S_STOP_LIST where it is not (docs/bram_plan.md, section 51.5). */
#define LIST_FAR(w)        ((w) & 0x0FFFFFFFu)
#define LIST_N(w)          ((w) >> 28)
#define P_LIST_N           16u           /* how many reads the list has */
#define P_STATES           17u           /* the states, four bits each, P_REPEATS of them: 0 all zero, 1 all one */
#define MAX_STATES         3u
#define P8_USED            0xF70382BFu   /* the words of the parameter block this stage has a use for; every other is zero */
#define OP8_CTL0           0x100u        /* in R_OP: the read of CTL0, which reads no frame; a read of the list has its index there */
#define PL8_LOG_MAX        1440u         /* 1 + 64 accesses before the states, 451 for each state: 1418 with three */
#define PLB8_WORDS         (PLB_LOG + 2u * PL8_LOG_MAX)                                   /* 2896 */

/* ---- stage 9 (S2.3): which bit is which cell (docs/s2_plan.md, section 29) ----
 * Stage 8 with the states taken out of the prober. Beside the list of reads the host writes a list of accesses to the
 * design, two words an entry, to ACC_ADDR: the first word is the register's offset in the design with the kind of the
 * entry in its two low bits, the second a value. (An offset, not an address: an address of the PL is formed in one
 * place of this program, the function every access goes through.)
 *     A_READ    read the register; the value is recorded (the second word must be zero)
 *     A_WRITE   write the second word to the register
 *     A_EXPECT  read the register; it must read the second word, or the run ends there
 *     A_MARK    no access (the offset must be zero). MARK_FRAMES: every read of the list of reads is made now.
 *               MARK_END: the state is over.
 * A state is: entries, MARK_FRAMES, entries, MARK_END. The list is exactly P_REPEATS states. The prober makes the
 * entries in order and knows nothing of what they are for: no pattern, no address of the RAM, no count is computed
 * here. It refuses a list that is not of that form, an offset that is no register of the design or lies outside the
 * PL envelope, and a write to a register the run may not write. Which registers a run may write is the host's word
 * (P_PL_WRITE, one bit for each offset) inside the image's own bound, PL_WRITABLE9: the four of the stages before and
 * the shift registers' data, whose write is a shift. */
#define ACC_ADDR           0x10190000u
#define ACC_MAX            32768u        /* entries */
#define A_READ             0u
#define A_WRITE            1u
#define A_EXPECT           2u
#define A_MARK             3u
#define A_KIND(w)          ((w) & 3u)
#define A_OFF(w)           ((w) & ~3u)
#define MARK_FRAMES        0u
#define MARK_END           1u
#define P_ACC_N            18u           /* how many entries the list of accesses has, the marks counted */
#define P_PL_WRITE         19u           /* the registers this run may write, one bit for each offset */
#define PL_WRITABLE9       (PL_WRITABLE | (1u << PL_SRL_DATA))                            /* 0x01111010 */
#define MAX9_STATES        80u
#define P9_USED            0xF70D82BFu   /* stage 8's words without the word of states, and the two above */

/* ---- stage 10 (S4): a frame sent to the device (docs/s4_plan.md, sections 3 to 7 and 14) ----
 * Stage 9 with one mark more. Among the entries of a state before its MARK_FRAMES an entry MARK_WRITE may stand: a
 * mark whose value is MARK_WRITE in its low byte and the number of an entry of the write list above it. At such a
 * mark the prober reads the frames at F and F + 1 in one read, reads them again, and ends the run if the two readings
 * differ; builds the stream below in WR_BUF from the second reading — frame F with the entry's flip, frame F + 1 as
 * read; holds the buffer to the write guard and to the run's bounds, and queues the transfer; reads both frames a
 * third time and ends the run if they are not what was sent; reads STAT and ends the run if it is not what it read
 * before the first state. Only then is the next entry of the list of accesses made.
 *
 * The write block is the host's, at WBLK_ADDR: the addresses that may be written, the places that may be flipped,
 * and the write list. The image's own bounds are the four numbers below. A list with no MARK_WRITE needs no block
 * and makes the accesses and the reads stage 9 would make, with five register reads where stage 9 has one.
 *
 * The stream is the one zynq-psmap sent on this board (docs/s4_plan.md, sections 2 and 6), word for word but for the
 * IDCODE word, the address and the data: 231 words. */
#define WR_BUF             0x10400000u   /* the buffer a write is built in, checked in, and sent from */
#define WS_DUMMIES         8u
#define WS_ID              15u           /* where the IDCODE word stands in the stream */
#define WS_FAR             20u           /* where the address stands */
#define WS_DATA            23u           /* where the two frames begin */
#define WS_FRAMES          2u            /* the frame at F and the frame at F + 1 */
#define WS_DATA_WORDS      (WS_FRAMES * FRAME_WORDS)                                      /* 202 */
#define WS_TAIL            (WS_DATA + WS_DATA_WORDS)                                      /* 225: CMD, DESYNC, four NOOPs */
#define WSTREAM_WORDS      (WS_TAIL + 6u)                                                 /* 231 */
#define ID_MASK            0x0FFFFFFFu   /* IDCODE without its four highest bits: UG470's table of device codes calls them
                                            the revision field, which "can vary" */
#define MARK_WRITE         2u
#define MARK_KIND(v)       ((v) & 0xFFu)
#define MARK_ENTRY(v)      ((v) >> 8)
#define WBLK_ADDR          0x101E0000u
#define WBLK_MAGIC_VALUE   0x31574D53u   /* "SMW1" */
#define MAX_WRITE_FARS     4u            /* addresses a run may write */
#define MAX_PLACES_W       8u            /* places a run may flip: an address, a word of its frame, a mask of the word's bits */
#define MAX_WRITES         128u          /* writes a run may make */
#define FLIP_NONE          0xFFFFFFFFu   /* an entry that changes no bit; any other flip is (word << 8) | bit — one bit, never more */
enum { WB_MAGIC, WB_N_FARS, WB_FARS, WB_N_PLACES = WB_FARS + MAX_WRITE_FARS, WB_PLACES,
       WB_N_ENTRIES = WB_PLACES + 3u * MAX_PLACES_W, WB_ENTRIES };                        /* 0, 1, 2..5, 6, 7..30, 31, 32.. */
#define WBLK_WORDS         (WB_ENTRIES + 2u * MAX_WRITES)                                 /* 288; an entry: the address, the flip */
/* The block's second form (S4.4e, round 2: docs/s4_plan.md, sections 63, 68 and 69), which begins with its own
 * mark. A block of the first form is taken as it always was; of the second, three things are other:
 *   - A word of a place, of a flip and of a name is counted over the two frames of the stream: 0 to 100 are the
 *     frame at the address, 101 to 201 the frame after it. So a flip may lie in the second frame — where a place of
 *     the block lists that word for that address, with the bit in its mask, and nowhere else. Still one bit a write.
 *   - A place is of one of two kinds, said in its second word beside the word's number: a place whose bits may be
 *     flipped, as in the first form; or (WP_NAMED) a place whose bits may be named. Neither allows what the other
 *     does.
 *   - An entry of the write list has five words: the address, the flip, and three names. A name is one bit of the
 *     two frames, written as a flip is, or NAME_NONE. **At reading C a bit the entry names is set down and not held;
 *     every other bit of both frames is held to what was sent, as in the first form.** A name is taken only where a
 *     place of the kind WP_NAMED lists it.
 * Nothing else of a write is other: readings A and B, the gates, the stream but for where its one flip may lie, the
 * guard, the bounds, the transfer, STAT, the five records. The prober sets down nothing about the names: reading C
 * is in its record whole. */
#define WBLK2_MAGIC_VALUE  0x32574D53u   /* "SMW2" */
#define WP_NAMED           0x100u        /* in a place's second word, second form: its bits may be named, and not flipped */
#define WP_WORD(w)         ((w) & 0xFFu) /*   and the word, of the two frames */
#define MAX_NAMES          3u            /* bits an entry may name */
#define NAME_NONE          0xFFFFFFFFu   /* a name that names no bit; any other is (word << 8) | bit, the word of the two frames */
#define WB2_ENTRY_WORDS    (2u + MAX_NAMES)                                               /* 5: the address, the flip, the names */
#define WBLK2_WORDS        (WB_ENTRIES + WB2_ENTRY_WORDS * MAX_WRITES)                    /* 672 */
/* The block's third form (BRAM.15: docs/bram_plan.md, sections 48.3 and 51.2), which begins with its own mark. It is
 * the second form with two things other:
 *   - Twenty-four places where the second form has eight; so the number of entries and the entries stand further on.
 *   - A third kind of place (WP_OTHER): a place whose bits may be named *to be sent as the other value than reading B
 *     has*. Like a bit named in a place of the kind WP_NAMED, such a bit is set down at reading C and not held. A
 *     place is of one kind. A name is taken where places of one of the two kinds list it, and not where places of
 *     both do.
 * So of the 202 words of the two frames a write may send other than reading B has them: the one bit of its flip, and
 * at most three bits more, each a name that a place of the third kind lists. An entry that names one bit twice
 * cannot be, nor one whose flip is a bit it names to be sent other (the two would undo one another). A run sends
 * such a bit only where its word of what it may write has PL_WRITE_OTHER, which is the offset of no register; a block
 * of another form in a run with that bit is refused, and so is the bit in every other stage. */
#define WBLK3_MAGIC_VALUE  0x33574D53u   /* "SMW3" */
#define MAX_PLACES_W3      24u           /* places, third form */
#define WP_OTHER           0x200u        /* in a place's second word, third form: its bits may be named to be sent other than read */
enum { WB3_N_ENTRIES = WB_PLACES + 3u * MAX_PLACES_W3, WB3_ENTRIES };                     /* 79, 80.. */
#define WBLK3_WORDS        (WB3_ENTRIES + WB2_ENTRY_WORDS * MAX_WRITES)                   /* 720 */
#define PL_WRITE_OTHER     0x80000000u   /* in P_PL_WRITE, stage 10: this run may send a bit other than it reads */
#define COR1_RBCRC_EN      0x00000100u   /* COR1, bit 8 (UG470, table 5-33, as docs/s4_plan.md has it): the readback CRC. A run's word for COR1 may not have
                                            it, and no write is made where COR1 read it (docs/bram_plan.md, section 51.6) */
#define P_WRITES           20u           /* how many MARK_WRITE the list of accesses has: exactly this many */
#define P_IDCODE           21u           /* what the IDCODE register must read, without its four highest bits */
#define P_CTL0             22u           /* what CTL0 must read before the first write */
#define P_COR1             23u           /* what COR1 must read before the first write */
#define P10_USED           (P9_USED | 0x00F00000u)                                        /* 0xF7FD82BF */
#define OP10_REG           0x200u        /* in R_OP: a read of the register in the low bits, which reads no frame */
#define OP10_WREAD         0x400u        /* in R_OP: reading A of a write; + 1 reading B; + 2 reading C */
#define KIND_WRITE         4u            /* in R_KIND: the record of a write — the stream as it stood in WR_BUF, from REC2_DATA on */
#define REGS10             5u            /* IDCODE, CTL0, STAT, COR0, COR1: read before the first state and after the last */
#define WRITE_RECORDS      5u            /* a write: reading A, reading B, the write, reading C, STAT */

/* ---- result ---- */
#define RESULT_MAGIC       0x31524D53u   /* "SMR1" */
#define HDR_WORDS          64u
#define REC_HDR_WORDS      16u
#define REC_WORDS          (REC_HDR_WORDS + STREAM_WORDS + CLEANUP_WORDS + READ_WORDS)   /* 266 */
/* stage 2 record: header, the three streams, eight words about the FAR read, the raw data */
#define REC2_FARBLK        (REC_HDR_WORDS + STREAM_WORDS + FARRD_WORDS + CLEANUP_WORDS)   /* 68 */
#define REC2_DATA          (REC2_FARBLK + 8u)                                             /* 76 */
#define REC2_WORDS         (REC2_DATA + DATA2_WORDS)                                      /* 480 */
enum { F_STS_CMD, F_POLLS_CMD, F_STS_READ, F_POLLS_READ, F_VALUE, F_UNREAD,
       F_POLL_VAR,     /* the FAR-read block; this one: where on the stack the status word of the polling loop lay (recorded, not judged) */
       F_STS_AFTER };  /* stage 8, every read: INT_STS as that read left it, before anything is cleared; zero in the other stages */
#define R_NFRAMES          14u           /* stages 2 and 3; zero in stage 1 */
#define R_OP               15u
enum { H_MAGIC, H_VERSION, H_STATUS, H_N_RECORDS, H_N_ANOMALIES, H_TOTAL_WORDS, H_REC_WORDS, H_HDR_WORDS,
       H_CTRL, H_MCTRL, H_INT_STS0, H_STATUS0, H_SCTLR, H_CPSR, H_SP, H_R9,
       H_INT_STS1, H_STATUS1, H_STOP_RECORD, H_WALK, H_PARAMS = 32 };
/* stage 4: from H_WALK, three words per pass: frames walked, how the pass ended, the last address the device named */
enum { END_NONE, END_LEFT, END_LIMIT };  /* not ended; the device named an address outside the envelope; the limit */
enum { OP_SUCC, OP_CONTENT, OP_TRIPLE }; /* stage 4, in R_OP: the pad alone; the pad and the frame; several frames (three, or two) in one read */
enum { R_FAR, R_KIND, R_CODE, R_STS_CMD, R_POLLS_CMD, R_STS_READ, R_POLLS_READ, R_STS_CLEAN, R_POLLS_CLEAN,
       R_SURVIVORS, R_REF_EQUAL, R_STATUS_AFTER, R_REPEAT, R_GUARD, R_STREAM = 16 };
enum { KIND_TARGET = 0, KIND_HEALTH = 1, KIND_BASELINE = 2, KIND_FINAL = 3 };
/* stage 8, a read of the list: INT_STS read again after bit 5 was cleared; 0xffffffff: bit 5 did not show, nothing
 * was cleared. (The word is the health flag of a reference read; a read of the list has none.) */
#define R8_STS_CLEARED     R_REF_EQUAL

/* record codes */
#define C_OK               0x00u
#define C_SURVIVORS        0x10u         /* data class: a short read */
#define C_PAD_NONZERO      0x11u
#define C_REPEAT_DIFFERS   0x12u
#define C_FAR_DIFFERS      0x13u         /* stage 2: the FAR read back differs from the first time */
#define C_FAR_UNREAD       0x14u         /* stage 2: the FAR read delivered nothing */
#define C_STALE            0x20u         /* interface class */
#define C_DEVERR           0x21u
#define C_TIMEOUT          0x22u
#define C_DONE_DROPPED     0x23u
#define C_LATE             0x24u         /* stage 8: an error bit stood in INT_STS when a transfer was to begin (stage 8 clears none) */
#define C_GUARD            0x30u         /* the generator produced something the guard refuses: a bug */
/* stage 10, a write (docs/s4_plan.md, section 14): what ended the run at a MARK_WRITE, in the record it shows in */
#define C_W_UNSTABLE       0x40u         /* reading B is not reading A: nothing was sent */
#define C_W_REFUSED        0x41u         /* the write guard or the run's bounds refuse the buffer: nothing was sent */
#define C_W_NOT_AS_SENT    0x42u         /* reading C is not what was sent */
#define C_W_STAT           0x43u         /* STAT after the write is not STAT before the first state */
#define C_W_GATE           0x44u         /* a gate of the first write did not hold: nothing was sent (R_GUARD says which) */
#define C_W_MARK           0x45u         /* a write mark was met that the check at the start had not let through: nothing was read, built or sent; no record has this code */
#define IS_INTERFACE(c)    ((c) >= 0x20u)

/* run status */
#define S_INCOMPLETE       0x000u
#define S_DONE             0x001u
#define S_GATE_CTRL        0x101u
#define S_GATE_LPBK        0x102u
#define S_GATE_NOT_DONE    0x103u
#define S_GATE_DCACHE      0x104u
#define S_GATE_SEU         0x105u        /* SEU_EN is set in devcfg.CTRL */
#define S_GATE_L2          0x106u        /* the L2 cache is on (L2C_CTRL, bit 0) */
#define S_GATE_SLCR        0x110u        /* | which of the four words; stage 7: the PS side of the PL is not as recorded */
#define S_STOP_INTERFACE   0x200u        /* | record code */
#define S_STOP_HEALTH      0x300u
#define S_STOP_BUDGET      0x400u
#define S_BAD_PARAMS       0x500u
#define S_STOP_BASELINE    0x600u        /* | record code */
#define S_STOP_WALK        0x700u        /* | record code; stage 4: any anomaly ends the walk, there is nothing to skip to */
#define S_STOP_STUCK       0x800u        /* stage 4: the address the device named is not above the one it was asked about */
#define S_STOP_STANDSTILLS 0x900u        /* stage 4: the register stood still at one address more than a pass may cross */
#define S_STOP_PL          0xA00u        /* | PLC_*; stages 7 to 9: user logic did not answer as the design must, or as the list says */
#define S_STOP_WRITE       0xB00u        /* | record code; stage 10: a write was not made, or was not as it must be. Nothing is written after it */
#define S_STOP_LIST        0xC00u        /* stages 8 to 10: a word of the list of reads was, when its read was to be made, not what the start held it to. No stream was built for it */

/* ---- hardware access: the only doors (board: sm_board.c, host twin: twin_hal.c) ---- */
uint32_t hal_rd(uint32_t addr);                 /* device register read */
void     hal_wr(uint32_t addr, uint32_t value); /* device register write */
uint32_t hal_mem_rd(uint32_t addr);             /* DDR word read  */
void     hal_mem_wr(uint32_t addr, uint32_t value);
enum { CPU_SCTLR, CPU_CPSR, CPU_SP, CPU_R9 };
uint32_t hal_cpu(int which);
void     hal_putc(char c);
void     hal_watch(const uint32_t *polls);       /* the count a read's transfers store their polls to: the twin looks at it
                                                    while a transfer is polled; the board does nothing with it */
void     hal_sync(void);                         /* a barrier: every store made before it has reached memory, and nothing read
                                                    after it is older than it (board: `dsb sy`). Passed before a transfer is
                                                    queued and after its wait has ended (docs/bram_plan.md, section 51.3) */

/* ---- sm_core.c ---- */
void     sm_readback_stream(uint32_t far, uint32_t out[STREAM_WORDS]);
void     sm_cleanup_stream(uint32_t out[CLEANUP_WORDS]);
void     sm_frames_stream(uint32_t far, uint32_t n_frames, uint32_t out[STREAM_WORDS]);
void     sm_far_read_stream(uint32_t out[FARRD_WORDS]);
void     sm_reg_read_stream(uint32_t reg, uint32_t out[FARRD_WORDS]);
uint32_t sm_guard(const uint32_t *w, uint32_t n, uint32_t far_lo, uint32_t far_hi, uint32_t max_read);
void     sm_write_head(uint32_t id, uint32_t far, uint32_t out[WS_DATA]);
void     sm_write_tail(uint32_t out[WSTREAM_WORDS - WS_TAIL]);
uint32_t sm_guard_write(uint32_t n, uint32_t id, uint32_t far);
uint32_t sm_run(void);

#endif
