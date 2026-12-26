/* The experiment of 2026-12-26 (README.md here): the two functions that bound what the experiment's image may send
 * otherwise than reading B has it, asked exhaustively on the host.
 *
 *     cc -std=c99 -O1 -Wall -Wextra -Werror -DSM_X_MASK -I ../../prober -o x_place_test x_place_test.c && ./x_place_test
 *
 * The prober's core is taken in whole (its functions are static), with doors that give a made-up write block and
 * nothing else. Nothing of a device is here. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../../prober/sm_core.c"

static uint32_t blk[WBLK2_WORDS + 8u];

uint32_t hal_rd(uint32_t addr) { (void)addr; return 0u; }
void     hal_wr(uint32_t addr, uint32_t value) { (void)addr; (void)value; }
uint32_t hal_mem_rd(uint32_t addr)
{
    if (addr >= WBLK_ADDR && addr < WBLK_ADDR + 4u * (WBLK2_WORDS + 8u))
        return blk[(addr - WBLK_ADDR) / 4u];
    return 0u;
}
void     hal_mem_wr(uint32_t addr, uint32_t value) { (void)addr; (void)value; }
uint32_t hal_cpu(int which) { (void)which; return 0u; }
void     hal_putc(char c) { (void)c; }
void     hal_watch(const uint32_t *polls) { (void)polls; }

static const uint32_t TEN[10] = {4u, 14u, 24u, 34u, 44u, 55u, 65u, 75u, 85u, 95u};
static int is_ten(uint32_t i) { unsigned k; for (k = 0; k < 10u; k++) if (TEN[k] == i) return 1; return 0; }

static unsigned long asked, wrong;
static void hold(int ok, const char *what, uint32_t a, uint32_t b, uint32_t c)
{
    asked++;
    if (!ok) { wrong++; if (wrong < 20) printf("WRONG %s: %08x %08x %08x\n", what, a, b, c); }
}

/* a block of the second form: one address, one place that may be flipped, `n_named` places that may be named, one entry */
static void block(uint32_t magic, uint32_t far, const uint32_t (*named)[2], unsigned n_named, const uint32_t names[MAX_NAMES])
{
    unsigned k;
    memset(blk, 0, sizeof blk);
    blk[WB_MAGIC] = magic; blk[WB_N_FARS] = 1u; blk[WB_FARS] = far;
    blk[WB_N_PLACES] = 1u + n_named;
    blk[WB_PLACES] = far; blk[WB_PLACES + 1u] = 0u; blk[WB_PLACES + 2u] = 1u;              /* word 0, bit 0 may be flipped */
    for (k = 0; k < n_named; k++) {
        blk[WB_PLACES + 3u * (1u + k)] = far;
        blk[WB_PLACES + 3u * (1u + k) + 1u] = named[k][0] | WP_NAMED;
        blk[WB_PLACES + 3u * (1u + k) + 2u] = named[k][1];
    }
    blk[WB_N_ENTRIES] = 1u;
    blk[WB_ENTRIES] = far; blk[WB_ENTRIES + 1u] = 0u;                                      /* the flip: word 0, bit 0 */
    for (k = 0; k < MAX_NAMES; k++) blk[WB_ENTRIES + 2u + k] = names[k];
}

int main(void)
{
    uint32_t far, i, t, bit;
    unsigned k;

    /* 1. x_place: bit 17 of the ten words of the frame at an address of block type 1, and nothing else. Every block
     *    type, both halves, rows, columns and minors that differ; every word of the two frames and beyond. */
    for (t = 0; t < 8u; t++)
        for (k = 0; k < 4096u; k++) {
            far = t << 23 | ((k & 1u) << 22) | ((k >> 1 & 3u) << 17) | ((k >> 3 & 7u) << 7) | ((k >> 6 & 63u) * 2u + (k & 1u));
            for (i = 0; i < 2u * WS_DATA_WORDS; i++)
                hold(x_place(far, i) == ((t == 1u && is_ten(i)) ? 1u << 17 : 0u), "x_place", far, i, x_place(far, i));
        }
    for (far = 0x00800000u; far < 0x00800000u + 0x280u; far++)                             /* the addresses of the first row of block type 1, each */
        for (i = 0; i < WS_DATA_WORDS; i++)
            hold(x_place(far, i) == (is_ten(i) ? 1u << 17 : 0u), "x_place, row", far, i, x_place(far, i));
    hold(x_place(0x0080010bu, 0xFFFFFFFFu) == 0u && x_place(0xFFFFFFFFu, 4u) == 0u && x_place(0x0180010bu, 4u) == 0u, "x_place, edges", 0u, 0u, 0u);

    /* 2. x_zeroed: only where the entry names the bit, a place of the block lets it be named, and it is one of the ten */
    {
        static const uint32_t all[3][2] = {{4u, 0xFFFFFFFFu}, {75u, 0xFFFFFFFFu}, {3u, 0xFFFFFFFFu}};   /* places that let every bit of words 4, 75 and 3 be named */
        uint32_t names[MAX_NAMES];
        for (t = 0; t < 8u; t++) {
            far = t << 23 | 0x10bu;
            /* it names bit 17 of word 4, bit 17 of word 3 (not one of the ten), bit 16 of word 75 (not bit 17) */
            names[0] = 4u << 8 | 17u; names[1] = 3u << 8 | 17u; names[2] = 75u << 8 | 16u;
            block(WBLK2_MAGIC_VALUE, far, all, 3u, names);
            for (i = 0; i < WS_DATA_WORDS; i++)
                hold(x_zeroed(far, 0u, i) == ((t == 1u && i == 4u) ? 1u << 17 : 0u), "x_zeroed, three names", far, i, x_zeroed(far, 0u, i));
            hold(w_named(far, 0u, 3u) == 1u << 17 && w_named(far, 0u, 75u) == 1u << 16 && w_named(far, 0u, 4u) == 1u << 17, "the names are names all the same", far, 0u, 0u);
            /* it names bit 17 of words 4 and 75: both, at block type 1 */
            names[0] = 4u << 8 | 17u; names[1] = 75u << 8 | 17u; names[2] = NAME_NONE;
            block(WBLK2_MAGIC_VALUE, far, all, 3u, names);
            for (i = 0; i < WS_DATA_WORDS; i++)
                hold(x_zeroed(far, 0u, i) == ((t == 1u && (i == 4u || i == 75u)) ? 1u << 17 : 0u), "x_zeroed, two of the ten", far, i, x_zeroed(far, 0u, i));
            /* it names nothing: nothing */
            names[0] = names[1] = names[2] = NAME_NONE;
            block(WBLK2_MAGIC_VALUE, far, all, 3u, names);
            for (i = 0; i < WS_DATA_WORDS; i++)
                hold(x_zeroed(far, 0u, i) == 0u, "x_zeroed, no name", far, i, x_zeroed(far, 0u, i));
            /* it names bit 17 of word 4 and no place of the block lets that be named: nothing */
            names[0] = 4u << 8 | 17u;
            block(WBLK2_MAGIC_VALUE, far, all + 1, 2u, names);
            for (i = 0; i < WS_DATA_WORDS; i++)
                hold(x_zeroed(far, 0u, i) == 0u, "x_zeroed, a name no place allows", far, i, x_zeroed(far, 0u, i));
            /* the place lets only bit 16 of word 4 be named: nothing */
            {
                static const uint32_t only16[1][2] = {{4u, 1u << 16}};
                block(WBLK2_MAGIC_VALUE, far, only16, 1u, names);
                for (i = 0; i < WS_DATA_WORDS; i++)
                    hold(x_zeroed(far, 0u, i) == 0u, "x_zeroed, the place has another bit", far, i, x_zeroed(far, 0u, i));
            }
            /* a block of the first form names nothing, whatever stands where names would */
            names[0] = 4u << 8 | 17u;
            block(WBLK_MAGIC_VALUE, far, all, 3u, names);
            for (i = 0; i < WS_DATA_WORDS; i++)
                hold(x_zeroed(far, 0u, i) == 0u, "x_zeroed, first form", far, i, x_zeroed(far, 0u, i));
            /* the place is of another address: nothing */
            block(WBLK2_MAGIC_VALUE, far + 1u, all, 3u, names);
            for (i = 0; i < WS_DATA_WORDS; i++)
                hold(x_zeroed(far, 0u, i) == 0u, "x_zeroed, another address", far, i, x_zeroed(far, 0u, i));
        }
        /* never any bit but bit 17, whatever is named: every bit of every word named in turn */
        far = 0x0080010bu;
        for (i = 0; i < WS_DATA_WORDS; i++)
            for (bit = 0; bit < 32u; bit++) {
                uint32_t one[1][2], got;
                one[0][0] = i; one[0][1] = 0xFFFFFFFFu;
                names[0] = i << 8 | bit; names[1] = names[2] = NAME_NONE;
                block(WBLK2_MAGIC_VALUE, far, (const uint32_t (*)[2])one, 1u, names);
                got = x_zeroed(far, 0u, i);
                hold(got == ((is_ten(i) && bit == 17u) ? 1u << 17 : 0u), "x_zeroed, every bit in turn", i, bit, got);
            }
    }
    printf("%lu questions, %lu wrong\n", asked, wrong);
    return wrong ? 1 : 0;
}
