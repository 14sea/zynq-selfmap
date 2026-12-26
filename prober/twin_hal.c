/* zynq-selfmap prober — the host twin: the hardware doors of sm.h against a small model of DEVCFG and the
 * configuration engine. The model is an assumption about the device, pinned only where zynq-psmap observed
 * it (a 101-word zero pad, then the frame). It exists to exercise the prober's logic, not to stand in for
 * silicon. Every register access is logged; anything the model sees that a read-only stage must never do is
 * logged as VIOLATION.
 *
 *   twin gen <far-hex>                      print the readback stream and the cleanup stream
 *   twin genframes <far-hex> <n>            print the stream reading n frames (0: the pad alone; 15: no read), and the FAR-register read stream
 *   twin genreg <n>                         print the stream that reads one word of register n (0 FAR, 1 IDCODE, 2 CTL0, 3 STAT, 4 COR0, 5 COR1)
 *   twin guard <lo> <hi> <max> <w0> <w1>..  run the guard on a stream; print its return value
 *   twin run <frames.txt> <params.txt> <result.bin>   run S1a; SM_FAULT selects injected faults
 *
 * Faults (comma separated; N counts DMA commands, R counts read commands, both from 1):
 *   ctrl lpbk nodone dcache stale   a gate or the stale-status check fails
 *   err@N timeout@N                 command N ends with an error bit / never completes
 *   drop@N dropafter@N              PCFG_DONE falls during command N / between command N and the next
 *   short@R padnz@R flip@R flip3@R  frame read R delivers 150 words (half, if it asked for fewer) / a nonzero pad word / one flipped bit in its first / third frame
 *   farshort@K farflip@K            FAR-register read K delivers nothing / a changed value
 * SM_FAR_RULE=skip makes the FAR register end one frame further than the last frame delivered (the pad counted);
 * the default leaves it at the next unread frame. S1b.0 found the board to do the former for reads of one and of
 * three frames. SM_FAR_RULE=skipdata counts the pad only when a frame follows it: after the pad alone the
 * register has not moved. What the device does after the pad alone is what S1b.0b is to find out.
 * SM_SUCC=a:b,c:d (hex) says which address follows which where it is not simply the next number: the end of a
 * column, an address that names itself, a step backwards. What the device does at a column end is what S1b.1
 * is to find out; the tests give the model several answers.
 * SM_SHOWS=p:v,q:w (hex) says what the address register reads at a position where that is not the position's own
 * number. With SM_SUCC it models places the device passes through that have no address of their own (S1b.2 on the
 * board, run 30: after the last frame of the row the register stood still for a step): give such a place any number
 * no frame has, put it into the chain of successors, and say here what the register shows there. A frame may be
 * given for it like for any other. How many such places there are, and what a read delivers there, is what S1b.2b
 * is to find out; the tests give the model several answers.
 *
 * S2.0 and S2.1 (docs/s2_plan.md). The engine answers a one-word read of IDCODE, CTL0 and STAT as well, and since
 * S3.0 (docs/s3_plan.md) of COR0; what they hold is SM_CREG=idcode:V,ctl0:V,stat:V,cor0:V (hex), each with a default
 * of its own. IDCODE's and CTL0's are the words the board read (they are known answers); STAT's is made up; COR0's
 * is the word the board read under two designs on 2026-11-29 with bits 28 to 31 set — bits UG470's table has reserved
 * and the board read as zero — so that a result of the twin says of itself, in the judge's own words, that bits are
 * set which the table does not name, and is not taken for a board's (docs/s3_plan.md, sections 15 and 17). The fields
 * that mean something are the device's: SINGLE clear. The four SLCR words stage 7 looks at can be
 * read, and the eight registers of the probe design s2a: a scratch register, a counter, a LUT RAM of 64 x 4 bits
 * written through an address and a data register, four shift registers of 32 bits whose outputs can be read, and
 * the design's count of writes and shifts. This is the design as its source describes it, not the board.
 * More faults:
 *   seu                              SEU_EN is set in devcfg.CTRL
 *   lvl fpgarst fclk pll             one of the four SLCR words is not what the board has
 *   statmoves                        the STAT register reads differently every time
 *   regdisturbs                      after a read of a register other than FAR, every frame delivered has a bit changed
 *   plid scratchstuck countstuck     the identification register reads another word / one bit of the scratch
 *                                    register never sets / the counter stands still
 *   ramstuck ramwild                 one bit of the RAM never sets / a write also changes the address above
 *   srlmoves plcount                 the shift registers' outputs change between reads / the count of writes is one off
 *
 * S2.2 (docs/s2_plan.md, section 19). The list of reads stage 8 makes is SM_LIST=<file> (hex words), put where the
 * host puts it. SM_RAMMAP=<file> says where cells of the design's RAM show in configuration memory: a line for each
 * place — the RAM's address, which of its four memories, the frame address (hex), the word, the bit, and 1 if the
 * place shows the cell inverted. A frame read then delivers, at each such place, what the cell holds at that moment.
 * Where the cells lie on the device nobody here knows; the tests give the model several answers, and none.
 * SM_SRLMAP=<file> says the same of the shift registers' outputs (S2.4, section 37): a line for each place — the
 * output's address, which of the four registers, the frame address (hex), the word, the bit, and 1 if inverted. A
 * frame read then delivers, at each such place, what that output holds at that moment. An output may have several
 * places, or none. A register named 4 to 7 is a place that shows, of register 0 to 3, what was last shifted into it —
 * its first output — and a zero as long as nothing has been shifted in, whatever the register was loaded with.
 * More faults:
 *   masked                           no place follows its cell: every frame reads as the file of frames has it
 *   ramdisturb@R                     frame read R changes a cell of the RAM
 *   bit5@R bit5stays                 frame read R leaves bit 5 of INT_STS set / a write that clears it does not
 *   lateerr@D latedrop@D             command D completes, and once a status read has shown it done an error bit
 *                                    appears in INT_STS / PCFG_DONE goes one status read after that. Nothing of
 *                                    either shows in any status the transfer itself was judged by
 *   clearerr                         a write that clears bit 5 raises an error bit
 *   donestays                        a write to INT_STS does not clear D_P_DONE
 *   preclear@D                       an error bit appears just before the write to INT_STS that begins command D:
 *                                    after every status read made before it
 *
 * S2.3 (docs/s2_plan.md, section 29). The list of accesses stage 9 makes is SM_ACC=<file> (hex words, two an entry),
 * put where the host puts it. A write to the shift registers' data shifts them, as in the design; it is logged as a
 * VIOLATION — no set of S2.3 allows it — unless SM_SHIFTS=allowed says the test means it.
 *
 * S2.5 (docs/s2_plan.md, sections 45 and 46). SM_DESIGN=s2b puts the second probe design behind the eight offsets:
 * LUT RAM at 110 sites, four memories of 64 each; 0x04 the site (bits 6..0) and whether a write goes to every site
 * (bit 8); 0x0c the address; 0x10 the data — a write into the site named or into every site, a read the four outputs
 * of the site named; 0x14 nothing; 0x18, read only, over all sites at the address set and for each memory k: bit k a
 * site holds a one, bit 4+k every site does, bit 8+k the parity; 0x1c the count of writes. SM_BINIT=<file> is what
 * the memories are loaded with: 440 words of 64 bits (hex), memory k of site s the (4 s + k)-th, bit a the content of
 * address a; without it they are loaded with zero. SM_BMAP=<file> says where cells show in configuration memory: a
 * line for each place — the site, the address, the memory, the frame address (hex), the word, the bit, and 1 if
 * inverted. A write to anything but the site, the address and the data is logged as a VIOLATION. Faults of this
 * design:
 *   bstuck                           one cell (site 5, memory 2, address 5) never takes a one
 *   bmiss                            a write to every site does not reach site 7
 *   bdisturb@R                       frame read R changes a cell (site 3, memory 1, address 9)
 *
 * S3.1 (docs/s3_plan.md, sections 6 and 17). SM_DESIGN=s3a puts the third probe design behind the eight offsets: 0x04
 * a scratch register; 0x08 the counter, which stands while the stop is set; 0x0c the stop (bit 0); 0x10 the eight
 * probes — a write loads them, a read gives them; before any write they hold 0x69, what the design gives them as
 * initial values; 0x14 nothing; 0x18 the capture — a write is one pulse on CAP and counted, a read gives zero; 0x1c
 * the count of loads (low half) and of pulses (high half). A write to 0x14 is logged as a VIOLATION.
 * What a capture does to configuration memory is made up, as far as S3.1 to S3.3 need it. SM_FFMAP=<file> says
 * where a flip-flop of the design shows: a line for each place — the flip-flop, the frame address (hex), the word, the
 * bit, and 1 if inverted. The flip-flops: 0 to 7 the probes; 8 the stop; 9 to 15 one that holds one at every capture;
 * 16 to 47 the counter's bits; 48 to 63 the bits of the count of loads; 64 to 79 those of the count of pulses; 80 one
 * that holds one where probes 0 and 1 both do, and belongs to neither (S3.3). Before
 * the first capture that takes, a place delivers its flip-flop's initial value — a probe's bit of 0x69, zero for every
 * other; after it, what the flip-flop held at the last capture that took. If COR0 has bit 23 set (SM_CREG), only the
 * first capture takes: nothing here sends RCAP. Where such cells lie on the device nobody here knows. Faults of this
 * design:
 *   probesinit                       the probes hold 0x68 before anything is written
 *   capdisturbs capmoves             a capture changes probe 4 / moves the stopped counter
 *   capuncounted                     the design does not count a capture
 *   caperr capdrop                   a capture leaves an error bit in INT_STS / takes PCFG_DONE away
 *   capctl0                          after a capture CTL0 reads otherwise
 *   nostop                           the counter goes on although the stop is set
 *   capnone caponce                  no capture takes / only the first does, whatever COR0 says
 *
 * S3.4 (docs/s3_plan.md, sections 41 to 44). SM_DESIGN=s3b puts the fourth probe design behind the eight offsets:
 * 222 sites of eight flip-flops. 0x04, 0x08 and 0x0c as in s3a. A write of 0x10 is one operation — bits 10 to 8
 * which, bits 7 to 0 its argument, the bits above zero: 0 every site takes the byte; 1 each probe takes bit j of its
 * number, 8 s + k, and 2 the opposite of it (j below 11); 3 each site takes its initial value again; 4 the kinds are
 * driven: a site of kind 0 or 2 (FDRE, FDCE) holds zero after it and one of kind 1 or 3 (FDSE, FDPE) 0xff. The kind
 * of site s is s mod 4, and site 110 is of kind 0. Any other word is no operation: nothing moves, nothing is
 * counted, and bit 30 of the read stays set. A read of 0x10: bits 7 to 0 the OR over all sites by position, 15 to 8
 * the AND, 23 to 16 the parity, bit 31 that a probe did not hold what an operation named for it. 0x18 the capture,
 * 0x1c the count of operations (low half) and of pulses (high half). Before any write site s holds the low byte of
 * the word s2b loads memory s + 1 with, and site 110 holds 0x69.
 * SM_DMAP=<file> says where a flip-flop of that design shows, a line a place as SM_FFMAP's. The flip-flops: 0 to
 * 1775 the probes, 8 s + k; 1776 the stop; 1777 to 1783 one that holds one at every capture; 1784 to 1815 the
 * counter's bits; 1816 to 1831 the bits of the count of operations; 1832 to 1847 those of the count of pulses; 1848
 * and 1849 bits 31 and 30 of the read; 1850 one that holds zero at every capture (the design has 222 of them); 1851
 * one that holds one where probes 0 and 1 both do, and belongs to neither. Before the first capture that takes, a
 * place delivers its flip-flop's initial value; after it, what the flip-flop held at the last capture that took.
 * Faults of this design, with those of a capture above (capdisturbs changes probe 4 of site 0):
 *   probesinit                       site 0 holds another byte before anything is written
 *   dstuck                           probe 2 of site 77 takes nothing that is written, and the design says so (bit 31)
 *   dkind                            driven, the sites of kind 2 stay as they were
 *
 * S5 (docs/s5_plan.md, sections 4 and 11). SM_DESIGN=s5a puts the fifth probe design behind the eight offsets: 512
 * LUTs of 64 cells, which user logic cannot change — what they hold comes with the design, and a write sets a cell
 * (S5.4). 0x04 which 32 of them a read of 0x10 answers for (bits 3..0); 0x0c the address, six bits, of them all; 0x10,
 * read only, the outputs of the LUTs 32 x word + 31 .. 32 x word there; 0x18, read only, over all 512 there: bit 0 one
 * gives a one, bit 1 every one does, bit 2 the parity; 0x14 and 0x1c nothing. SM_EINIT=<file> is what they hold: 512
 * words of 64 bits (hex), bit a the content of address a; without it, zero. SM_EMAP=<file> says what shows in
 * configuration memory, a line for each place: the frame address (hex), the word, the bit, 1 if inverted, how many cells
 * the place hangs on, and their numbers (64 x LUT + address). A place delivers the sum of its cells, without carry: with
 * one cell it is that cell's; with many it is what a check bit over them would be. A write to anything but 0x04 and 0x0c
 * is logged as a VIOLATION. Faults of this
 * design:
 *   estuck                           the output of LUT 77 reads one at every address
 *   edisturb@R                       frame read R changes a cell (LUT 5, address 9; under s5b address 0)
 *
 * BRAM (docs/bram_plan.md, sections 3 and 11). SM_DESIGN=bram_a puts the probe design of the block RAMs behind the
 * eight offsets (pl/bram_a/design.json): memories of 36-bit words that one command fills with one of 44 contents and
 * another holds to one, a word read alone, a sweep that goes on while frames are read. SM_BRAM="sites words" says how
 * many memories it has and of how many words (60 and 1024 unless said: a test's device is small). They are loaded
 * with content 24. SM_GMAP names a file of places, a line each — "far word bit inverted n" and then the numbers of n
 * cells (site << 16 | address << 6 | bit): the place delivers the sum, without carry, of those cells. A write to
 * anything but 0x04 and 0x0c is logged as a VIOLATION. Faults of this design:
 *   ginit                            a word is loaded with something else than content 24
 *   gnofill                          a fill writes nothing
 *   gliar                            the checker calls every memory alike: no word differs, the signature is the content's
 *   gdisturb@R gmoved@R              frame read R changes a cell (site 0, address 2, bit 7) / moves an output
 *   gsweep@R                         frame read R, with the sweep going: the design's own reads find three words unlike
 *   masked                           no place of the design shows in a frame
 *   plid plflip@K countstuck         as under s2a
 * BRAM.5 (docs/bram_plan.md, sections 23 to 25). SM_DESIGN=bram_b puts the second design of the block RAMs behind the
 * eight offsets (pl/bram_b/design.json): memories of 18-bit words through their port A, read as well through a port B
 * of 1, 2, 4 or 9 bits by the half's number modulo 4; the commands of bram_a, a check through port B, a word of the
 * host's written to the word WORD names; a record of the outputs that moved, half by half and port by port, and a
 * log of the first 64 events. SM_BRAM="halves words" as under bram_a (120 and 1024 unless said). SM_HMAP names the
 * file of places, as SM_GMAP, the numbers of the cells half << 15 | address << 5 | bit.
 *   SM_HCHECK names a made-up check of a frame's content (BRAM.10): 3,232 numbers in hexadecimal, one for each place
 *   of a frame in the order 32 x word + bit. A read that delivers a frame with a place of this design is followed by
 *   bit 5 where the numbers of the frame's ones, added without carry, are not zero. Without it no such rule.
 *   What a read of frames does to the outputs is made up after what the board showed under bram_a (sections 15 to
 *   21): with the memories' clock going and no sweep, port A of every half that has a place in a frame read then
 *   shows the word of the last such place; where that is not what it showed, the output moved. Port B stays.
 * A write to anything but 0x04, 0x0c, 0x10 and 0x14 is logged as a VIOLATION. Faults of this design:
 *   hinit                            a word is loaded with something else than content 24
 *   hnofill hnoput                   a fill writes nothing / the host's word is not written
 *   hliar                            the checker calls every memory alike through either port
 *   hbwide                           port B of a half of 9 bits gives the other parity bit
 *   hdisturb@R                       frame read R changes a cell (half 0, address 2, bit 7)
 *   hmoved@R                         frame read R moves port A of half 1, whatever frames it reads
 *   hmovesb                          port B moves as port A does
 *   hstays                           no output moves, whatever is read
 *   hshows                           an output that moves shows a word that is no word of its memory's content
 *   hsweep@R                         frame read R, with the sweep going: the design's own reads find three words unlike
 *   masked plid plflip@K countstuck  as under bram_a
 * S5.6 (docs/s5_plan.md, sections 21 and 22). SM_DESIGN=s5b puts the sixth probe design behind the eight offsets: 64
 * LUTs of 64 cells, whose six inputs hang on one another and on the six bits of the address register. 0x04 which 32
 * of the outputs a read of 0x10 answers for (bit 0); 0x0c the address register; 0x10, read only, the outputs of the
 * LUTs 32 x word + 31 .. 32 x word; 0x14 the number of a LUT, and read: that LUT's output in bit 31 over the number;
 * 0x18 and 0x1c, read only, the die's number, low 32 bits and high 25 under a bit that says it is in (SM_DNA=<hex>;
 * without it a number that is no board's). SM_FNETS=<file> is what the inputs hang on, 384 words, the six inputs of
 * LUT 0 first: r<i> a bit of the register, l<x> the output of LUT x, z nothing (it reads zero); without the file
 * input j hangs on bit j. Nets that go round are refused. SM_EINIT is 64 words here, and SM_EMAP and a write are as
 * under s5a. A write to anything but 0x04, 0x0c and 0x14 is logged as a VIOLATION. Faults of this design:
 *   fstuck                           the output of LUT 13 is one whatever its inputs
 *   fdna                             the die's number is never said to be in
 *
 * S4 (docs/s4_plan.md, sections 6 and 14). The engine answers a one-word read of COR1 (SM_CREG=…,cor1:V); its default,
 * F0000000, is bits UG470's table has reserved, so that no result of the twin is taken for a board's by it; RBCRC_EN is
 * clear. `twin genwrite <id-hex> <far-hex>` prints the words of a write that stand before the two frames, and those
 * after them; `twin guardwrite <id-hex> <far-hex> <w0> <w1>..` runs the write guard on a stream. The write block of
 * stage 10 is SM_WBLK=<file> (hex words), put where the host puts it.
 * A write is modelled, in stage 10 and in no other (in any other it is a VIOLATION and nothing is written): after RCRC,
 * an IDCODE word that is the device's but for its four highest bits, and WCFG, the frames of an FDRI write but the
 * last are written from the address in the register on — the last one stays in the frame buffer, which is general
 * knowledge of the family and an assumption here. (S4.4e, round 2, asks the board, with a stream whose second frame
 * has one bit turned over: docs/s4_plan.md, section 68. The twin gives either answer — this one, and with `wpad` the
 * other.) A written bit that is a place of the RAM (SM_RAMMAP) or of a shift register's output (SM_SRLMAP, registers
 * 0 to 3) sets that cell; every other bit is kept and read back. An IDCODE word that is not the device's sets
 * ID_ERROR in STAT and the frames are not written. Under s2b (S5.5, docs/s5_plan.md) the same of its cells (SM_BMAP), and
 * under s5a (S5.4) of its (SM_EMAP), a place of one cell setting that cell; under bram_b (BRAM.11, docs/bram_plan.md,
 * sections 39 and 40) of its (SM_HMAP), the same; with
 * SM_BIT5=rule a frame with cells of s2b raises bit 5 where they hold neither all zero nor all one, which is how S2.5
 * read them. Faults, K the number of the
 * write, from 1:
 *   wignored@K                       nothing is written
 *   wdeaf@K                          the frames are written and read back as written, and no cell of the RAM follows: from
 *                                    then on a place of the RAM in such a frame reads what was written there and not what
 *                                    its cell holds, until a later write that the cells do follow (S4.2, sections 24 and 25)
 *   wpad@K                           the last frame of the data is written too, to the address after the others
 *   wstray@K                         the last frame of the data is written too, to the address one below the first: a second
 *                                    frame that went astray (S4.3, docs/s4_plan.md, section 31)
 *   wother@K wnext@K wfar@K          a bit of the frame written / of the frame after it / of the frame two after that changes with it
 *   wram@K wsrl@K wcount@K           a cell of the RAM (s2b: of site 7; s5a: address 9 of LUT 5; s5b: address 0 of LUT 5; bram_b: bit 5 of address 3 of half 1) / an output of a shift register changes / the design's count of writes moves
 *   wstat@K winit@K wbit5@K          STAT reads otherwise afterwards / INT_STS records a falling edge of INIT / bit 5 of INT_STS shows
 *   werr@K wdrop@K wtimeout@K        the transfer ends with an error bit / takes PCFG_DONE away / never completes
 *   wctl0@K                          CTL0 reads otherwise afterwards
 *   wreset@K                         the design begins again: its counter from zero, and nothing else of it changes
 *   wgone@K                          once the buffer of write K is built, INT_STS reads zero: the transfer is never queued
 *   wbuf@I                           word I of the buffer a write is built in holds a bit other than what was written to it
 *   blkfar blkflip                   once a transfer has been made, the write block's first entry reads another address (the next) /
 *                                    another flip (word 3, bit 5): the block changed after the prober held it to its form
 *   blkbit blkn                      the same, and the first entry's flip names word 3 and a bit that is none (40) / the
 *                                    block says it has 4096 entries
 *   blkname                          the same, and the first entry's first name (a block of the second form: S4.4e, round 2,
 *                                    docs/s4_plan.md, section 69) reads word 3, bit 16 of the frame after — the bit `wnext`
 *                                    changes — which no place of a test's block lets be named
 *   accmark@I accoff@I               once a transfer has been made, entry I of the list of accesses reads as a write mark
 *   accentry@I accbeyond@I           of the block's entry 0 / such a mark with an offset / one that names entry 7 / entry 200:
 *                                    the list changed after the prober held it to its form
 *   flip2@R                          frame read R delivers one flipped bit in its second frame
 *   plflip@N                         read N of a register of the design (from 1; s2a) gives a bit other than it holds
 * SM_BIT5=rule (S4.3): bit 5 of INT_STS shows where the board showed it in S2.2 and S4.2, and nowhere else — after a
 * read of frames that takes in a frame with a place of a shift register's output (SM_SRLMAP), or a frame of which a bit
 * stands changed by a write: for every frame the twin keeps which bits the writes have turned over, and a bit turned
 * over twice stands as it was. What raises the bit on the device is not established; this is what was seen, as a model.
 * SM_QUIET4=<file> (S4.4b), with SM_BIT5=rule: a line for each set of four places of a frame — four pairs, word and
 * bit, decimal — that the run of the fours read quiet when just those four stood other than loaded. A frame whose
 * bits standing changed by writes are whole sets of these, and nothing else, does not raise the bit.
 * S4.4c and S4.4d (docs/s4_plan.md, section 49): a write to a place of a shift register's output. What the device does
 * there is not known when this is written; the twin can be told each of the outcomes section 49 names, and none of them
 * is a claim about the device. SM_SRLW=<word>,<word>.. says what a write that turns such a place over does:
 *   (nothing said)                   the output the place is of turns over, every place of that output with it, and at
 *                                    the next shift what was written moves on with the register — the twin as it was
 *   unkept                           nothing: the place reads as before (reading C is not what was sent)
 *   inverted:unkept                  the same, of a place that reads its output inverted and of no other — what the board
 *                                    showed of the two such places S4.4c wrote (docs/s4_plan.md, section 61), as a model
 *   alone                            the place turns over and no other place of its output does
 *   out:none|next|before|other       which output the design then reads turned: none; the next of the register; the one
 *                                    before it; the same output of the register after it. Without it: the place's own
 *   shift:same|nowhere               after the next shift what was written shows at the same output / at none. Without
 *                                    it: at the next output of the register
 * Whatever is said, a shift ends it: every place then reads what its output holds, as S2.4 found them.
 * With SM_BIT5=rule, once the registers have been shifted, a frame with places of the shift registers raises bit 5
 * where some of those places, and not all, read other than they do with every output zero, and not otherwise: with
 * nothing shifted it raises it at every read, as before. So it is quiet with every output zero and with every output
 * one (S4.4e, docs/s4_plan.md, section 63: the board read such frames quiet in both). That is a model of the rule
 * proposed in section 49 and of nothing more: the board read such frames quiet in the code states as well, which
 * this does not give.
 *
 * BRAM.15 (docs/bram_plan.md, sections 48 and 51).
 * The barrier (hal_sync) is a door of its own. The twin counts the times it is passed and says the count at the end
 * (SYNCS); and it holds the order: a transfer queued with a store to memory made since the last barrier, and a word
 * of memory read after a transfer was queued with no barrier passed since, are each a VIOLATION.
 * The control word of the L2 cache can be read: it reads zero, and with the fault `l2` it reads the cache on.
 * The write block may be of the third form (720 words). More faults:
 *   listlong@K listout@K             once a transfer has been made, word K of the list of reads (from 0) reads with a
 *                                    count of four frames / with an address that is the highest there is: the list
 *                                    changed after the prober held it to its form
 *   blktwice                         once a transfer has been made, the first entry's second name reads what its first
 *                                    does (a block of the third form)
 *   parother parcor1                 once a transfer has been made, the run's word of what it may write reads without
 *                                    the bit that lets a bit be sent other than it reads / the run's word for COR1 reads
 *                                    with RBCRC_EN: the block of parameters changed after the prober held it
 * SM_HGATE=<file>, under bram_b: what a write to a frame of that design's cells needs — made up after what the board
 * showed on 2026-12-26 (section 47), with room for what it has not shown. A line for each gate, six numbers in
 * decimal: the word and the bit of the gate; what the gate reads (whatever was sent there); what it must be sent as
 * for a cell behind it to take the frame; and the first and the last position, 32 x word + bit, of the cells behind
 * it. A cell behind several gates takes a frame where every one of them was sent as it must be; a cell behind none
 * takes every frame, as without the file. Where a cell does not take it, it holds what it held and its place reads
 * that. The file's gates are those of every frame written under that design.
 *
 * SM_DIRTY=1 (review of 5936a8e): memory holds something when the prober starts, as on a board, where the result of
 * the run before lies where this run's will. Every word then holds a word of its own, and a result that takes in a
 * word neither the prober nor the engine wrote in this run is not written out: the twin says STALE and ends with 4.
 * Which words were written is kept, not read off what they hold: a frame may hold any word, also the one that lay
 * there (review of ce77a49).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sm.h"

#define DDR_BASE   0x10000000u
#define DDR_WORDS  0x00140000u                         /* 5 MiB: the prober's four areas, and since S4 the buffer of a write above them (WR_BUF) */
#define DIRTY(i)   (0xD1E70000u | ((uint32_t)(i) & 0xFFFFu))   /* SM_DIRTY: what a word holds that nothing has written */
static uint32_t ddr[DDR_WORDS];
static unsigned char wrote[DDR_WORDS];                    /* SM_DIRTY: the words the prober or the engine has written in this run */
static uint32_t reg_ctrl = 0x4E00E07Fu, reg_mctrl = 0x30800100u, reg_sts = 0x50021004u, reg_status = 0x40000A30u;
static uint32_t dma_src, dma_dst, dma_slen, sctlr = 0x08C51879u;   /* data cache off, as after U-Boot's `dcache off` */
static unsigned n_dma, n_read_dma, n_far_read; static int done_pending, drop_on_next_clear, late_err, late_drop, far_skips, far_skips_data_only;
static char uart[4096]; static unsigned uart_n;

/* frames */
#define MAX_FRAMES 640
static uint32_t f_far[MAX_FRAMES], f_words[MAX_FRAMES][FRAME_WORDS]; static unsigned n_frames;
static uint32_t f_turned[MAX_FRAMES][FRAME_WORDS];        /* S4.3, SM_BIT5=rule: the bits of a frame that stand changed by writes */
static int bit5_rule, bit5_due;
#define MAX_QUIET4 32
static struct { uint32_t word[4], bit[4]; } quiet4[MAX_QUIET4]; static unsigned n_quiet4;   /* SM_QUIET4: the sets of four said quiet */

/* engine */
static int synced, rcfg; static uint32_t far_reg;
static uint32_t succ_from[96], succ_to[96]; static unsigned n_succ;
static uint32_t succ(uint32_t f)
{
    unsigned i;
    for (i = 0; i < n_succ; i++) if (succ_from[i] == f) return succ_to[i];
    return f + 1u;
}
static uint32_t shows_at[32], shows_what[32]; static unsigned n_shows;
static uint32_t shows(uint32_t position)
{
    unsigned i;
    for (i = 0; i < n_shows; i++) if (shows_at[i] == position) return shows_what[i];
    return position;
}
static uint32_t queue[4096]; static unsigned q_n, q_at;

/* configuration registers a read-only stage may read one word of, beside FAR (S2.0) */
static uint32_t creg_idcode = 0x13722093u, creg_ctl0 = 0x00000501u, creg_stat = 0x401079FCu, creg_cor0 = 0xF2003FE5u, creg_cor1 = 0xF0000000u;
static int stage10, wcfg, id_ok; static unsigned n_w, n_built, n_pl_rd, last_reg = 0xFFFFu;      /* S4: the write, and the number of the last one */
static unsigned n_stat_reads; static int disturbed;

/* the PS side of the PL, and the probe design s2a */
static uint32_t slcr_word[N_SLCR] = { 0x0000000Fu, 0x00000000u, 0x00400800u, 0x0000003Fu };
static uint32_t pl_scratch, pl_count = 0x00010000u, pl_ram_addr, pl_srl_addr, pl_ram[RAM_DEPTH], pl_srl[SRL_DEPTH];
static uint32_t pl_ram_writes, pl_srl_shifts; static unsigned n_srl_reads; static int shifts_allowed;
/* S4.4c, SM_SRLW: what a write to a place of a shift register's output does, until the next shift */
static int srlw_unkept, srlw_inv_unkept, srlw_alone, srlw_out, srlw_shift;   /* out: 0 the place's own, 1 none, 2 the next, 3 the one before, 4 another register's; shift: 0 next, 1 same, 2 nowhere */
static uint32_t srl_w[SRL_DEPTH], srl_o[SRL_DEPTH];         /* per output, bit k register k: whose place a write turned over; which the design reads turned by a write */
/* where cells of the RAM show in configuration memory (SM_RAMMAP) */
#define MAX_PLACES 1024
static struct { uint32_t addr, mem, far, word, bit, inv; } place[MAX_PLACES]; static unsigned n_places;
static unsigned char place_deaf[MAX_PLACES], place_shows[MAX_PLACES];        /* S4.2, the fault wdeaf: a place that reads what was written to it, not its cell */
static struct { uint32_t addr, mem, far, word, bit, inv; } srl_place[MAX_PLACES]; static unsigned n_srl_places;   /* SM_SRLMAP: the shift registers' */
static unsigned char srl_px[MAX_PLACES];                                     /* S4.4c: a place that reads the other way than its output gives, until the next shift */
#define PL_ID_WORD 0x53324131u                         /* "S2A1": what pl/s2a answers with */
/* the second probe design, s2b (SM_DESIGN=s2b): RAM at B_SITES sites behind the same offsets */
#define B_ID_WORD  0x53324231u                         /* "S2B1" */
#define B_SITES    110u
#define B_SITE_REG 0x04u
#define B_CHECK    0x18u
#define MAX_BPLACES 40000u
static int design_b; static uint32_t b_site, b_ram[B_SITES][RAM_DEPTH];
static struct bplace { uint32_t far, site, addr, mem, word, bit, inv; } b_place[MAX_BPLACES]; static unsigned n_bplaces;
static unsigned char b_deaf[MAX_BPLACES], b_shows[MAX_BPLACES];               /* S5.5, the fault wdeaf: as place_deaf and place_shows */
/* the third probe design, s3a (SM_DESIGN=s3a): eight flip-flops and the capture primitive behind the same offsets */
#define C_ID_WORD  0x53334131u                         /* "S3A1" */
#define C_PROBES_INIT 0x69u                            /* what pl/s3a gives the eight probes as initial values */
#define C_STOP     0x0Cu
#define C_PROBES   0x10u
#define C_NONE     0x14u
#define C_CAPTURE  0x18u
#define C_COUNTS   0x1Cu
#define MAX_FFPLACES 64u
static int design_c; static uint32_t c_probes = C_PROBES_INIT, c_stop, c_loads, c_caps, c_taken, c_captured;
static uint32_t c_cap_stop, c_cap_count, c_cap_loads, c_cap_caps;             /* what the other flip-flops held at the last capture that took */
#define FF_KINDS 81u
static struct { uint32_t probe, far, word, bit, inv; } ff_place[MAX_FFPLACES]; static unsigned n_ff_places;   /* SM_FFMAP */
/* the fourth probe design, s3b (SM_DESIGN=s3b): 222 sites of eight flip-flops, of four kinds, behind the same offsets */
#define D_ID_WORD  0x53334231u                         /* "S3B1" */
#define D_SITES    222u
#define D_AS_S3A   110u                                /* the site s3a had: kind 0, initial values 0x69 */
#define D_CODE_BITS 11u                                /* a probe's number has eleven bits */
#define D_PROBES   (8u * D_SITES)
#define D_FF_KINDS (D_PROBES + 76u)
#define MAX_DPLACES 8192u
static int design_d; static uint32_t d_probes[D_SITES], d_init[D_SITES], d_captured[D_SITES];
static uint32_t d_differed, d_no_operation, d_ops, d_caps, d_taken;
static uint32_t d_cap_stop, d_cap_count, d_cap_ops, d_cap_caps, d_cap_differed, d_cap_no_operation;
static struct dplace { uint32_t far, ff, word, bit, inv; } d_place[MAX_DPLACES]; static unsigned n_dplaces;       /* SM_DMAP, in the order of their frames */
static int d_by_far(const void *x, const void *y)
{
    const struct dplace *a = x, *b = y;
    return a->far < b->far ? -1 : a->far > b->far;
}
static uint32_t d_kind(uint32_t s) { return s == D_AS_S3A ? 0u : s & 3u; }
static int by_far(const void *x, const void *y)
{
    const struct bplace *a = x, *b = y;
    return a->far < b->far ? -1 : a->far > b->far;
}

/* An access nobody may make is logged as a VIOLATION and the run goes on, so that a test sees what else happened. A
 * program that makes them without end is stopped: the twin ends with a code, and whoever reads its output is not
 * given more of it than fits (2026-11-22: a mutant that walked past the end of its list printed until the machine
 * had no memory left). */
static unsigned n_wild;
static void wild(void)
{
    if (++n_wild > 1000u) {
        printf("VIOLATION more than 1000 accesses nobody may make: the twin stops here\n");
        fflush(stdout);
        exit(3);
    }
}

/* the fifth probe design, s5a (SM_DESIGN=s5a): 512 LUTs whose content comes with the design, behind the same offsets */
#define E_ID_WORD  0x53354131u                         /* "S5A1" */
#define E_LUTS     512u
#define E_WORDS    16u
#define E_DATA     0x10u
#define E_CHECK    0x18u
#define MAX_EPLACES 40000u
#define MAX_ECELLS  1000000u
static int design_e; static uint32_t e_word; static unsigned char e_cell[E_LUTS * RAM_DEPTH];
static struct eplace { uint32_t far, word, bit, inv, first, n; } e_place[MAX_EPLACES]; static unsigned n_eplaces;    /* SM_EMAP, in the order of their frames */
static uint16_t e_of[MAX_ECELLS]; static unsigned n_ecells;                   /* the cells the places hang on */
static unsigned char e_deaf[MAX_EPLACES], e_shows[MAX_EPLACES];               /* as place_deaf and place_shows, of the places of s5a */
static int e_by_far(const void *x, const void *y)
{
    const struct eplace *a = x, *b = y;
    return (a->far > b->far) - (a->far < b->far);
}

/* the sixth probe design, s5b (SM_DESIGN=s5b): 64 LUTs whose inputs hang on one another and on the address register.
   Its cells are the first 64 x 64 of e_cell, and its places those of SM_EMAP. */
#define F_ID_WORD  0x53354231u                         /* "S5B1" */
#define F_LUTS     64u
#define F_INPUTS   6u
#define F_NOTHING  6u                                  /* an input that hangs on nothing */
#define F_ONE      0x14u
#define F_DNA_LOW  0x18u
#define F_DNA_HIGH 0x1cu
static int design_f; static uint32_t f_one;
static unsigned char f_on[F_LUTS][F_INPUTS];           /* 0 to 5 a bit of the register, F_NOTHING, or F_LUTS + x: the output of LUT x */
static unsigned char f_order[F_LUTS], f_out[F_LUTS];   /* the LUTs, each after all that feed it; what they give now */
static uint32_t f_dna_low = 0x4E495754u, f_dna_high = 0x00545749u;            /* "TWIN": no board's number */
/* the design of the block RAMs, bram_a (SM_DESIGN=bram_a): memories filled and checked by the design itself */
#define G_ID_WORD   0x42524131u                        /* "BRA1" */
#define G_COMMAND   0x04u
#define G_WORD      0x0cu
#define G_DATA      0x10u
#define G_PARITY    0x14u
#define G_SIGNATURE 0x18u
#define G_OTHER     0x1cu
#define G_SITES     64u
#define G_WORDS     1024u
#define G_WIDTH     36u
#define G_CONTENTS  44u
#define G_M36       0xFFFFFFFFFull
#define MAX_GPLACES 40000u
#define MAX_GCELLS  1000000u
static int design_g; static unsigned g_sites = 60u, g_words = G_WORDS;
static uint64_t g_mem[G_SITES][G_WORDS], g_one;
static uint32_t g_command, g_word, g_signature, g_differ, g_passes, g_moved, g_sweeping, g_sweep_k;
static struct gplace { uint32_t far, word, bit, inv, first, n; } g_place[MAX_GPLACES]; static unsigned n_gplaces;   /* SM_GMAP, in the order of their frames */
static uint32_t g_of[MAX_GCELLS]; static unsigned n_gcells;                   /* the cells the places hang on, by their numbers */
static int g_by_far(const void *x, const void *y)
{
    const struct gplace *a = x, *b = y;
    return (a->far > b->far) - (a->far < b->far);
}
/* what the word at address i of site s holds in content k (pl/bram_a/design.json, "contents" and "arithmetic") */
static uint64_t g_content(uint32_t k, uint32_t s, uint32_t i)
{
    static const struct { unsigned turn, down; uint64_t add; } round[4] =
        { { 7u, 11u, 0x7F4A7C159ull }, { 13u, 17u, 0xBF58476D1ull }, { 19u, 9u, 0x1CE4E5B94ull }, { 5u, 15u, 0x94D049BB1ull } };
    uint64_t x; unsigned r, b;
    if (k < 2u) return k ? G_M36 : 0ull;
    if (k < 8u) {                                       /* a digit that lies in the bit */
        for (x = 0ull, b = 0u; b < G_WIDTH; b++) x |= (uint64_t)((b >> (k - 2u)) & 1u) << b;
        return x;
    }
    if (k < 24u) return ((k < 18u ? i >> (k - 8u) : s >> (k - 18u)) & 1u) ? G_M36 : 0ull;
    x = ((uint64_t)(k - 24u) << 16 | (uint64_t)s << 10 | i) ^ 0x9E3779B97ull;
    for (r = 0u; r < 4u; r++) {
        x = (x + (((x << round[r].turn) | (x >> (G_WIDTH - round[r].turn))) & G_M36) + round[r].add) & G_M36;
        x ^= x >> round[r].down;
    }
    return x;
}
static uint32_t g_unlike(uint32_t k)
{
    uint32_t s, i, n = 0u;
    for (s = 0u; s < g_sites; s++) for (i = 0u; i < g_words; i++) n += g_mem[s][i] != g_content(k, s, i);
    return n;
}
static uint32_t g_sum(uint32_t k, int of_content)
{
    uint32_t s, i, sig = 0u;
    for (s = 0u; s < g_sites; s++)
        for (i = 0u; i < g_words; i++) {
            uint64_t w = of_content ? g_content(k, s, i) : g_mem[s][i];
            sig = ((sig << 5) | (sig >> 27)) + (uint32_t)w + (uint32_t)(w >> 32);
        }
    return sig;
}
/* the second design of the block RAMs, bram_b (SM_DESIGN=bram_b): memories of 18 Kb, two ports, a record of the outputs */
#define H_ID_WORD   0x42524231u                        /* "BRB1" */
#define H_HALVES    128u
#define H_WIDTH     18u
#define H_DATA      16u
#define H_M18       0x3FFFFu
#define H_LOG       64u
#define MAX_HPLACES 40000u
#define MAX_HCELLS  1000000u
static int design_h; static unsigned h_halves = 120u, h_words = G_WORDS;
static uint32_t h_mem[H_HALVES][G_WORDS], h_one, h_put;
static uint32_t h_command, h_word, h_signature, h_differ, h_passes, h_moved, h_sweeping, h_sweep_k;
static uint32_t h_out_a[H_HALVES], h_out_b[H_HALVES], h_held_a[H_HALVES], h_held_b[H_HALVES];   /* what the ports show; what the record last saw of them */
static uint32_t h_events, h_moved_a[4], h_moved_b[4], h_logged, h_log[H_LOG][3];
static uint32_t h_first; static unsigned h_frames;                            /* the frames of the last read: the first, and how many */
static struct gplace h_place[MAX_HPLACES]; static unsigned n_hplaces;         /* SM_HMAP, in the order of their frames */
static unsigned char h_deaf[MAX_HPLACES], h_shows[MAX_HPLACES];              /* the write side of bram_b, the fault wdeaf: as place_deaf and place_shows */
static uint32_t h_check[FRAME_WORDS * 32]; static int h_checked;              /* SM_HCHECK: a number for each place of a frame */
static uint32_t h_of[MAX_HCELLS]; static unsigned n_hcells;
#define MAX_HGATES 64
static struct { uint32_t word, bit, reads, takes, from, to; } h_gate[MAX_HGATES]; static unsigned n_hgates;   /* SM_HGATE */
/* does the cell at this place of a frame take the frame as it was sent: every gate it lies behind was sent as it must be */
static int h_takes(uint32_t word, uint32_t bit, const uint32_t *sent)
{
    unsigned g; uint32_t at = 32u * word + bit;
    for (g = 0; g < n_hgates; g++)
        if (at >= h_gate[g].from && at <= h_gate[g].to && ((sent[h_gate[g].word] >> h_gate[g].bit) & 1u) != h_gate[g].takes) return 0;
    return 1;
}
static void h_frames_read(unsigned r);                                       /* below, with the registers */
/* what the word at address i of half h holds in content k (pl/bram_b/design.json, "contents" and "arithmetic") */
static uint32_t h_content(uint32_t k, uint32_t h, uint32_t i)
{
    static const struct { unsigned turn, down; uint64_t add; } round[4] =
        { { 7u, 11u, 0x7F4A7C159ull }, { 13u, 17u, 0xBF58476D1ull }, { 19u, 9u, 0x1CE4E5B94ull }, { 5u, 15u, 0x94D049BB1ull } };
    uint64_t x; unsigned r, b; uint32_t w;
    if (k < 2u) return k ? H_M18 : 0u;
    if (k < 7u) {                                       /* a digit that lies in the bit */
        for (w = 0u, b = 0u; b < H_WIDTH; b++) w |= ((b >> (k - 2u)) & 1u) << b;
        return w;
    }
    if (k < 24u) return ((k < 17u ? i >> (k - 7u) : h >> (k - 17u)) & 1u) ? H_M18 : 0u;
    x = ((uint64_t)(k - 24u) << 17 | (uint64_t)h << 10 | i) ^ 0x9E3779B97ull;
    for (r = 0u; r < 4u; r++) {
        x = (x + (((x << round[r].turn) | (x >> (G_WIDTH - round[r].turn))) & G_M36) + round[r].add) & G_M36;
        x ^= x >> round[r].down;
    }
    return (uint32_t)(x ^ (x >> H_WIDTH)) & H_M18;
}
static unsigned h_width(uint32_t h) { static const unsigned width[4] = { 1u, 2u, 4u, 9u }; return width[h & 3u]; }
static unsigned h_step(uint32_t h) { return h_width(h) == 9u ? 8u : h_width(h); }   /* data bits of port A that a word of port B holds */
/* the word of port B of half h that holds data bit t of the word w of port A; at 9 bits its parity bit is bit 8 */
static uint32_t h_word_b(uint32_t h, uint32_t w, uint32_t t)
{
    unsigned width = h_width(h);
    if (width == 9u) return ((w >> (t & 8u)) & 0xFFu) | ((w >> (H_DATA + (t >> 3))) & 1u) << 8;
    return (w >> (t - t % width)) & ((1u << width) - 1u);
}
static uint32_t h_unlike(uint32_t k)
{
    uint32_t h, i, n = 0u;
    for (h = 0u; h < h_halves; h++) for (i = 0u; i < h_words; i++) n += h_mem[h][i] != h_content(k, h, i);
    return n;
}
static uint32_t h_sum(uint32_t k, int of_content)
{
    uint32_t h, i, sig = 0u;
    for (h = 0u; h < h_halves; h++)
        for (i = 0u; i < h_words; i++) {
            uint32_t w = of_content ? h_content(k, h, i) : h_mem[h][i];
            sig = ((sig << 5) | (sig >> 27)) + (w & 0xFFFFu) + (w >> H_DATA);
        }
    return sig;
}
static uint32_t h_unlike_b(uint32_t k)
{
    uint32_t h, i, t, n = 0u;
    for (h = 0u; h < h_halves; h++) for (i = 0u; i < h_words; i++) for (t = 0u; t < H_DATA; t += h_step(h))
        n += h_word_b(h, h_mem[h][i], t) != h_word_b(h, h_content(k, h, i), t);
    return n;
}
static uint32_t h_sum_b(uint32_t k, int of_content)
{
    uint32_t h, i, t, sig = 0u;
    for (h = 0u; h < h_halves; h++) for (i = 0u; i < h_words; i++) for (t = 0u; t < H_DATA; t += h_step(h))
        sig = ((sig << 5) | (sig >> 27)) + h_word_b(h, of_content ? h_content(k, h, i) : h_mem[h][i], t);
    return sig;
}
/* faults */
static const char *fault;
static int fault_at(const char *name, unsigned index)
{
    char key[64]; const char *p;
    if (!fault) return 0;
    snprintf(key, sizeof key, "%s@%u", name, index);
    for (p = strstr(fault, key); p; p = strstr(p + 1, key))                  /* a whole entry: "flip@5" is not inside "farflip@5" */
        if ((p == fault || p[-1] == ',') && (p[strlen(key)] == 0 || p[strlen(key)] == ','))
            return 1;
    return 0;
}
static int fault_on(const char *name)
{
    const char *p; size_t n = strlen(name);
    if (!fault) return 0;
    for (p = strstr(fault, name); p; p = strstr(p + 1, name))                /* a whole entry, wherever it stands: a name may begin or end another */
        if ((p == fault || p[-1] == ',') && (p[n] == 0 || p[n] == ','))
            return 1;
    return 0;
}

static const uint32_t *frame(uint32_t far)
{
    static const uint32_t zero[FRAME_WORDS];
    static uint32_t changed[FRAME_WORDS];
    const uint32_t *f = zero;
    unsigned i, shown = 0;
    for (i = 0; i < n_frames; i++) if (f_far[i] == far) f = f_words[i];
    for (i = 0; i < n_places && !fault_on("masked"); i++)                     /* the cells of the RAM that show in this frame */
        if (place[i].far == far) {
            uint32_t cell = place_deaf[i] ? place_shows[i] : ((pl_ram[place[i].addr] >> place[i].mem) & 1u) ^ place[i].inv;
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[place[i].word] = (changed[place[i].word] & ~(1u << place[i].bit)) | cell << place[i].bit;
        }
    for (i = 0; i < n_srl_places && !fault_on("masked"); i++)                 /* the outputs of the shift registers that show in it */
        if (srl_place[i].far == far) {
            uint32_t cell = (srl_place[i].mem < 4u ? (pl_srl[srl_place[i].addr] >> srl_place[i].mem) & 1u
                             : pl_srl_shifts ? (pl_srl[0] >> (srl_place[i].mem - 4u)) & 1u : 0u) ^ srl_place[i].inv ^ srl_px[i];
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[srl_place[i].word] = (changed[srl_place[i].word] & ~(1u << srl_place[i].bit)) | cell << srl_place[i].bit;
        }
    if (n_bplaces && !fault_on("masked")) {                                   /* s2b: its places are kept in the order of their frames */
        unsigned lo = 0, hi = n_bplaces;
        while (lo < hi) { unsigned mid = (lo + hi) / 2u; if (b_place[mid].far < far) lo = mid + 1u; else hi = mid; }
        for (i = lo; i < n_bplaces && b_place[i].far == far; i++) {
            uint32_t cell = b_deaf[i] ? b_shows[i] : ((b_ram[b_place[i].site][b_place[i].addr] >> b_place[i].mem) & 1u) ^ b_place[i].inv;
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[b_place[i].word] = (changed[b_place[i].word] & ~(1u << b_place[i].bit)) | cell << b_place[i].bit;
        }
    }
    for (i = 0; i < n_ff_places; i++)                                         /* s3a: a flip-flop's initial value, or what the last capture that took stored of it */
        if (ff_place[i].far == far) {
            uint32_t k = ff_place[i].probe, v;
            if (!c_taken)     v = k < 8u ? (C_PROBES_INIT >> k) & 1u : 0u;
            else if (k < 8u)  v = (c_captured >> k) & 1u;
            else if (k == 8u) v = c_cap_stop;
            else if (k < 16u) v = 1u;
            else if (k < 48u) v = (c_cap_count >> (k - 16u)) & 1u;
            else if (k < 64u) v = (c_cap_loads >> (k - 48u)) & 1u;
            else if (k < 80u) v = (c_cap_caps >> (k - 64u)) & 1u;
            else              v = (c_captured & 3u) == 3u;
            uint32_t cell = v ^ ff_place[i].inv;
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[ff_place[i].word] = (changed[ff_place[i].word] & ~(1u << ff_place[i].bit)) | cell << ff_place[i].bit;
        }
    if (n_dplaces) {                                                          /* s3b: its places are kept in the order of their frames */
        unsigned lo = 0, hi = n_dplaces;
        while (lo < hi) { unsigned mid = (lo + hi) / 2u; if (d_place[mid].far < far) lo = mid + 1u; else hi = mid; }
        for (i = lo; i < n_dplaces && d_place[i].far == far; i++) {
            uint32_t k = d_place[i].ff, v;
            if (k < D_PROBES)              v = ((d_taken ? d_captured[k >> 3] : d_init[k >> 3]) >> (k & 7u)) & 1u;
            else if (!d_taken)             v = 0u;
            else if (k == D_PROBES)        v = d_cap_stop;
            else if (k < D_PROBES + 8u)    v = 1u;
            else if (k < D_PROBES + 40u)   v = (d_cap_count >> (k - D_PROBES - 8u)) & 1u;
            else if (k < D_PROBES + 56u)   v = (d_cap_ops >> (k - D_PROBES - 40u)) & 1u;
            else if (k < D_PROBES + 72u)   v = (d_cap_caps >> (k - D_PROBES - 56u)) & 1u;
            else if (k == D_PROBES + 72u)  v = d_cap_differed;
            else if (k == D_PROBES + 73u)  v = d_cap_no_operation;
            else if (k == D_PROBES + 74u)  v = 0u;
            else                           v = (d_captured[0] & 3u) == 3u;
            uint32_t cell = v ^ d_place[i].inv;
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[d_place[i].word] = (changed[d_place[i].word] & ~(1u << d_place[i].bit)) | cell << d_place[i].bit;
        }
    }
    if (n_eplaces && !fault_on("masked")) {                                   /* s5a: a place delivers the sum of the cells it hangs on */
        unsigned lo = 0, hi = n_eplaces, j;
        while (lo < hi) { unsigned mid = (lo + hi) / 2u; if (e_place[mid].far < far) lo = mid + 1u; else hi = mid; }
        for (i = lo; i < n_eplaces && e_place[i].far == far; i++) {
            uint32_t v = e_place[i].inv;
            for (j = 0; j < e_place[i].n; j++) v ^= e_cell[e_of[e_place[i].first + j]];
            if (e_deaf[i]) v = e_shows[i];
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[e_place[i].word] = (changed[e_place[i].word] & ~(1u << e_place[i].bit)) | v << e_place[i].bit;
        }
    }
    if (n_gplaces && !fault_on("masked")) {                                   /* bram_a: a place delivers the sum of the cells it hangs on */
        unsigned lo = 0, hi = n_gplaces, j;
        while (lo < hi) { unsigned mid = (lo + hi) / 2u; if (g_place[mid].far < far) lo = mid + 1u; else hi = mid; }
        for (i = lo; i < n_gplaces && g_place[i].far == far; i++) {
            uint32_t v = g_place[i].inv;
            for (j = 0; j < g_place[i].n; j++) {
                uint32_t c = g_of[g_place[i].first + j];
                v ^= (uint32_t)(g_mem[c >> 16][(c >> 6) & 1023u] >> (c & 63u)) & 1u;
            }
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[g_place[i].word] = (changed[g_place[i].word] & ~(1u << g_place[i].bit)) | v << g_place[i].bit;
        }
    }
    if (n_hplaces && !fault_on("masked")) {                                   /* bram_b: as bram_a, the cells numbered by half, address and bit */
        unsigned lo = 0, hi = n_hplaces, j;
        while (lo < hi) { unsigned mid = (lo + hi) / 2u; if (h_place[mid].far < far) lo = mid + 1u; else hi = mid; }
        for (i = lo; i < n_hplaces && h_place[i].far == far; i++) {
            uint32_t v = h_place[i].inv;
            for (j = 0; j < h_place[i].n; j++) {
                uint32_t c = h_of[h_place[i].first + j];
                v ^= (h_mem[c >> 15][(c >> 5) & 1023u] >> (c & 31u)) & 1u;
            }
            if (h_deaf[i]) v = h_shows[i];
            if (!shown++) memcpy(changed, f, sizeof changed);
            changed[h_place[i].word] = (changed[h_place[i].word] & ~(1u << h_place[i].bit)) | v << h_place[i].bit;
        }
    }
    if (!disturbed) return shown ? changed : f;
    if (!shown) memcpy(changed, f, sizeof changed);
    changed[3] ^= 0x00010000u;
    return changed;
}

/* S4.4c: a write turns place i of a shift register's output over. What follows is what SM_SRLW says (above). */
static int srl_is_of(unsigned j, uint32_t k, uint32_t a)
{
    return srl_place[j].mem < 4u ? srl_place[j].mem == k && srl_place[j].addr == a : srl_place[j].mem - 4u == k && a == 0u;
}
static void srl_turn(unsigned i)
{
    uint32_t k = srl_place[i].mem < 4u ? srl_place[i].mem : srl_place[i].mem - 4u, a = srl_place[i].mem < 4u ? srl_place[i].addr : 0u;
    uint32_t tk = k, ta = a; unsigned j; int none = srlw_out == 1;
    if (srlw_unkept || (srlw_inv_unkept && srl_place[i].inv)) return;
    if (srlw_out == 2) ta = a + 1u;
    if (srlw_out == 3) { if (a) ta = a - 1u; else none = 1; }
    if (srlw_out == 4) tk = (k + 1u) & 3u;
    if (ta >= SRL_DEPTH) none = 1;
    for (j = 0; j < n_srl_places; j++)                   /* the place, and with it every place of its output unless it turns alone */
        if (j == i || (!srlw_alone && srl_is_of(j, k, a))) srl_px[j] ^= 1u;
    if (!none) {                                         /* the output the design reads turned; its places read from it, so each is kept as it now reads */
        pl_srl[ta] ^= 1u << tk; srl_o[ta] ^= 1u << tk;
        for (j = 0; j < n_srl_places; j++) if (srl_is_of(j, tk, ta)) srl_px[j] ^= 1u;
    }
    srl_w[a] ^= 1u << k;
}

/* S4: one frame written at an address. A bit that is a place of the RAM or of a shift register's output sets the cell
 * (frame() gives such a place from the cell); the frame itself is kept, made new if the file of frames had none. */
static void frame_store(uint32_t far, const uint32_t *words, int deaf)
{
    unsigned i, k;
    uint32_t turned[FRAME_WORDS];
    const uint32_t *was = frame(far);                    /* as a read would have delivered it before this write */
    for (k = 0; k < FRAME_WORDS; k++) turned[k] = was[k] ^ words[k];
    for (i = 0; i < n_places; i++)
        if (place[i].far == far) {
            uint32_t v = ((words[place[i].word] >> place[i].bit) & 1u) ^ place[i].inv;
            place_deaf[i] = (unsigned char)(deaf != 0);
            place_shows[i] = (unsigned char)((words[place[i].word] >> place[i].bit) & 1u);
            if (deaf) continue;                         /* the fault wdeaf: the frame holds the bit, the cell is as it was */
            pl_ram[place[i].addr] = (pl_ram[place[i].addr] & ~(1u << place[i].mem)) | v << place[i].mem;
        }
    for (i = 0; i < n_bplaces; i++)                      /* S5.5: the same of the cells of s2b */
        if (b_place[i].far == far) {
            uint32_t shows = (words[b_place[i].word] >> b_place[i].bit) & 1u, *cells = &b_ram[b_place[i].site][b_place[i].addr];
            b_deaf[i] = (unsigned char)(deaf != 0);
            b_shows[i] = (unsigned char)shows;
            if (!deaf) *cells = (*cells & ~(1u << b_place[i].mem)) | (shows ^ b_place[i].inv) << b_place[i].mem;
        }
    for (i = 0; i < n_eplaces; i++)                      /* S5.4: and of the cells of s5a. Only a place of one cell can be written; one that is a sum shows its cells still */
        if (e_place[i].far == far && e_place[i].n == 1u) {
            uint32_t shows = (words[e_place[i].word] >> e_place[i].bit) & 1u;
            e_deaf[i] = (unsigned char)(deaf != 0);
            e_shows[i] = (unsigned char)shows;
            if (!deaf) e_cell[e_of[e_place[i].first]] = (unsigned char)(shows ^ e_place[i].inv);
        }
    for (i = 0; i < n_hplaces; i++)                      /* BRAM.11: and of the cells of bram_b. Only a place of one cell can be written; one that is a sum shows its cells still */
        if (h_place[i].far == far && h_place[i].n == 1u) {
            uint32_t shows = (words[h_place[i].word] >> h_place[i].bit) & 1u, c = h_of[h_place[i].first];
            uint32_t *word = &h_mem[c >> 15][(c >> 5) & 1023u];
            if (!h_takes(h_place[i].word, h_place[i].bit, words)) continue;   /* SM_HGATE: a gate of the cell was not sent as it must be: the cell is as it was */
            h_deaf[i] = (unsigned char)(deaf != 0);
            h_shows[i] = (unsigned char)shows;
            if (!deaf) *word = (*word & ~(1u << (c & 31u))) | (shows ^ h_place[i].inv) << (c & 31u);
        }
    for (i = 0; i < n_srl_places; i++)                   /* a place of a shift register that is written other than it reads: turned over */
        if (srl_place[i].far == far && (turned[srl_place[i].word] >> srl_place[i].bit & 1u)) {
            srl_turn(i);
            turned[srl_place[i].word] &= ~(1u << srl_place[i].bit);   /* what such a place then reads is its output's to say, and bit 5 goes by that (raises_bit5) */
        }
    for (i = 0; i < n_frames; i++) if (f_far[i] == far) break;
    if (i == n_frames) {
        if (n_frames >= MAX_FRAMES) { printf("VIOLATION more frames written than the twin has room for\n"); wild(); return; }
        f_far[n_frames++] = far;
    }
    memcpy(f_words[i], words, sizeof f_words[i]);
    for (k = 0; design_h && k < n_hgates; k++) {         /* SM_HGATE: a gate reads what it reads, whatever was sent there */
        f_words[i][h_gate[k].word] = (f_words[i][h_gate[k].word] & ~(1u << h_gate[k].bit)) | h_gate[k].reads << h_gate[k].bit;
        turned[h_gate[k].word] &= ~(1u << h_gate[k].bit);
    }
    for (k = 0; k < FRAME_WORDS; k++) f_turned[i][k] ^= turned[k];
}
/* SM_HCHECK: whether a read that takes in this frame, which has a place of bram_b, is followed by bit 5 */
static int h_raises(uint32_t far)
{
    unsigned lo = 0, hi = n_hplaces, k, b;
    uint32_t sum = 0;
    const uint32_t *its;
    while (lo < hi) { unsigned mid = (lo + hi) / 2u; if (h_place[mid].far < far) lo = mid + 1u; else hi = mid; }
    if (lo >= n_hplaces || h_place[lo].far != far) return 0;
    its = frame(far);
    for (k = 0; k < FRAME_WORDS; k++)
        for (b = 0; b < 32u; b++) if (its[k] >> b & 1u) sum ^= h_check[32u * k + b];
    return sum != 0u;
}
/* SM_BIT5=rule: whether a read that takes in this frame is followed by bit 5 */
static int raises_bit5(uint32_t far)
{
    unsigned i, k, there = 0, other = 0;
    for (i = 0; i < n_srl_places; i++)
        if (srl_place[i].far == far) {
            if (!pl_srl_shifts) return 1;                /* nothing shifted: as loaded, every read of such a frame raised it */
            there++;                                     /* shifted: the places that read other than with every output zero */
            if (((srl_place[i].mem < 4u ? pl_srl[srl_place[i].addr] >> srl_place[i].mem : pl_srl[0] >> (srl_place[i].mem - 4u)) & 1u) ^ srl_px[i])
                other++;
        }
    if (other && other < there) return 1;                /* some, and not all: neither as with every output zero nor as with every output one */
    for (i = 0, other = there = 0; i < n_bplaces; i++)   /* s2b: the board read a frame with its cells quiet where they held all zero or all one, and raised as loaded */
        if (b_place[i].far == far) { there++; other += (b_ram[b_place[i].site][b_place[i].addr] >> b_place[i].mem) & 1u; }
    if (other && other < there) return 1;
    for (i = 0; i < n_frames; i++)
        if (f_far[i] == far) {
            uint32_t left[FRAME_WORDS]; unsigned q, j;
            memcpy(left, f_turned[i], sizeof left);
            /* Each set in the file's order, taken away where it stands whole. That is right for sets that share no
               place, which is all that S4.4b and the tests give it. Sets that overlap would have to be combined
               (a place two sets share cancels), and this does not do that. */
            for (q = 0; q < n_quiet4; q++) {            /* a whole set of four standing is taken away: it raises nothing */
                for (j = 0; j < 4; j++) if (!(left[quiet4[q].word[j]] >> quiet4[q].bit[j] & 1u)) break;
                if (j == 4) for (j = 0; j < 4; j++) left[quiet4[q].word[j]] &= ~(1u << quiet4[q].bit[j]);
            }
            for (k = 0; k < FRAME_WORDS; k++) if (left[k]) return 1;
        }
    return 0;
}
static void frame_flip(uint32_t far, uint32_t word, uint32_t bit)            /* a fault: one bit of a kept frame changes */
{
    uint32_t now[FRAME_WORDS]; unsigned i;
    memset(now, 0, sizeof now);
    for (i = 0; i < n_frames; i++) if (f_far[i] == far) memcpy(now, f_words[i], sizeof now);
    now[word] ^= 1u << bit;
    for (i = 0; i < n_frames; i++) if (f_far[i] == far) break;
    if (i == n_frames) { if (n_frames >= MAX_FRAMES) return; f_far[n_frames++] = far; }
    memcpy(f_words[i], now, sizeof now);
}

/* S4: the data of an FDRI write, `count` words from `d` on */
static void engine_write(const uint32_t *d, uint32_t count)
{
    uint32_t frames = count / FRAME_WORDS, j, f = far_reg, first = far_reg;
    n_w++;
    printf("WRITE %u far=%08x words=%u\n", n_w, far_reg, count);
    if (!stage10) { printf("VIOLATION a write of frames in a stage that may not write\n"); return; }
    if (count % FRAME_WORDS || frames < 2u) printf("VIOLATION a write of %u words is not whole frames and one more\n", count);
    if (!wcfg) { printf("VIOLATION a write of frames without WCFG\n"); return; }
    if (!id_ok) { creg_stat |= 0x00008000u; return; }                         /* ID_ERROR: nothing is written */
    if (!fault_at("wignored", n_w)) {
        for (j = 0; j + 1u < frames; j++, f = succ(f)) frame_store(f, d + FRAME_WORDS * j, fault_at("wdeaf", n_w));
        if (fault_at("wpad", n_w) && frames) frame_store(f, d + FRAME_WORDS * (frames - 1u), fault_at("wdeaf", n_w));
        if (fault_at("wstray", n_w) && frames) frame_store(first - 1u, d + FRAME_WORDS * (frames - 1u), 0);
    }
    far_reg = f;
    if (fault_at("wother", n_w)) frame_flip(first, 3u, 16u);
    if (fault_at("wnext", n_w))  frame_flip(succ(first), 3u, 16u);
    if (fault_at("wfar", n_w))   frame_flip(succ(succ(first)), 3u, 16u);
    if (fault_at("wram", n_w))   { if (design_h) h_mem[1][3] ^= 0x20u; else if (design_f) e_cell[RAM_DEPTH * 5u] ^= 1u; else if (design_e) e_cell[RAM_DEPTH * 5u + 9u] ^= 1u; else if (design_b) b_ram[7][9] ^= 0x4u; else pl_ram[9] ^= 0x4u; }
    if (fault_at("wsrl", n_w))   pl_srl[3] ^= 0x1u;
    if (fault_at("wcount", n_w)) pl_ram_writes = (pl_ram_writes + 1u) & 0xFFFFu;
    if (fault_at("wstat", n_w))  creg_stat |= 0x00000001u;
    if (fault_at("winit", n_w))  reg_sts |= 0x00000001u;
    if (fault_at("wbit5", n_w))  reg_sts |= STS_SEU_ERR;
    if (fault_at("werr", n_w))   reg_sts |= 0x00008000u;
    if (fault_at("wdrop", n_w))  reg_sts &= ~STS_PCFG_DONE;
    if (fault_at("wctl0", n_w))  creg_ctl0 |= 0x00000010u;
    if (fault_at("wreset", n_w)) pl_count = 0u;
}

static void engine_feed(const uint32_t *w, uint32_t n)
{
    uint32_t i = 0, x, type, op, reg, count, k, f;
    printf("STREAM");
    for (k = 0; k < n; k++) printf(" %08x", w[k]);
    printf("\n");
    while (i < n) {
        x = w[i++];
        if (!synced) { if (x == W_SYNC) synced = 1; else if (x != W_DUMMY && x != W_NOOP) printf("VIOLATION unsynced word %08x\n", x); continue; }   /* NOOPs after DESYNC are UG470's own trailer */
        if (x == W_NOOP) continue;
        type = x >> 29; op = (x >> 27) & 3u;
        if (type == 1u) {
            reg = (x >> 13) & 0x3FFFu; count = x & 0x7FFu;
            last_reg = reg;
            if (op == 2u) {                              /* write */
                if (reg == 2u && count == 0u && !stage10) printf("VIOLATION an FDRI header in a stage that may not write\n");
                for (k = 0; k < count && i < n; k++, i++) {
                    if (reg == 4u) {
                        if (w[i] == CMD_RCFG) { rcfg = 1; wcfg = 0; }
                        else if (w[i] == CMD_DESYNC) { synced = 0; rcfg = 0; wcfg = 0; id_ok = 0; }
                        else if (stage10 && w[i] == CMD_RCRC) ;                                   /* S4: nothing to model */
                        else if (stage10 && w[i] == CMD_WCFG) { wcfg = 1; rcfg = 0; }
                        else printf("VIOLATION CMD %08x\n", w[i]);
                    } else if (reg == 1u) far_reg = w[i];
                    else if (stage10 && reg == 12u) { id_ok = !((w[i] ^ creg_idcode) & ID_MASK); if (!id_ok) creg_stat |= 0x00008000u; }
                    else printf("VIOLATION write to register %u\n", reg);
                }
            } else if (op == 1u) {                       /* read header */
                if (reg == 1u && count == 1u) { q_n = q_at = 0; queue[q_n++] = shows(far_reg); }      /* the FAR register */
                else if ((reg == 12u || reg == 5u || reg == 7u || reg == 9u || reg == 14u) && count == 1u) {   /* IDCODE, CTL0, STAT, COR0, COR1 */
                    q_n = q_at = 0;
                    queue[q_n++] = reg == 12u ? creg_idcode : reg == 5u ? creg_ctl0 : reg == 9u ? creg_cor0 : reg == 14u ? creg_cor1
                                 : creg_stat ^ (fault_on("statmoves") ? n_stat_reads++ << 4 : 0u);
                    if (fault_on("regdisturbs")) disturbed = 1;
                }
                else if (reg != 3u || count != 0u) printf("VIOLATION read of register %u count %u\n", reg, count);
            } else printf("VIOLATION type-1 op %u\n", op);
        } else if (type == 2u) {
            count = x & 0x07FFFFFFu;
            if (op == 2u && last_reg == 2u) {            /* S4: the data of an FDRI write */
                if (i + count > n) { printf("VIOLATION a write of %u words runs past the end of the stream\n", count); return; }
                engine_write(w + i, count);
                i += count;
                continue;
            }
            if (op != 1u) { printf("VIOLATION type-2 op %u\n", op); continue; }
            if (!rcfg) printf("VIOLATION read without RCFG\n");
            if (count > sizeof queue / sizeof queue[0]) {                     /* more than the twin holds: said, and no more than it holds is made */
                printf("VIOLATION a read of %u words is more than the twin holds\n", count);
                count = sizeof queue / sizeof queue[0];
            }
            q_n = q_at = 0;
            for (k = 0; k < FRAME_WORDS && q_n < count; k++) queue[q_n++] = 0u;          /* the pad frame */
            h_first = far_reg; h_frames = 0u;                                 /* bram_b: which frames this read delivers */
            for (f = far_reg; q_n < count; f = succ(f)) {
                if (bit5_rule && raises_bit5(f)) bit5_due = 1;
                if (h_checked && h_raises(f)) bit5_due = 1;
                h_frames++;
                for (k = 0; k < FRAME_WORDS && q_n < count; k++) queue[q_n++] = frame(f)[k];
            }
            far_reg = (far_skips && !(far_skips_data_only && count <= FRAME_WORDS)) ? succ(f) : f;   /* the register moves on as frames are read; by which rule is the open question */
        } else printf("VIOLATION header %08x\n", x);
    }
}

static int in(uint32_t a, uint32_t base, uint32_t words) { return a >= base && a < base + 4u * words; }

static void dma_execute(uint32_t dlen)
{
    uint32_t i, n;
    n_dma++;
    printf("DMA %u src=%08x dst=%08x slen=%u dlen=%u\n", n_dma, dma_src, dma_dst, dma_slen, dlen);
    if (fault_at("timeout", n_dma)) return;                                   /* never completes */
    if (fault_at("err", n_dma)) { reg_sts |= 0x00040000u; return; }           /* RX_FIFO_OV */
    if (dma_dst == PCAP_ENDPOINT && (dma_src & 3u) == DMA_HOLD_TAG && dlen == 0u) {
        uint32_t a = dma_src & ~3u;
        if (stage10 && a == WR_BUF && dma_slen == WSTREAM_WORDS) {                       /* S4: a write comes from its own buffer, whole */
            if (fault_at("wtimeout", n_w + 1u)) { n_w++; return; }                /* never completes; nothing reaches the engine */
        } else if (!in(a, CMD_BUF, 64u)) printf("VIOLATION command source %08x\n", a);
        engine_feed(&ddr[(a - DDR_BASE) / 4u], dma_slen);
    } else if (dma_src == PCAP_ENDPOINT && (dma_dst & 3u) == DMA_HOLD_TAG && dma_slen == 0u) {
        uint32_t a = dma_dst & ~3u;
        if (!in(a, DST_BUF, DATA2_WORDS)) printf("VIOLATION read destination %08x\n", a);
        n = dlen;
        if (dlen == 1u) {                                                     /* a register read */
            n_far_read++;
            if (fault_at("farshort", n_far_read)) n = 0u;
            for (i = 0; i < n && q_at < q_n; i++) { ddr[(a - DDR_BASE) / 4u + i] = queue[q_at++]; wrote[(a - DDR_BASE) / 4u + i] = 1; }
            if (n && fault_at("farflip", n_far_read)) ddr[(a - DDR_BASE) / 4u] ^= 0x00000004u;
        } else {
            n_read_dma++;
            if (fault_at("ramdisturb", n_read_dma)) pl_ram[9] ^= 0x4u;
            if (fault_at("bdisturb", n_read_dma)) b_ram[3][9] ^= 0x2u;
            if (fault_at("edisturb", n_read_dma)) e_cell[RAM_DEPTH * 5u + (design_f ? 0u : 9u)] ^= 1u;
            if (design_g) {                                                   /* bram_a: what a read of frames does to the memories, and the sweep meanwhile */
                if (fault_at("gdisturb", n_read_dma)) g_mem[0][2] ^= 0x80ull;
                if (fault_at("gmoved", n_read_dma)) g_moved = 1u;
                if (g_sweeping) {
                    g_passes += 2u;
                    g_differ += 2u * g_unlike(g_sweep_k) + (fault_at("gsweep", n_read_dma) ? 3u : 0u);
                }
            }
            if (design_h) h_frames_read(n_read_dma);
            if (fault_at("bit5", n_read_dma)) reg_sts |= STS_SEU_ERR;
            if (bit5_due) { reg_sts |= STS_SEU_ERR; bit5_due = 0; }           /* SM_BIT5=rule: the frames this transfer delivers raise it */
            if (fault_at("short", n_read_dma)) n = dlen > 150u ? 150u : dlen / 2u;
            for (i = 0; i < n && q_at < q_n; i++) { ddr[(a - DDR_BASE) / 4u + i] = queue[q_at++]; wrote[(a - DDR_BASE) / 4u + i] = 1; }
            if (fault_at("padnz", n_read_dma)) { ddr[(a - DDR_BASE) / 4u + 7u] = 0x00000100u; wrote[(a - DDR_BASE) / 4u + 7u] = 1; }
            if (fault_at("flip", n_read_dma)) ddr[(a - DDR_BASE) / 4u + FRAME_WORDS + 3u] ^= 0x00010000u;
            if (fault_at("flip2", n_read_dma) && dlen >= 3u * FRAME_WORDS) ddr[(a - DDR_BASE) / 4u + 2u * FRAME_WORDS + 3u] ^= 0x00010000u;
            if (fault_at("flip3", n_read_dma) && dlen >= 4u * FRAME_WORDS) ddr[(a - DDR_BASE) / 4u + 3u * FRAME_WORDS + 3u] ^= 0x00010000u;
        }
    } else {
        printf("VIOLATION dma shape\n");
        reg_sts |= 0x00008000u;                                               /* DMA_CMD_ERR */
        return;
    }
    reg_sts |= 0x00002000u;                                                   /* DMA_DONE first: UG585 says it may be set before the PCAP has finished */
    done_pending = 1;                                                         /* D_P_DONE appears on the next status read */
    if (fault_at("drop", n_dma)) reg_sts &= ~STS_PCFG_DONE;             /* during this command */
    if (fault_at("dropafter", n_dma)) drop_on_next_clear = 1;             /* between this command and the next */
    late_err = fault_at("lateerr", n_dma);                                    /* after the command was seen done */
    late_drop = fault_at("latedrop", n_dma);
}

/* What the prober's own count of polls holds each time a queued transfer is polled: the loop that stores on every
 * poll shows 0, 1, 2, ...; a loop that stores nothing until the transfer is over shows 0 throughout (WATCH), and
 * either shows the whole count once the wait is over (WATCHED).
 *
 * The count is a local variable of the routine that makes the read, so it may be looked at only while that routine
 * is running. A wait begins with the write that queues a command and consists of reads of the status register and
 * nothing else; the first call through any other door ends it — whatever way the wait went, limit included. That
 * call is the routine's own (it records the status and the count as soon as the transfer function returns), so the
 * variable is still there: it is looked at one last time and then left alone until the next command is queued.
 * (Found by review, 2026-11-15: the watch used to go on until a status read showed the transfer done; after a wait
 * that gave up at the limit the next status read came from the end of the run, when the variable was gone.) */
static const uint32_t *watch; static int polling;
static void wait_over(void)
{
    if (polling && watch) printf("WATCHED %u %u\n", n_dma, *watch);
    polling = 0;
}
void hal_watch(const uint32_t *polls) { wait_over(); watch = polls; }

/* The barrier: a door like the others, so it ends a wait. `stored`: memory was written since the last barrier;
 * `unread`: a transfer was queued and no barrier has been passed since. */
static unsigned n_sync; static int stored, unread;
void hal_sync(void) { wait_over(); n_sync++; stored = 0; unread = 0; }

/* s3a: a read of one of its eight registers */
static uint32_t c_rd(uint32_t off)
{
    uint32_t v;
    switch (off) {
    case PL_ID:      return fault_on("plid") ? 0x53334132u : C_ID_WORD;
    case PL_SCRATCH: return pl_scratch;
    case PL_COUNT:   v = pl_count; if (!fault_on("countstuck") && (!c_stop || fault_on("nostop"))) pl_count += 37u; return v;
    case C_STOP:     return c_stop;
    case C_PROBES:   return c_probes;
    case C_COUNTS:   return c_loads | c_caps << 16;
    default:         return 0u;                         /* 0x14 and the capture read zero */
    }
}

/* s3a: a write. The capture is the write of 0x18: one pulse, counted; what it stores is what the probes hold now. */
static void c_wr(uint32_t a, uint32_t v)
{
    switch (a - PL_BASE) {
    case PL_SCRATCH: pl_scratch = v; break;
    case C_STOP:     c_stop = v & 1u; break;
    case C_PROBES:   c_probes = v & 0xFFu; c_loads = (c_loads + 1u) & 0xFFFFu; break;
    case C_CAPTURE:  if (!fault_on("capuncounted")) c_caps = (c_caps + 1u) & 0xFFFFu;
                     if (!fault_on("capnone") && !(c_taken && ((creg_cor0 >> 23 & 1u) || fault_on("caponce")))) {   /* single-shot: only the first takes */
                         c_captured = c_probes; c_cap_stop = c_stop; c_cap_count = pl_count; c_cap_loads = c_loads; c_cap_caps = c_caps; c_taken = 1u;
                     }
                     if (fault_on("capdisturbs")) c_probes ^= 0x10u;
                     if (fault_on("capmoves"))    pl_count += 1u;
                     if (fault_on("caperr"))      reg_sts |= 0x00040000u;
                     if (fault_on("capdrop"))     reg_sts &= ~STS_PCFG_DONE;
                     if (fault_on("capctl0"))     creg_ctl0 |= 0x00000010u;
                     break;
    default: printf("VIOLATION write %08x: no register of s3a that is written\n", a); wild(); break;
    }
}

/* s3b: a read of one of its eight registers */
static uint32_t d_rd(uint32_t off)
{
    uint32_t v, s, any = 0u, every = 0xFFu, parity = 0u;
    switch (off) {
    case PL_ID:      return fault_on("plid") ? D_ID_WORD + 1u : D_ID_WORD;
    case PL_SCRATCH: return pl_scratch;
    case PL_COUNT:   v = pl_count; if (!fault_on("countstuck") && (!c_stop || fault_on("nostop"))) pl_count += 37u; return v;
    case C_STOP:     return c_stop;
    case C_PROBES:   for (s = 0; s < D_SITES; s++) { any |= d_probes[s]; every &= d_probes[s]; parity ^= d_probes[s]; }
                     return d_differed << 31 | d_no_operation << 30 | parity << 16 | every << 8 | any;
    case C_COUNTS:   return d_ops | d_caps << 16;
    default:         return 0u;                         /* 0x14 and the capture read zero */
    }
}

/* s3b: a write. A write of 0x10 is one operation, or none; the capture stores what every site holds now. */
static void d_wr(uint32_t a, uint32_t v)
{
    uint32_t s, k, op = (v >> 8) & 7u, arg = v & 0xFFu;
    switch (a - PL_BASE) {
    case PL_SCRATCH: pl_scratch = v; break;
    case C_STOP:     c_stop = v & 1u; break;
    case C_PROBES:
        if (v >> 11 || op > 4u || ((op == 1u || op == 2u) && arg >= D_CODE_BITS) || (op >= 3u && arg)) { d_no_operation = 1u; break; }
        d_ops = (d_ops + 1u) & 0xFFFFu;
        for (s = 0; s < D_SITES; s++) {
            uint32_t named = 0u, now;                    /* what the operation names for the eight of this site, and what they take */
            if (op == 0u)      named = arg;
            else if (op <= 2u) { for (k = 0; k < 8u; k++) named |= (((8u * s + k) >> arg) & 1u) << k; if (op == 2u) named ^= 0xFFu; }
            else if (op == 3u) named = d_init[s];
            else               named = (d_kind(s) & 1u) ? 0xFFu : 0u;
            now = named;
            if (op == 4u && d_kind(s) == 2u && fault_on("dkind")) now = d_probes[s];
            if (s == 77u && fault_on("dstuck")) now = (now & ~4u) | (d_probes[s] & 4u);
            if (now != named) d_differed = 1u;           /* the design holds every probe to what the operation names, and says so */
            d_probes[s] = now;
        }
        break;
    case C_CAPTURE:  if (!fault_on("capuncounted")) d_caps = (d_caps + 1u) & 0xFFFFu;
                     if (!fault_on("capnone") && !(d_taken && ((creg_cor0 >> 23 & 1u) || fault_on("caponce")))) {   /* single-shot: only the first takes */
                         memcpy(d_captured, d_probes, sizeof d_captured);
                         d_cap_stop = c_stop; d_cap_count = pl_count; d_cap_ops = d_ops; d_cap_caps = d_caps;
                         d_cap_differed = d_differed; d_cap_no_operation = d_no_operation; d_taken = 1u;
                     }
                     if (fault_on("capdisturbs")) d_probes[0] ^= 0x10u;
                     if (fault_on("capmoves"))    pl_count += 1u;
                     if (fault_on("caperr"))      reg_sts |= 0x00040000u;
                     if (fault_on("capdrop"))     reg_sts &= ~STS_PCFG_DONE;
                     if (fault_on("capctl0"))     creg_ctl0 |= 0x00000010u;
                     break;
    default: printf("VIOLATION write %08x: no register of s3b that is written\n", a); wild(); break;
    }
}

/* s5a: a read of the register at an offset. */
static uint32_t e_rd(uint32_t off)
{
    uint32_t v = 0u, n = 0u, l;
    switch (off) {
    case PL_ID:       return fault_on("plid") ? E_ID_WORD + 1u : E_ID_WORD;
    case PL_SCRATCH:  return e_word;
    case PL_COUNT:    v = pl_count; if (!fault_on("countstuck")) pl_count += 37u; return v;
    case PL_RAM_ADDR: return pl_ram_addr;
    case E_DATA:      for (l = 0; l < 32u; l++)
                          v |= (uint32_t)((fault_on("estuck") && 32u * e_word + l == 77u) ? 1u : e_cell[RAM_DEPTH * (32u * e_word + l) + pl_ram_addr]) << l;
                      return v;
    case E_CHECK:     for (l = 0; l < E_LUTS; l++) n += (fault_on("estuck") && l == 77u) ? 1u : e_cell[RAM_DEPTH * l + pl_ram_addr];
                      return (n ? 1u : 0u) | (n == E_LUTS ? 2u : 0u) | (n & 1u) << 2;
    default:          return 0u;                        /* 0x14 and 0x1c read zero */
    }
}

/* bram_a: a read of the register at an offset, and a write. */
static uint32_t g_rd(uint32_t off)
{
    uint32_t v;
    switch (off) {
    case PL_ID:       return fault_on("plid") ? G_ID_WORD + 1u : G_ID_WORD;
    case G_COMMAND:   return g_command | g_sweeping << 16;
    case PL_COUNT:    v = pl_count; if (!fault_on("countstuck")) pl_count += 37u; return v;
    case G_WORD:      return g_word;
    case G_DATA:      return (uint32_t)g_one;
    case G_PARITY:    return (uint32_t)(g_one >> 32);
    case G_SIGNATURE: return g_signature;
    default:
        switch ((g_command >> 12) & 7u) {
        case 0u: return g_differ;
        case 1u: return g_passes;
        case 2u: return 4u | ((g_command >> 15) & 1u) << 1 | g_moved;
        case 3u: return f_dna_low;
        case 4u: return f_dna_high;
        default: return 0u;
        }
    }
}
static void g_wr(uint32_t a, uint32_t v)
{
    uint32_t off = a - PL_BASE, k = v & 63u, action = (v >> 8) & 15u, s, i;
    if (off == G_WORD) {
        g_word = v & 0x003F03FFu;
        if (((v >> 16) & 63u) < g_sites && !g_sweeping && !((g_command >> 15) & 1u)) {
            if ((v & 1023u) >= g_words) { printf("VIOLATION write %08x: address %u of a memory of %u words\n", a, v & 1023u, g_words); wild(); return; }
            g_one = g_mem[(v >> 16) & 63u][v & 1023u];
        }
        return;
    }
    if (off != G_COMMAND) { printf("VIOLATION write %08x: no register of bram_a that is written\n", a); wild(); return; }
    if (action == 5u) g_moved = 0u;
    if (action == 4u && g_sweeping) {                   /* the sweep ends at the end of its pass */
        g_sweeping = 0u; g_passes += 1u; g_differ += g_unlike(g_sweep_k); g_signature = g_sum(g_sweep_k, 0);
    } else if (action >= 1u && action <= 3u && !g_sweeping && !((v >> 15) & 1u) && !((g_command >> 15) & 1u) && k < G_CONTENTS) {
        if (action == 1u && !fault_on("gnofill")) {
            for (s = 0u; s < g_sites; s++) for (i = 0u; i < g_words; i++) g_mem[s][i] = g_content(k, s, i);
        } else if (action == 2u) {
            g_differ = fault_on("gliar") ? 0u : g_unlike(k);
            g_signature = g_sum(k, fault_on("gliar"));
        } else if (action == 3u) {
            g_sweeping = 1u; g_sweep_k = k; g_passes = 0u; g_differ = 0u;
        }
    }
    g_command = v & 0xFFFFu;
}

/* bram_b: the record. An output that is not what the record last saw of it has moved: the half's bit, an event, and
 * an entry of the log while it has room — the counter, what moved, what the outputs then show. */
static void h_event(uint32_t what, uint32_t value)
{
    h_events++;
    if (h_logged < H_LOG) { h_log[h_logged][0] = pl_count; h_log[h_logged][1] = what; h_log[h_logged][2] = value; h_logged++; }
    pl_count += 3u;
}
/* one pass of the sweep: a word that is not the content is found unlike, and each time is an event */
static void h_pass(void)
{
    uint32_t h, a;
    h_passes++;
    for (h = 0u; h < h_halves; h++) for (a = 0u; a < h_words; a++)
        if (h_mem[h][a] != h_content(h_sweep_k, h, a)) { h_differ++; h_event(0x80000000u | h << 10 | a, h_mem[h][a]); }
}
static void h_scan(void)
{
    uint32_t h;
    for (h = 0u; h < h_halves; h++) {
        uint32_t a = h_out_a[h] != h_held_a[h], b = h_out_b[h] != h_held_b[h];
        if (!a && !b) continue;
        h_moved = 1u;
        if (a) h_moved_a[h >> 5] |= 1u << (h & 31u);
        if (b) h_moved_b[h >> 5] |= 1u << (h & 31u);
        h_held_a[h] = h_out_a[h]; h_held_b[h] = h_out_b[h];
        h_event(b << 30 | a << 29 | h << 10, h_out_b[h] << 18 | h_out_a[h]);
    }
}
/* the design's own read of a word: the port shows it, and the record takes that as what it shows */
static void h_shows_a(uint32_t h, uint32_t w) { h_out_a[h] = h_held_a[h] = w; }
static void h_shows_b(uint32_t h, uint32_t w) { h_out_b[h] = h_held_b[h] = w; }
/* what frame read R does to the memories and their outputs, and the sweep meanwhile */
static void h_frames_read(unsigned r)
{
    uint32_t f = h_first, at = 0u, half = 0u; unsigned k, i, any = 0u;
    if (fault_at("hdisturb", r)) h_mem[0][2] ^= 0x80u;
    for (k = 0u; k < h_frames; k++, f = succ(f)) {
        unsigned lo = 0, hi = n_hplaces;
        while (lo < hi) { unsigned mid = (lo + hi) / 2u; if (h_place[mid].far < f) lo = mid + 1u; else hi = mid; }
        for (i = lo; i < n_hplaces && h_place[i].far == f; i++) {
            uint32_t c = h_of[h_place[i].first], w;
            half = c >> 15; at = (c >> 5) & 1023u; any = 1u;
            if (h_sweeping || ((h_command >> 15) & 1u) || fault_on("hstays")) continue;
            w = fault_on("hshows") ? (h_mem[half][at] ^ 0x15555u) : h_mem[half][at];
            h_out_a[half] = w;
            if (fault_on("hmovesb")) h_out_b[half] = h_word_b(half, w, (c & 31u) < H_DATA ? c & 31u : 0u);
        }
    }
    if (fault_at("hmoved", r) && h_halves > 1u) h_out_a[1] ^= 1u;
    if (h_sweeping) {
        h_pass(); h_pass();
        if (fault_at("hsweep", r)) {                    /* three words the design's own reads got otherwise: each the word of an address whose cell lies in a frame read */
            if (!any) { half = 0u; at = 0u; }
            for (i = 0u; i < 3u; i++) h_event(0x80000000u | half << 10 | ((at + 1u + i) % h_words), h_mem[half][at]);
            h_differ += 3u;
        }
    } else h_scan();
}
/* bram_b: a read of the register at an offset, and a write. */
static uint32_t h_rd(uint32_t off)
{
    uint32_t v, k = h_command & 63u;
    h_scan();
    switch (off) {
    case PL_ID:       return fault_on("plid") ? H_ID_WORD + 1u : H_ID_WORD;
    case G_COMMAND:   return h_command | h_sweeping << 16;
    case PL_COUNT:    v = pl_count; if (!fault_on("countstuck")) pl_count += 37u; return v;
    case G_WORD:      return h_word;
    case G_DATA:      return h_one & 0xFFFFu;
    case G_PARITY:    return h_one >> H_DATA;
    case G_SIGNATURE: return h_signature;
    default:
        switch ((h_command >> 12) & 7u) {
        case 0u: return h_differ;
        case 1u: return h_passes;
        case 2u: return 4u | ((h_command >> 15) & 1u) << 1 | h_moved;
        case 3u: return f_dna_low;
        case 4u: return f_dna_high;
        case 5u: return k == 0u ? h_events : k <= 4u ? h_moved_a[k - 1u] : k <= 8u ? h_moved_b[k - 5u] : k == 9u ? h_logged : 0u;
        case 6u: return (k < h_logged && ((h_command >> 6) & 3u) < 3u) ? h_log[k][(h_command >> 6) & 3u] : 0u;
        default: return 0u;
        }
    }
}
static void h_wr(uint32_t a, uint32_t v)
{
    uint32_t off = a - PL_BASE, k = v & 63u, action = (v >> 8) & 15u, h, i, stopped = (h_command >> 15) & 1u;
    h_scan();
    if (off == G_DATA)   { h_put = (h_put & 0x30000u) | (v & 0xFFFFu); return; }
    if (off == G_PARITY) { h_put = (h_put & 0xFFFFu) | (v & 3u) << H_DATA; return; }
    if (off == G_WORD) {
        h_word = v & 0x807FF3FFu;
        h = (v >> 16) & 127u; i = v & 1023u;
        if (h < h_halves && !h_sweeping && !stopped) {
            if (i >= h_words) { printf("VIOLATION write %08x: address %u of a memory of %u words\n", a, i, h_words); wild(); return; }
            if (v >> 31) {
                uint32_t w = h_word_b(h, h_mem[h][i], (v >> 12) & 15u);
                if (fault_on("hbwide") && h_width(h) == 9u) w = (w & 0xFFu) | ((h_mem[h][i] >> (H_DATA + 1u - ((v >> 15) & 1u))) & 1u) << 8;
                h_one = (w & 0xFFu) | (w >> 8) << H_DATA; h_shows_b(h, w);
            } else { h_one = h_mem[h][i]; h_shows_a(h, h_mem[h][i]); }
        }
        return;
    }
    if (off != G_COMMAND) { printf("VIOLATION write %08x: no register of bram_b that is written\n", a); wild(); return; }
    if (action == 5u) { h_moved = 0u; h_events = 0u; h_logged = 0u; for (i = 0u; i < 4u; i++) h_moved_a[i] = h_moved_b[i] = 0u; }
    if (action == 4u && h_sweeping) {                   /* the sweep ends at the end of its pass */
        h_sweeping = 0u; h_pass(); h_signature = h_sum(h_sweep_k, 0);
        for (h = 0u; h < h_halves; h++) h_shows_a(h, h_mem[h][h_words - 1u]);
    } else if (!h_sweeping && !((v >> 15) & 1u) && !stopped && action == 7u) {
        h = (h_word >> 16) & 127u; i = h_word & 1023u;
        if (h < h_halves) {
            if (i >= h_words) { printf("VIOLATION write %08x: address %u of a memory of %u words\n", a, i, h_words); wild(); return; }
            if (!fault_on("hnoput")) h_mem[h][i] = h_put;
        }
    } else if ((action == 1u || action == 2u || action == 3u || action == 6u) && !h_sweeping && !((v >> 15) & 1u) && !stopped && k < G_CONTENTS) {
        if (action == 1u && !fault_on("hnofill")) {
            for (h = 0u; h < h_halves; h++) for (i = 0u; i < h_words; i++) h_mem[h][i] = h_content(k, h, i);
        } else if (action == 2u) {
            h_differ = fault_on("hliar") ? 0u : h_unlike(k);
            h_signature = h_sum(k, fault_on("hliar"));
            for (h = 0u; h < h_halves; h++) h_shows_a(h, h_mem[h][h_words - 1u]);
        } else if (action == 6u) {
            h_differ = fault_on("hliar") ? 0u : h_unlike_b(k);
            h_signature = h_sum_b(k, fault_on("hliar"));
            for (h = 0u; h < h_halves; h++) h_shows_b(h, h_word_b(h, h_mem[h][h_words - 1u], 15u));
        } else if (action == 3u) {
            h_sweeping = 1u; h_sweep_k = k; h_passes = 0u; h_differ = 0u;
        }
    }
    h_command = (v & 0x7FFFu) | (h_sweeping ? h_command & 0x8000u : v & 0x8000u);   /* the clock is not stopped under the machine */
}

/* s5b: what the 64 LUTs give now, each from the cell its six inputs choose. */
static void f_settle(void)
{
    unsigned n, j, y, at, on;
    for (n = 0; n < F_LUTS; n++) {
        y = f_order[n];
        for (at = 0, j = 0; j < F_INPUTS; j++) {
            on = f_on[y][j];
            at |= (on < F_INPUTS ? (pl_ram_addr >> on) & 1u : on == F_NOTHING ? 0u : f_out[on - F_LUTS]) << j;
        }
        f_out[y] = (unsigned char)((fault_on("fstuck") && y == 13u) ? 1u : e_cell[RAM_DEPTH * y + at]);
    }
}

/* s5b: a read of the register at an offset. */
static uint32_t f_rd(uint32_t off)
{
    uint32_t v = 0u, l;
    f_settle();
    switch (off) {
    case PL_ID:       return fault_on("plid") ? F_ID_WORD + 1u : F_ID_WORD;
    case PL_SCRATCH:  return e_word;
    case PL_COUNT:    v = pl_count; if (!fault_on("countstuck")) pl_count += 37u; return v;
    case PL_RAM_ADDR: return pl_ram_addr;
    case E_DATA:      for (l = 0; l < 32u; l++) v |= (uint32_t)f_out[32u * e_word + l] << l;
                      return v;
    case F_ONE:       return (uint32_t)f_out[f_one] << 31 | f_one;
    case F_DNA_LOW:   return f_dna_low;
    default:          return (fault_on("fdna") ? 0u : 0x80000000u) | f_dna_high;      /* F_DNA_HIGH */
    }
}

uint32_t hal_rd(uint32_t a)
{
    uint32_t v;
    if (design_g && a >= PL_BASE && a < PL_BASE + PL_SPAN && !(a & 3u)) {
        v = g_rd(a - PL_BASE);
        if (fault_at("plflip", ++n_pl_rd)) v ^= 0x1u;
        wait_over();
        printf("R %08x %08x\n", a, v);
        return v;
    }
    if (design_h && a >= PL_BASE && a < PL_BASE + PL_SPAN && !(a & 3u)) {
        v = h_rd(a - PL_BASE);
        if (fault_at("plflip", ++n_pl_rd)) v ^= 0x1u;
        wait_over();
        printf("R %08x %08x\n", a, v);
        return v;
    }
    if (design_f && a >= PL_BASE && a < PL_BASE + PL_SPAN && !(a & 3u)) {
        v = f_rd(a - PL_BASE);
        if (fault_at("plflip", ++n_pl_rd)) v ^= 0x1u;
        wait_over();
        printf("R %08x %08x\n", a, v);
        return v;
    }
    if (design_e && a >= PL_BASE && a < PL_BASE + PL_SPAN && !(a & 3u)) {
        v = e_rd(a - PL_BASE);
        if (fault_at("plflip", ++n_pl_rd)) v ^= 0x1u;
        wait_over();
        printf("R %08x %08x\n", a, v);
        return v;
    }
    if (design_d && a >= PL_BASE && a < PL_BASE + PL_SPAN && !(a & 3u)) {
        v = d_rd(a - PL_BASE);
        wait_over();
        printf("R %08x %08x\n", a, v);
        return v;
    }
    if (design_c && a >= PL_BASE && a < PL_BASE + PL_SPAN && !(a & 3u)) {
        v = c_rd(a - PL_BASE);
        wait_over();
        printf("R %08x %08x\n", a, v);
        return v;
    }
    switch (a) {
    case DEVCFG_CTRL:    v = reg_ctrl; break;
    case DEVCFG_MCTRL:   v = reg_mctrl; break;
    case DEVCFG_INT_STS: v = reg_sts; if (done_pending) { done_pending = 0; reg_sts |= 0x00001000u; }
                         if (late_drop == 2) { late_drop = 0; reg_sts &= ~STS_PCFG_DONE; }
                         if (v & 0x00001000u) {                               /* this read shows the command done */
                             if (late_err) { late_err = 0; reg_sts |= 0x00040000u; }
                             if (late_drop == 1) late_drop = 2;
                         }
                         if (polling && watch) printf("WATCH %u %u\n", n_dma, *watch);
                         break;
    case DEVCFG_STATUS:  v = reg_status; break;
    case L2C_CTRL:       v = fault_on("l2") ? L2C_ENABLE : 0u; break;
    case SLCR_LVL_SHFTR_EN:  v = slcr_word[0]; break;
    case SLCR_FPGA_RST_CTRL: v = slcr_word[1]; break;
    case SLCR_FPGA0_CLK:     v = slcr_word[2]; break;
    case SLCR_PLL_STATUS:    v = slcr_word[3]; break;
    case PL_BASE + PL_ID:       v = fault_on("plid") ? 0x53324132u : design_b ? B_ID_WORD : PL_ID_WORD; break;
    case PL_BASE + PL_SCRATCH:  v = design_b ? b_site : pl_scratch; break;
    case PL_BASE + PL_COUNT:    v = pl_count; if (!fault_on("countstuck")) pl_count += 37u; break;
    case PL_BASE + PL_RAM_ADDR: v = pl_ram_addr; break;
    case PL_BASE + PL_RAM_DATA: v = !design_b ? pl_ram[pl_ram_addr] : (b_site & 0x7Fu) < B_SITES ? b_ram[b_site & 0x7Fu][pl_ram_addr] : 0u; break;
    case PL_BASE + PL_SRL_ADDR: v = design_b ? 0u : pl_srl_addr; break;
    case PL_BASE + PL_SRL_DATA: if (design_b) {         /* s2b: the reading over all sites */
                                    uint32_t any = 0u, all = 0xFu, par = 0u; unsigned s;
                                    for (s = 0; s < B_SITES; s++) { uint32_t x = b_ram[s][pl_ram_addr]; any |= x; all &= x; par ^= x; }
                                    v = any | all << 4 | par << 8; break;
                                }
                                v = pl_srl[pl_srl_addr] ^ ((fault_on("srlmoves") && n_srl_reads++ >= SRL_DEPTH + 3u) ? 0x2u : 0u); break;
    case PL_BASE + PL_WRITES:   v = (pl_ram_writes + (fault_on("plcount") ? 1u : 0u)) | pl_srl_shifts << 16; break;
    default:             v = 0; printf("VIOLATION read %08x\n", a); wild(); break;
    }
    if (a >= PL_BASE && a < PL_BASE + PL_SPAN && fault_at("plflip", ++n_pl_rd)) v ^= 0x1u;
    if (a != DEVCFG_INT_STS) wait_over();
    printf("R %08x %08x\n", a, v);
    return v;
}

void hal_wr(uint32_t a, uint32_t v)
{
    wait_over();
    printf("W %08x %08x\n", a, v);
    if (design_c && a >= PL_BASE && a < PL_BASE + PL_SPAN) { c_wr(a, v); return; }
    if (design_d && a >= PL_BASE && a < PL_BASE + PL_SPAN) { d_wr(a, v); return; }
    if (design_g && a >= PL_BASE && a < PL_BASE + PL_SPAN) { g_wr(a, v); return; }
    if (design_h && a >= PL_BASE && a < PL_BASE + PL_SPAN) { h_wr(a, v); return; }
    if (design_f && a >= PL_BASE && a < PL_BASE + PL_SPAN) {
        if (a == PL_BASE + PL_SCRATCH)       e_word = v & 1u;
        else if (a == PL_BASE + PL_RAM_ADDR) pl_ram_addr = v & (RAM_DEPTH - 1u);
        else if (a == PL_BASE + F_ONE)       f_one = v & (F_LUTS - 1u);
        else { printf("VIOLATION write %08x: no register of s5b that is written\n", a); wild(); }
        return;
    }
    if (design_e && a >= PL_BASE && a < PL_BASE + PL_SPAN) {
        if (a == PL_BASE + PL_SCRATCH)       e_word = v & (E_WORDS - 1u);
        else if (a == PL_BASE + PL_RAM_ADDR) pl_ram_addr = v & (RAM_DEPTH - 1u);
        else { printf("VIOLATION write %08x: no register of s5a that is written\n", a); wild(); }
        return;
    }
    switch (a) {
    case DEVCFG_INT_STS:  if (v != STS_SEU_ERR && fault_at("preclear", n_dma + 1u)) reg_sts |= 0x00040000u;
                          if (!fault_on("stale")) reg_sts &= ~(fault_on("donestays") ? v & ~0x00001000u : v); else reg_sts |= 0x00000800u;
                          if (v == STS_SEU_ERR && fault_on("bit5stays")) reg_sts |= STS_SEU_ERR;
                          if (v == STS_SEU_ERR && fault_on("clearerr")) reg_sts |= 0x00040000u;
                          if (v != STS_CLEAR_MASK && v != STS_DONE_MASK && v != STS_SEU_ERR) printf("VIOLATION INT_STS write %08x\n", v);
                          if (drop_on_next_clear) { drop_on_next_clear = 0; reg_sts &= ~STS_PCFG_DONE; }
                          break;
    case DEVCFG_DMA_SRC:  dma_src = v; break;
    case DEVCFG_DMA_DST:  dma_dst = v; break;
    case DEVCFG_DMA_SLEN: dma_slen = v; break;
    case DEVCFG_DMA_DLEN: if (stored) printf("VIOLATION a transfer queued with a store to memory that no barrier stands behind\n");
                          dma_execute(v); polling = 1; unread = 1; break;
    case PL_BASE + PL_SCRATCH:  if (design_b) { b_site = v & 0x17Fu; break; }
                                pl_scratch = fault_on("scratchstuck") ? v & ~0x00000080u : v; break;
    case PL_BASE + PL_RAM_ADDR: pl_ram_addr = v & (RAM_DEPTH - 1u); break;
    case PL_BASE + PL_RAM_DATA: if (design_b) {         /* s2b: into the site named, or into every site */
                                    unsigned s;
                                    for (s = 0; s < B_SITES; s++)
                                        if ((b_site & 0x100u) ? !(fault_on("bmiss") && s == 7u) : (b_site & 0x7Fu) == s)
                                            b_ram[s][pl_ram_addr] = v & 0xFu & ~((fault_on("bstuck") && s == 5u && pl_ram_addr == 5u) ? 0x4u : 0u);
                                    pl_ram_writes = (pl_ram_writes + 1u) & 0xFFFFu; break;
                                }
                                pl_ram[pl_ram_addr] = (fault_on("ramstuck") && pl_ram_addr == 5u) ? v & 0xBu : v & 0xFu;
                                if (fault_on("ramwild")) pl_ram[(pl_ram_addr + 1u) & (RAM_DEPTH - 1u)] = v & 0xFu;
                                pl_ram_writes = (pl_ram_writes + 1u) & 0xFFFFu; break;
    case PL_BASE + PL_SRL_ADDR: if (design_b) { printf("VIOLATION write %08x: no register of s2b\n", a); break; }
                                pl_srl_addr = v & (SRL_DEPTH - 1u); break;
    case PL_BASE + PL_SRL_DATA: if (design_b) { printf("VIOLATION write %08x: read only in s2b\n", a); break; }
                                {                       /* a write shifts: the design does it, this prober must never ask for it */
                                    unsigned k;
                                    for (k = 0; k < SRL_DEPTH; k++) pl_srl[k] ^= srl_o[k];   /* S4.4c: what writes turned over, taken out */
                                    for (k = SRL_DEPTH - 1u; k > 0u; k--) pl_srl[k] = pl_srl[k - 1u];
                                    pl_srl[0] = v & 0xFu; pl_srl_shifts = (pl_srl_shifts + 1u) & 0xFFFFu;
                                    for (k = 0; k < SRL_DEPTH; k++) {                         /* and put where SM_SRLW says it shows after a shift */
                                        if (srlw_shift == 0 && k + 1u < SRL_DEPTH) pl_srl[k + 1u] ^= srl_w[k];
                                        if (srlw_shift == 1) pl_srl[k] ^= srl_w[k];
                                    }
                                    memset(srl_w, 0, sizeof srl_w); memset(srl_o, 0, sizeof srl_o); memset(srl_px, 0, sizeof srl_px);
                                    if (!shifts_allowed) printf("VIOLATION shift %08x\n", v);
                                } break;
    default: printf("VIOLATION write %08x\n", a); wild(); break;
    }
}

uint32_t hal_mem_rd(uint32_t a)
{
    uint32_t form = ddr[(WBLK_ADDR - DDR_BASE) / 4u];   /* the write block's mark: where its list of entries stands, and how long it is */
    uint32_t entries = form == WBLK3_MAGIC_VALUE ? WB3_ENTRIES : WB_ENTRIES, n_entries = form == WBLK3_MAGIC_VALUE ? WB3_N_ENTRIES : WB_N_ENTRIES;
    wait_over();
    if (unread) { printf("VIOLATION a word of memory read after a transfer with no barrier between\n"); unread = 0; }
    if (!(in(a, RESULT_ADDR, RESULT_MAX_WORDS) || in(a, PARAM_ADDR, PARAM_WORDS) || in(a, DST_BUF, DATA2_WORDS)
          || in(a, LIST_ADDR, LIST_MAX) || in(a, ACC_ADDR, 2u * ACC_MAX)
          || (stage10 && (in(a, WBLK_ADDR, form == WBLK3_MAGIC_VALUE ? WBLK3_WORDS : form == WBLK2_MAGIC_VALUE ? WBLK2_WORDS : WBLK_WORDS) || in(a, WR_BUF, WSTREAM_WORDS)))))
        { printf("VIOLATION memory read %08x\n", a); wild(); return 0; }
    if (stage10 && n_dma && a == WBLK_ADDR + 4u * entries && fault_on("blkfar")) return ddr[(a - DDR_BASE) / 4u] + 1u;
    if (stage10 && n_dma && a == WBLK_ADDR + 4u * (entries + 1u) && fault_on("blkflip")) return 3u << 8 | 5u;
    if (stage10 && n_dma && a == WBLK_ADDR + 4u * (entries + 1u) && fault_on("blkbit")) return 3u << 8 | 40u;
    if (stage10 && n_dma && a == WBLK_ADDR + 4u * n_entries && fault_on("blkn")) return 4096u;
    if (stage10 && n_dma && a == WBLK_ADDR + 4u * (entries + 2u) && fault_on("blkname")) return (FRAME_WORDS + 3u) << 8 | 16u;
    if (stage10 && n_dma && a == WBLK_ADDR + 4u * (entries + 3u) && fault_on("blktwice")) return ddr[(WBLK_ADDR - DDR_BASE) / 4u + entries + 2u];
    if (stage10 && n_dma && a == PARAM_ADDR + 4u * P_PL_WRITE && fault_on("parother")) return ddr[(a - DDR_BASE) / 4u] & ~PL_WRITE_OTHER;
    if (stage10 && n_dma && a == PARAM_ADDR + 4u * P_COR1 && fault_on("parcor1")) return ddr[(a - DDR_BASE) / 4u] | COR1_RBCRC_EN;
    if (n_dma && in(a, LIST_ADDR, LIST_MAX)) {                                /* the list of reads changed after it was held to its form */
        if (fault_at("listlong", (a - LIST_ADDR) / 4u)) return (ddr[(a - DDR_BASE) / 4u] & 0x0FFFFFFFu) | 4u << 28;
        if (fault_at("listout", (a - LIST_ADDR) / 4u))  return ddr[(a - DDR_BASE) / 4u] | 0x0FFFFFFFu;
    }
    if (stage10 && n_dma && in(a, ACC_ADDR, 2u * ACC_MAX)) {                  /* S4: the list of accesses changed after it was held to its form */
        unsigned e = (a - ACC_ADDR) / 8u; int second = (a - ACC_ADDR) / 4u & 1u;
        if (fault_at("accmark", e))   return second ? MARK_WRITE : A_MARK;
        if (fault_at("accoff", e))    return second ? MARK_WRITE : (0x100u | A_MARK);
        if (fault_at("accentry", e))  return second ? (MARK_WRITE | 7u << 8) : A_MARK;
        if (fault_at("accbeyond", e)) return second ? (MARK_WRITE | 200u << 8) : A_MARK;
    }
    return ddr[(a - DDR_BASE) / 4u];
}

void hal_mem_wr(uint32_t a, uint32_t v)
{
    wait_over();
    if (!(in(a, RESULT_ADDR, RESULT_MAX_WORDS) || in(a, CMD_BUF, STREAM_WORDS) || in(a, DST_BUF, DATA2_WORDS)
          || (stage10 && in(a, WR_BUF, WSTREAM_WORDS))))
        { printf("VIOLATION memory write %08x\n", a); wild(); return; }
    if (stage10 && in(a, WR_BUF, WSTREAM_WORDS) && fault_at("wbuf", (a - WR_BUF) / 4u)) v ^= 0x00000100u;   /* S4: the buffer does not hold what was written to it */
    ddr[(a - DDR_BASE) / 4u] = v;
    wrote[(a - DDR_BASE) / 4u] = 1;
    stored = 1;
    if (stage10 && a == WR_BUF + 4u * (WSTREAM_WORDS - 1u) && fault_at("wgone", ++n_built)) reg_sts = 0u;   /* S4: the buffer of a write is built, and the status is gone */
}

uint32_t hal_cpu(int which) { wait_over(); return which == CPU_SCTLR ? sctlr : 0xC0DE0000u | (uint32_t)which; }
void hal_putc(char c) { wait_over(); if (uart_n < sizeof uart - 1) uart[uart_n++] = c; }

static int load_words(const char *path, uint32_t *out, unsigned max)
{
    FILE *f = fopen(path, "r"); unsigned n = 0; unsigned long v;
    if (!f) return -1;
    while (n < max && fscanf(f, "%lx", &v) == 1) out[n++] = (uint32_t)v;
    fclose(f);
    return (int)n;
}

int main(int argc, char **argv)
{
    uint32_t s[STREAM_WORDS], c[CLEANUP_WORDS], w[4096]; unsigned i; int n;
    if (argc >= 3 && !strcmp(argv[1], "gen")) {
        sm_readback_stream((uint32_t)strtoul(argv[2], 0, 16), s); sm_cleanup_stream(c);
        for (i = 0; i < STREAM_WORDS; i++) printf("%08x%c", s[i], i + 1 < STREAM_WORDS ? ' ' : '\n');
        for (i = 0; i < CLEANUP_WORDS; i++) printf("%08x%c", c[i], i + 1 < CLEANUP_WORDS ? ' ' : '\n');
        return 0;
    }
    if (argc >= 4 && !strcmp(argv[1], "genframes")) {
        uint32_t f[FARRD_WORDS];
        sm_frames_stream((uint32_t)strtoul(argv[2], 0, 16), (uint32_t)strtoul(argv[3], 0, 10), s); sm_far_read_stream(f);
        for (i = 0; i < STREAM_WORDS; i++) printf("%08x%c", s[i], i + 1 < STREAM_WORDS ? ' ' : '\n');
        for (i = 0; i < FARRD_WORDS; i++) printf("%08x%c", f[i], i + 1 < FARRD_WORDS ? ' ' : '\n');
        return 0;
    }
    if (argc >= 3 && !strcmp(argv[1], "genreg")) {      /* the stream that reads one word of register <n> of the prober's list */
        uint32_t f[FARRD_WORDS];
        sm_reg_read_stream((uint32_t)strtoul(argv[2], 0, 10), f);
        for (i = 0; i < FARRD_WORDS; i++) printf("%08x%c", f[i], i + 1 < FARRD_WORDS ? ' ' : '\n');
        return 0;
    }
    if (argc >= 4 && !strcmp(argv[1], "genwrite")) {    /* S4: the words of a write before the two frames, and those after them */
        uint32_t h[WS_DATA], t[WSTREAM_WORDS - WS_TAIL];
        sm_write_head((uint32_t)strtoul(argv[2], 0, 16), (uint32_t)strtoul(argv[3], 0, 16), h); sm_write_tail(t);
        for (i = 0; i < WS_DATA; i++) printf("%08x%c", h[i], i + 1 < WS_DATA ? ' ' : '\n');
        for (i = 0; i < WSTREAM_WORDS - WS_TAIL; i++) printf("%08x%c", t[i], i + 1 < WSTREAM_WORDS - WS_TAIL ? ' ' : '\n');
        return 0;
    }
    if (argc >= 4 && !strcmp(argv[1], "guardwrite")) {  /* S4: the write guard on a stream, put where a write is built */
        stage10 = 1;
        for (i = 0; i + 4 < (unsigned)argc + 0u && i < WSTREAM_WORDS + 8u; i++) ddr[(WR_BUF - DDR_BASE) / 4u + i] = (uint32_t)strtoul(argv[4 + i], 0, 16);
        printf("%08x\n", sm_guard_write(i, (uint32_t)strtoul(argv[2], 0, 16), (uint32_t)strtoul(argv[3], 0, 16)));
        return 0;
    }
    if (argc >= 5 && !strcmp(argv[1], "guard")) {
        for (i = 0; i + 5 < (unsigned)argc + 0u && i < 4096; i++) w[i] = (uint32_t)strtoul(argv[5 + i], 0, 16);
        printf("%08x\n", sm_guard(w, i, (uint32_t)strtoul(argv[2], 0, 16), (uint32_t)strtoul(argv[3], 0, 16), (uint32_t)strtoul(argv[4], 0, 16)));
        return 0;
    }
    if (argc >= 5 && !strcmp(argv[1], "run")) {
        static uint32_t all[MAX_FRAMES * (FRAME_WORDS + 1)];
        FILE *f; unsigned long rc; uint32_t total;
        fault = getenv("SM_FAULT");
        bit5_rule = getenv("SM_BIT5") && !strcmp(getenv("SM_BIT5"), "rule");
        if (getenv("SM_QUIET4")) {
            FILE *m = fopen(getenv("SM_QUIET4"), "r"); unsigned long v[8]; int r, j;
            if (!m) return 2;
            while ((r = fscanf(m, "%lu %lu %lu %lu %lu %lu %lu %lu", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6], &v[7])) != EOF) {
                if (r != 8 || n_quiet4 >= MAX_QUIET4) { fclose(m); return 2; }   /* a line that is no set of four, or more sets than there is room for */
                for (j = 0; j < 4; j++) {
                    if (v[2 * j] >= FRAME_WORDS || v[2 * j + 1] >= 32) { fclose(m); return 2; }
                    quiet4[n_quiet4].word[j] = (uint32_t)v[2 * j]; quiet4[n_quiet4].bit[j] = (uint32_t)v[2 * j + 1];
                }
                n_quiet4++;
            }
            fclose(m);
        }
        if (getenv("SM_DIRTY"))                         /* memory as a board has it: not zero when the prober starts */
            for (i = 0; i < DDR_WORDS; i++) ddr[i] = DIRTY(i);
        far_skips_data_only = getenv("SM_FAR_RULE") && !strcmp(getenv("SM_FAR_RULE"), "skipdata");
        far_skips = far_skips_data_only || (getenv("SM_FAR_RULE") && !strcmp(getenv("SM_FAR_RULE"), "skip"));
        if (getenv("SM_SUCC")) {
            const char *s = getenv("SM_SUCC"); char *e;
            while (*s && n_succ < 96) {
                succ_from[n_succ] = (uint32_t)strtoul(s, &e, 16); if (*e != ':') return 2;
                succ_to[n_succ++] = (uint32_t)strtoul(e + 1, &e, 16);
                s = *e == ',' ? e + 1 : e;
                if (*e && *e != ',') return 2;
            }
        }
        if (getenv("SM_SHOWS")) {
            const char *s = getenv("SM_SHOWS"); char *e;
            while (*s && n_shows < 32) {
                shows_at[n_shows] = (uint32_t)strtoul(s, &e, 16); if (*e != ':') return 2;
                shows_what[n_shows++] = (uint32_t)strtoul(e + 1, &e, 16);
                s = *e == ',' ? e + 1 : e;
                if (*e && *e != ',') return 2;
            }
        }
        n = load_words(argv[2], all, MAX_FRAMES * (FRAME_WORDS + 1));
        if (n < 0 || n % (int)(FRAME_WORDS + 1)) return 2;
        for (i = 0; i < (unsigned)n / (FRAME_WORDS + 1); i++) {
            f_far[i] = all[i * (FRAME_WORDS + 1)];
            memcpy(f_words[i], &all[i * (FRAME_WORDS + 1) + 1], sizeof f_words[i]);
        }
        n_frames = (unsigned)n / (FRAME_WORDS + 1);
        if (load_words(argv[3], &ddr[(PARAM_ADDR - DDR_BASE) / 4u], PARAM_WORDS) < 0) return 2;
        if (getenv("SM_LIST") && load_words(getenv("SM_LIST"), &ddr[(LIST_ADDR - DDR_BASE) / 4u], LIST_MAX + 8u) < 0) return 2;
        if (getenv("SM_ACC") && load_words(getenv("SM_ACC"), &ddr[(ACC_ADDR - DDR_BASE) / 4u], 2u * ACC_MAX + 8u) < 0) return 2;
        if (getenv("SM_WBLK") && load_words(getenv("SM_WBLK"), &ddr[(WBLK_ADDR - DDR_BASE) / 4u], WBLK3_WORDS + 8u) < 0) return 2;
        stage10 = ddr[(PARAM_ADDR - DDR_BASE) / 4u + P_MAGIC] == PARAM_MAGIC && ddr[(PARAM_ADDR - DDR_BASE) / 4u + P_STAGE] == 10u;
        shifts_allowed = getenv("SM_SHIFTS") && !strcmp(getenv("SM_SHIFTS"), "allowed");
        if (getenv("SM_SRLW")) {                        /* S4.4c: what a write to a place of a shift register does; a word that is none of these is refused */
            char said[128], *w; static const char *const words[] = { "unkept", "alone", "out:none", "out:next", "out:before", "out:other", "shift:same", "shift:nowhere",
                                                                   "inverted:unkept" };
            if (strlen(getenv("SM_SRLW")) >= sizeof said) return 2;
            strcpy(said, getenv("SM_SRLW"));
            for (w = strtok(said, ","); w; w = strtok(NULL, ",")) {
                unsigned q;
                for (q = 0; q < sizeof words / sizeof words[0]; q++) if (!strcmp(w, words[q])) break;
                if (q == 0) srlw_unkept = 1; else if (q == 1) srlw_alone = 1; else if (q <= 5) srlw_out = (int)q - 1; else if (q <= 7) srlw_shift = (int)q - 5;
                else if (q == 8) srlw_inv_unkept = 1;
                else return 2;
            }
        }
        if (getenv("SM_RAMMAP")) {
            FILE *m = fopen(getenv("SM_RAMMAP"), "r"); unsigned long a, b, c, d, e, g;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lu %lu %lx %lu %lu %lu", &a, &b, &c, &d, &e, &g);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 6 || n_places >= MAX_PLACES) { fclose(m); return 2; }   /* a line that is no place — one cut short too — or more places than there is room for */
                if (a >= RAM_DEPTH || b >= 4u || d >= FRAME_WORDS || e >= 32u || g > 1u) return 2;
                place[n_places].addr = (uint32_t)a; place[n_places].mem = (uint32_t)b; place[n_places].far = (uint32_t)c;
                place[n_places].word = (uint32_t)d; place[n_places].bit = (uint32_t)e; place[n_places].inv = (uint32_t)g; n_places++;
            }
            fclose(m);
        }
        if (getenv("SM_SRLMAP")) {
            FILE *m = fopen(getenv("SM_SRLMAP"), "r"); unsigned long a, b, c, d, e, g;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lu %lu %lx %lu %lu %lu", &a, &b, &c, &d, &e, &g);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 6 || n_srl_places >= MAX_PLACES) { fclose(m); return 2; }   /* a line that is no place — one cut short too — or more places than there is room for */
                if (a >= SRL_DEPTH || b >= 8u || d >= FRAME_WORDS || e >= 32u || g > 1u) return 2;
                srl_place[n_srl_places].addr = (uint32_t)a; srl_place[n_srl_places].mem = (uint32_t)b; srl_place[n_srl_places].far = (uint32_t)c;
                srl_place[n_srl_places].word = (uint32_t)d; srl_place[n_srl_places].bit = (uint32_t)e; srl_place[n_srl_places].inv = (uint32_t)g; n_srl_places++;
            }
            fclose(m);
        }
        design_b = getenv("SM_DESIGN") && !strcmp(getenv("SM_DESIGN"), "s2b");
        if (design_b && getenv("SM_BINIT")) {
            FILE *m = fopen(getenv("SM_BINIT"), "r"); unsigned long long w; unsigned n = 0, a;
            if (!m) return 2;
            while (n < 4u * B_SITES && fscanf(m, "%llx", &w) == 1) {
                for (a = 0; a < RAM_DEPTH; a++) b_ram[n / 4u][a] |= (uint32_t)((w >> a) & 1u) << (n % 4u);
                n++;
            }
            fclose(m);
            if (n != 4u * B_SITES) return 2;
        }
        if (design_b && getenv("SM_BMAP")) {
            FILE *m = fopen(getenv("SM_BMAP"), "r"); unsigned long s, a, b, c, d, e, g;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lu %lu %lu %lx %lu %lu %lu", &s, &a, &b, &c, &d, &e, &g);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 7 || n_bplaces >= MAX_BPLACES) { fclose(m); return 2; }   /* a line that is no place — one cut short too — or more places than there is room for */
                if (s >= B_SITES || a >= RAM_DEPTH || b >= 4u || d >= FRAME_WORDS || e >= 32u || g > 1u) return 2;
                b_place[n_bplaces].site = (uint32_t)s; b_place[n_bplaces].addr = (uint32_t)a; b_place[n_bplaces].mem = (uint32_t)b;
                b_place[n_bplaces].far = (uint32_t)c; b_place[n_bplaces].word = (uint32_t)d; b_place[n_bplaces].bit = (uint32_t)e;
                b_place[n_bplaces].inv = (uint32_t)g; n_bplaces++;
            }
            fclose(m);
            qsort(b_place, n_bplaces, sizeof b_place[0], by_far);
        }
        design_c = getenv("SM_DESIGN") && !strcmp(getenv("SM_DESIGN"), "s3a");
        if (design_c && fault_on("probesinit")) c_probes = C_PROBES_INIT ^ 1u;
        if (design_c && getenv("SM_FFMAP")) {
            FILE *m = fopen(getenv("SM_FFMAP"), "r"); unsigned long a, c, d, e, g;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lu %lx %lu %lu %lu", &a, &c, &d, &e, &g);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 5 || n_ff_places >= MAX_FFPLACES) { fclose(m); return 2; }   /* a line that is no place — one cut short too — or more places than there is room for */
                if (a >= FF_KINDS || d >= FRAME_WORDS || e >= 32u || g > 1u) return 2;
                ff_place[n_ff_places].probe = (uint32_t)a; ff_place[n_ff_places].far = (uint32_t)c; ff_place[n_ff_places].word = (uint32_t)d;
                ff_place[n_ff_places].bit = (uint32_t)e; ff_place[n_ff_places].inv = (uint32_t)g; n_ff_places++;
            }
            fclose(m);
        }
        design_d = getenv("SM_DESIGN") && !strcmp(getenv("SM_DESIGN"), "s3b");
        if (design_d) {
            uint32_t s;
            for (s = 0; s < D_SITES; s++) {              /* the arithmetic of s2b's initial values (docs/s2_plan.md, section 46), of memory s + 1 */
                unsigned long long x = 0x9E3779B97F4A7C15ull * (s + 1u);
                x ^= x >> 29; x *= 0xBF58476D1CE4E5B9ull; x ^= x >> 32;
                d_init[s] = s == D_AS_S3A ? 0x69u : (uint32_t)(x & 0xFFu);
            }
            memcpy(d_probes, d_init, sizeof d_probes);
            if (fault_on("probesinit")) d_probes[0] ^= 1u;   /* what the flip-flop holds after the load; what the design was made with — and INIT writes — is as it was */
        }
        if (design_d && getenv("SM_DMAP")) {
            FILE *m = fopen(getenv("SM_DMAP"), "r"); unsigned long a, c, d, e, g;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lu %lx %lu %lu %lu", &a, &c, &d, &e, &g);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 5 || n_dplaces >= MAX_DPLACES) { fclose(m); return 2; }   /* a line that is no place — one cut short too — or more places than there is room for */
                if (a >= D_FF_KINDS || d >= FRAME_WORDS || e >= 32u || g > 1u) { fclose(m); return 2; }
                d_place[n_dplaces].ff = (uint32_t)a; d_place[n_dplaces].far = (uint32_t)c; d_place[n_dplaces].word = (uint32_t)d;
                d_place[n_dplaces].bit = (uint32_t)e; d_place[n_dplaces].inv = (uint32_t)g; n_dplaces++;
            }
            fclose(m);
            qsort(d_place, n_dplaces, sizeof d_place[0], d_by_far);
        }
        design_e = getenv("SM_DESIGN") && !strcmp(getenv("SM_DESIGN"), "s5a");
        design_f = getenv("SM_DESIGN") && !strcmp(getenv("SM_DESIGN"), "s5b");
        if ((design_e || design_f) && getenv("SM_EINIT")) {
            FILE *m = fopen(getenv("SM_EINIT"), "r"); unsigned long long w; unsigned n = 0, a, luts = design_f ? F_LUTS : E_LUTS;
            if (!m) return 2;
            while (n < luts && fscanf(m, "%llx", &w) == 1) {
                for (a = 0; a < RAM_DEPTH; a++) e_cell[RAM_DEPTH * n + a] = (unsigned char)((w >> a) & 1u);
                n++;
            }
            fclose(m);
            if (n != luts) return 2;
        }
        if (design_f) {                                  /* what the inputs hang on, and the order in which the LUTs settle */
            unsigned y, j, n = 0, placed[F_LUTS] = {0}, more = 1;
            for (y = 0; y < F_LUTS; y++) for (j = 0; j < F_INPUTS; j++) f_on[y][j] = (unsigned char)j;
            if (getenv("SM_FNETS")) {
                FILE *m = fopen(getenv("SM_FNETS"), "r"); char word[16]; unsigned long x;
                if (!m) return 2;
                for (y = 0; y < F_LUTS; y++)
                    for (j = 0; j < F_INPUTS; j++) {
                        if (fscanf(m, "%15s", word) != 1) { fclose(m); return 2; }
                        if (!strcmp(word, "z")) { f_on[y][j] = F_NOTHING; continue; }
                        x = strtoul(word + 1, NULL, 10);
                        if ((word[0] != 'r' && word[0] != 'l') || !word[1] || x >= (word[0] == 'r' ? F_INPUTS : F_LUTS)) { fclose(m); return 2; }
                        f_on[y][j] = (unsigned char)(word[0] == 'r' ? x : F_LUTS + x);
                    }
                fclose(m);
            }
            while (more)                                 /* a LUT is placed once every LUT it hangs on is */
                for (more = 0, y = 0; y < F_LUTS; y++) {
                    for (j = 0; !placed[y] && j < F_INPUTS; j++) if (f_on[y][j] >= F_LUTS && !placed[f_on[y][j] - F_LUTS]) break;
                    if (!placed[y] && j == F_INPUTS) { placed[y] = 1; f_order[n++] = (unsigned char)y; more = 1; }
                }
            if (n != F_LUTS) return 2;                   /* nets that go round */
            if (getenv("SM_DNA")) {
                unsigned long long d = strtoull(getenv("SM_DNA"), NULL, 16);
                if (d >> 57) return 2;
                f_dna_low = (uint32_t)d; f_dna_high = (uint32_t)(d >> 32);
            }
        }
        if ((design_e || design_f) && getenv("SM_EMAP")) {
            FILE *m = fopen(getenv("SM_EMAP"), "r"); unsigned long c, d, e, g, n, x;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lx %lu %lu %lu %lu", &c, &d, &e, &g, &n);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 5 || n_eplaces >= MAX_EPLACES) { fclose(m); return 2; }   /* a line that is no place — one cut short too — or more places than there is room for */
                if (d >= FRAME_WORDS || e >= 32u || g > 1u || !n || n > MAX_ECELLS - n_ecells) { fclose(m); return 2; }
                e_place[n_eplaces].far = (uint32_t)c; e_place[n_eplaces].word = (uint32_t)d; e_place[n_eplaces].bit = (uint32_t)e;
                e_place[n_eplaces].inv = (uint32_t)g; e_place[n_eplaces].first = n_ecells; e_place[n_eplaces].n = (uint32_t)n; n_eplaces++;
                while (n--) {
                    if (fscanf(m, "%lu", &x) != 1 || x >= (design_f ? F_LUTS : E_LUTS) * RAM_DEPTH) { fclose(m); return 2; }
                    e_of[n_ecells++] = (uint16_t)x;
                }
            }
            fclose(m);
            qsort(e_place, n_eplaces, sizeof e_place[0], e_by_far);
        }
        design_g = getenv("SM_DESIGN") && !strcmp(getenv("SM_DESIGN"), "bram_a");
        if (design_g) {
            unsigned s, w;
            if (getenv("SM_BRAM") && (sscanf(getenv("SM_BRAM"), "%u %u", &g_sites, &g_words) != 2 || !g_sites || g_sites > G_SITES || !g_words || g_words > G_WORDS)) return 2;
            for (s = 0u; s < g_sites; s++) for (w = 0u; w < g_words; w++) g_mem[s][w] = g_content(24u, s, w);
            if (fault_on("ginit")) g_mem[g_sites - 1u][1] ^= 0x200000000ull;
            if (getenv("SM_DNA")) {
                unsigned long long d = strtoull(getenv("SM_DNA"), NULL, 16);
                if (d >> 57) return 2;
                f_dna_low = (uint32_t)d; f_dna_high = (uint32_t)(d >> 32);
            }
        }
        if (design_g && getenv("SM_GMAP")) {
            FILE *m = fopen(getenv("SM_GMAP"), "r"); unsigned long c, d, e, g, n, x;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lx %lu %lu %lu %lu", &c, &d, &e, &g, &n);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 5 || n_gplaces >= MAX_GPLACES) { fclose(m); return 2; }
                if (d >= FRAME_WORDS || e >= 32u || g > 1u || !n || n > MAX_GCELLS - n_gcells) { fclose(m); return 2; }
                g_place[n_gplaces].far = (uint32_t)c; g_place[n_gplaces].word = (uint32_t)d; g_place[n_gplaces].bit = (uint32_t)e;
                g_place[n_gplaces].inv = (uint32_t)g; g_place[n_gplaces].first = n_gcells; g_place[n_gplaces].n = (uint32_t)n; n_gplaces++;
                while (n--) {
                    if (fscanf(m, "%lu", &x) != 1 || (x >> 16) >= g_sites || ((x >> 6) & 1023u) >= g_words || (x & 63u) >= G_WIDTH) { fclose(m); return 2; }
                    g_of[n_gcells++] = (uint32_t)x;
                }
            }
            fclose(m);
            qsort(g_place, n_gplaces, sizeof g_place[0], g_by_far);
        }
        design_h = getenv("SM_DESIGN") && !strcmp(getenv("SM_DESIGN"), "bram_b");
        if (design_h) {
            unsigned h, w;
            if (getenv("SM_BRAM") && (sscanf(getenv("SM_BRAM"), "%u %u", &h_halves, &h_words) != 2 || !h_halves || h_halves > H_HALVES || !h_words || h_words > G_WORDS)) return 2;
            for (h = 0u; h < h_halves; h++) for (w = 0u; w < h_words; w++) h_mem[h][w] = h_content(24u, h, w);
            if (fault_on("hinit")) h_mem[h_halves - 1u][1] ^= 0x20000u;
            if (getenv("SM_DNA")) {
                unsigned long long d = strtoull(getenv("SM_DNA"), NULL, 16);
                if (d >> 57) return 2;
                f_dna_low = (uint32_t)d; f_dna_high = (uint32_t)(d >> 32);
            }
        }
        if (design_h && getenv("SM_HMAP")) {
            FILE *m = fopen(getenv("SM_HMAP"), "r"); unsigned long c, d, e, g, n, x;
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lx %lu %lu %lu %lu", &c, &d, &e, &g, &n);
                if (r == EOF) break;                     /* the end of the file, with no place begun */
                if (r != 5 || n_hplaces >= MAX_HPLACES) { fclose(m); return 2; }
                if (d >= FRAME_WORDS || e >= 32u || g > 1u || !n || n > MAX_HCELLS - n_hcells) { fclose(m); return 2; }
                h_place[n_hplaces].far = (uint32_t)c; h_place[n_hplaces].word = (uint32_t)d; h_place[n_hplaces].bit = (uint32_t)e;
                h_place[n_hplaces].inv = (uint32_t)g; h_place[n_hplaces].first = n_hcells; h_place[n_hplaces].n = (uint32_t)n; n_hplaces++;
                while (n--) {
                    if (fscanf(m, "%lu", &x) != 1 || (x >> 15) >= h_halves || ((x >> 5) & 1023u) >= h_words || (x & 31u) >= H_WIDTH) { fclose(m); return 2; }
                    h_of[n_hcells++] = (uint32_t)x;
                }
            }
            fclose(m);
            qsort(h_place, n_hplaces, sizeof h_place[0], g_by_far);
        }
        if (design_h && getenv("SM_HGATE")) {
            FILE *m = fopen(getenv("SM_HGATE"), "r"); unsigned long v[6];
            if (!m) return 2;
            for (;;) {
                int r = fscanf(m, "%lu %lu %lu %lu %lu %lu", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5]);
                if (r == EOF) break;                     /* the end of the file, with no gate begun */
                if (r != 6 || n_hgates >= MAX_HGATES) { fclose(m); return 2; }
                if (v[0] >= FRAME_WORDS || v[1] >= 32u || v[2] > 1u || v[3] > 1u || v[4] > v[5] || v[5] >= 32u * FRAME_WORDS) { fclose(m); return 2; }
                h_gate[n_hgates].word = (uint32_t)v[0]; h_gate[n_hgates].bit = (uint32_t)v[1]; h_gate[n_hgates].reads = (uint32_t)v[2];
                h_gate[n_hgates].takes = (uint32_t)v[3]; h_gate[n_hgates].from = (uint32_t)v[4]; h_gate[n_hgates].to = (uint32_t)v[5]; n_hgates++;
            }
            fclose(m);
        }
        if (design_h && getenv("SM_HCHECK")) {
            FILE *m = fopen(getenv("SM_HCHECK"), "r"); unsigned long c; unsigned k;
            if (!m) return 2;
            for (k = 0; k < FRAME_WORDS * 32u; k++) {
                if (fscanf(m, "%lx", &c) != 1) { fclose(m); return 2; }
                h_check[k] = (uint32_t)c;
            }
            fclose(m);
            h_checked = 1;
        }
        if (fault_on("ctrl"))   reg_ctrl &= ~0x08000000u;
        if (fault_on("lpbk"))   reg_mctrl |= MCTRL_PCAP_LPBK;
        if (fault_on("nodone")) reg_sts &= ~STS_PCFG_DONE;
        if (fault_on("dcache")) sctlr |= 0x4u;
        if (fault_on("seu"))    reg_ctrl |= CTRL_SEU_EN;
        if (fault_on("lvl"))     slcr_word[0] = 0x0000000Au;
        if (fault_on("fpgarst")) slcr_word[1] = 0x00000001u;
        if (fault_on("fclk"))    slcr_word[2] = 0x00200A00u;
        if (fault_on("pll"))     slcr_word[3] = 0x0000003Bu;
        for (i = 0; i < SRL_DEPTH; i++)                 /* what the design loads into its four shift registers (pl/s2a) */
            pl_srl[i] = (0xA5C30F69u >> i & 1u) | (0x0F1E2D3Cu >> i & 1u) << 1 | (0x13579BDFu >> i & 1u) << 2 | (0xFEDCBA98u >> i & 1u) << 3;
        if (getenv("SM_CREG")) {
            const char *s = getenv("SM_CREG"); char *e;
            while (*s) {
                uint32_t *which = !strncmp(s, "idcode:", 7) ? &creg_idcode : !strncmp(s, "ctl0:", 5) ? &creg_ctl0 : !strncmp(s, "stat:", 5) ? &creg_stat
                                : !strncmp(s, "cor0:", 5) ? &creg_cor0 : !strncmp(s, "cor1:", 5) ? &creg_cor1 : 0;
                if (!which) return 2;
                *which = (uint32_t)strtoul(strchr(s, ':') + 1, &e, 16);
                s = *e == ',' ? e + 1 : e;
                if (*e && *e != ',') return 2;
            }
        }
        rc = sm_run();
        uart[uart_n] = 0;
        printf("SYNCS %u\n", n_sync);
        printf("UART");
        for (i = 0; i < uart_n; i++) printf(" %02x", (unsigned char)uart[i]);
        printf("\nRC %lx\n", rc);
        total = ddr[H_TOTAL_WORDS];
        if (total < HDR_WORDS || total > RESULT_MAX_WORDS) total = HDR_WORDS;
        if (getenv("SM_DIRTY")) {                       /* a result that holds a word nothing wrote is not handed out */
            unsigned long stale = 0;
            for (i = 0; i < total; i++) if (!wrote[i]) stale++;
            if (stale) { fprintf(stderr, "STALE %lu of the %lu words of the result were never written\n", stale, (unsigned long)total); return 4; }
        }
        f = fopen(argv[4], "wb");
        if (!f || fwrite(ddr, 4, total, f) != total) return 2;
        fclose(f);
        return 0;
    }
    return 64;
}
