#!/usr/bin/env python3
"""BRAM.12 to BRAM.14, the write side of block RAM: what a run of stage 10 is given — docs/bram_plan.md, sections 39
and 40.

    bramw_states.py                 prints the runs: the frames, the cells, and how large each result is

The design is bram_b (pl/bram_b/design.json), as BRAM.6 to BRAM.10 had it: a block RAM of 18 Kb at every site the part
has for one. BRAM.7 found by reading which bit of which frame is which cell of which memory
(evidence/bram_7_17A6/table.json), BRAM.8 held that to another content, and the table agrees with the database
(section 38). None of the three shows that the place takes a write.

**The questions**, each of a frame of block type 1, which no write of this project has been sent to:

    BRAM.12   a frame sent back as it was read, no bit turned: is it then what it was, and are the memories?
              run 0: one frame.  run 1: four frames, of four columns.
    BRAM.13   one cell turned over by a write and turned back by a second, as the design reads it.
              run 0: a data cell that holds 0, one that holds 1, a parity cell.  run 1: three others, the clock of the
              memories stopped while each write is made.  run 2: a cell of the SECOND frame of a write's stream
              turned over — is the second frame written? (In block type 0 it is not: docs/s4_plan.md, section 74.)
    BRAM.14   the sample: every memory once, eight a run; of each, one word of one frame, and in it up to four cells,
              each turned over and back.

**The rule**, fixed here before anything was sent. No frame address, word or bit is written in this program: all come
from the table and the census.

  * The memories in order: by the first frame the table has a cell of theirs in, then by the lowest word of a frame,
    then by their number. `g` is a memory's place in that order. Two that follow one another are a pair and share
    their frame; four pairs are a run of BRAM.14.
  * The frame of pair p: of the frames both have cells in that are not the last of their column, the
    ((37 p + 11) mod their number)-th. So the frame after a frame written is of the same column.
  * The word of a memory in its frame: of the words it has cells in there, the (g mod their number)-th.
  * The cells of a memory in that word, taken from the (7 g mod their number)-th on and round: the first parity cell
    that holds 0 and the first that holds 1, where the word has parity cells; then data cells, until two that hold 0
    and two that hold 1 are had, or the word has no more.
  * BRAM.13, runs 0 and 1: three memories a sixth of the order apart (run 0 from the first, run 1 from a sixth on),
    each in a frame of its own by the rule above with g for p: of the first a data cell that holds 0, of the second
    one that holds 1, of the third a parity cell — in the word of the rule, or the next of its frame that has one.
  * BRAM.13, run 2: the memory a quarter of the way through the order; of its frames that are not the first of their
    column the one the rule gives; the write is sent to the frame before it.
  * BRAM.12: the columns the table has cells in, in the census's order. Run 0 writes the frame of the rule (p the
    column's number) in the first; run 1 in the second, third, fifth and sixth.

**A run.** "The word" of a cell is read through port A and through port B where port B shows the cell. "The check"
is the design's own of every word of every memory against the content: how many differ. After a write of BRAM.13 and
BRAM.14: what the design recorded of its outputs since just before the write; the word; the check. Around the frames
of a state: the check with its signature, the check through port B, and — where no cell stands turned over — the
check against another content. **What depends on what a memory holds is an entry the prober compares (A_EXPECT)**,
so that a run whose memory is not as it must be ends there and writes nothing more; what the design says of its
outputs, its counter and the die's number are only recorded. Run 2 of BRAM.13 is the exception: after its write
nothing is compared, since either answer is its result.

**The list of reads.** BRAM.12 and BRAM.13 read columns whole — four in BRAM.12, the columns written in BRAM.13:
a result has no room for all six in every state. BRAM.14 reads the reads that deliver a frame written and the two
after it, and of all the reads of the columns with cells every sixth, from the run's number on. What a run does not
see in a frame it sees through the design: the check speaks for every cell.

Nothing here reads a result, and no database is read."""
from __future__ import annotations

import hashlib
import json
import sys
from array import array
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bram_states as sta  # noqa: E402
import bramb_states as bs  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_block2  # noqa: E402
from bram_decode import NO_PLACE, place_of  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES  # noqa: E402
from s5_5_states import schedule  # noqa: E402

DESIGN = bs.DESIGN
TABLE = ROOT / "evidence" / "bram_7_17A6" / "table.json"              # what BRAM.7 found: which bit is which cell of which memory
BLOCK_TYPE = bs.BLOCK_TYPE
STEPS = (12, 13, 14)
RUNS = {12: 2, 13: 3, 14: 15}                                         # with the stored table; a test holds it
CONTENT = {12: bs.LOADED_WITH, 13: bs.LOADED_WITH, 14: bs.CONFIRMS}   # as loaded; and w19, which BRAM.8 read over every address
A_RUN, A_PAIR = 8, 2                                                  # memories a run of BRAM.14; memories that share a frame
SHARE = 6                                                             # BRAM.14: of the reads of the columns with cells, every sixth
STOP = sta.STOP                                                       # COMMAND: the clock of the memories is stopped
SECOND, STOPPED = 2, 1                                                # BRAM.13: the run on the second frame; the run with the clock stopped


def kind_of(step: int, index: int) -> str:
    if step not in STEPS or isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < RUNS[step]:
        raise ValueError(f"there is no run {index!r} of BRAM.{step}")
    return f"run {index} of BRAM.{step}"


def runs_of(step: int, design: dict) -> int:
    """How many runs the step has over this design: the sample takes the memories eight a run."""
    return RUNS[step] if step != 14 else -(-len(design["ram"]["halves"]) // A_RUN)


def set_name(step: int, index: int) -> str:
    kind_of(step, index)
    return f"bram_{step}_{index:02d}" if RUNS[step] > 10 else f"bram_{step}_{index}"


KINDS = {kind_of(s, k): (s, k) for s in STEPS for k in range(RUNS[s])}
SETS = {set_name(s, k): (s, k) for s in STEPS for k in range(RUNS[s])}


# ---------------------------------------------------------------------------------------------- the table
def table_from(said: dict, raw: bytes, design: dict):
    """The stored table of BRAM.7 as the chains hold one: a packed place for each cell, in the order of the cells. What
    is not the file its description names, or not as long as the design has cells, is refused."""
    ram = design["ram"]
    n_cells = len(ram["halves"]) * ram["words"] * ram["width"]
    if hashlib.sha256(raw).hexdigest() != said["table"]["sha256"]:
        raise ValueError("the table is not the file its description names")
    if len(raw) != 4 * n_cells:
        raise ValueError(f"a table of {len(raw)} bytes; the design has {n_cells} cells of four bytes each")
    stored = array("I")
    stored.frombytes(raw)
    if sys.byteorder != "little":
        stored.byteswap()
    frames = [int(f, 16) for f in said["frames"]]
    if any(x != 0xFFFFFFFF and x >> 13 >= len(frames) for x in stored):
        raise ValueError("the table names a frame that is not among those listed with it")
    return array("q", (NO_PLACE if x == 0xFFFFFFFF else frames[x >> 13] << 13 | x & 0x1FFF for x in stored))


def stored_table(design: dict, path: Path = TABLE):
    said = json.loads(path.read_text())
    return table_from(said, (path.parent / said["table"]["file"]).read_bytes(), design)


@lru_cache(maxsize=4)
def _lay(raw: bytes, n_halves: int, words: int, width: int) -> tuple:
    """Of each memory: the frames the table has a cell of it in, and the lowest word of a frame it has one in. A table
    without a place of its own for every cell is refused: nothing is written by one."""
    table = array("q")
    table.frombytes(raw)
    if len(table) != n_halves * words * width:
        raise ValueError(f"a table of {len(table)} places; the design has {n_halves * words * width} cells")
    if NO_PLACE in table or len(set(p >> 1 for p in table)) != len(table):
        raise ValueError("the table has a cell without a place, or two cells at one place")
    out = []
    for h in range(n_halves):
        its = table[h * words * width:(h + 1) * words * width]
        out.append((frozenset(p >> 13 for p in its), min((p >> 1 & 0xFFF) >> 5 for p in its)))
    return tuple(out)


def lay_of(design: dict, table) -> tuple:
    ram = design["ram"]
    return _lay(table.tobytes(), len(ram["halves"]), ram["words"], ram["width"])


def order(design: dict, table) -> list[int]:
    """The memories in the order of the rule."""
    lay = lay_of(design, table)
    return sorted(range(len(lay)), key=lambda h: (min(lay[h][0]), lay[h][1], h))


def cells_in(design: dict, table, half: int, far: int, content) -> list[dict]:
    """The cells of a memory that the table has in a frame, in the order of their numbers, each with what the content
    loads it with and what its bit of the frame then reads."""
    ram = design["ram"]
    words, width, data = ram["words"], ram["width"], ram["data_bits"]
    out = []
    for i in range(words):
        for b in range(width):
            p = table[(half * words + i) * width + b]
            if p >> 13 == far:
                _, word, bit, inverted = place_of(p)
                value = content[half * words + i] >> b & 1
                out.append({"cell": half << 15 | i << 5 | b, "half": half, "name": ram["halves"][half]["name"], "index": i, "bit_of_word": b, "parity": b >= data,
                            "address": far, "word": word, "bit": bit, "inverted": inverted, "loaded": value, "bit_before": value ^ int(inverted),
                            "flip": word << 8 | bit, "port_b": port_b_of(design, half, b)})
    return out


def columns_with_cells(design: dict, census: dict, table) -> list[list[int]]:
    """The columns of block type 1 the table has a cell in, in the census's order."""
    held = set().union(*(frames for frames, _ in lay_of(design, table)))
    cols = [c for c in sta.columns(census) if held & set(c)]
    if held - {far for c in cols for far in c}:
        raise ValueError(f"the table has a cell in a frame that is no address of block type {BLOCK_TYPE} of the census")
    return cols


def frame_of(p: int, frames, cols: list[list[int]], not_first: bool = False) -> int:
    """The frame of the rule: of these frames, those that are not the last of their column (for the run on the second
    frame: nor the first), the ((37 p + 11) mod their number)-th."""
    edge = {c[-1] for c in cols} | ({c[0] for c in cols} if not_first else set())
    there = sorted(f for f in frames if f not in edge)
    if not there:
        raise ValueError("no frame of the rule: every frame with these cells is at the edge of its column")
    return there[(37 * p + 11) % len(there)]


def columns_of_12(index: int, n: int) -> list[int]:
    """BRAM.12: which of the n columns with cells a run reads whole. Run 0 the first four, and it writes in the first
    of them; run 1 the last four — all but the first where there are fewer than five — and it writes in each."""
    mine = list(range(n))[:st.MAX_WRITE_FARS] if index == 0 else list(range(1, n))[-st.MAX_WRITE_FARS:]
    if not mine:
        raise ValueError(f"the table has cells in {n} column(s): run {index} of BRAM.12 has none to write in")
    return mine


def from_on(items: list, k: int) -> list:
    k %= len(items)
    return items[k:] + items[:k]


def cells_of_word(there: list[dict], g: int) -> list[dict]:
    """The cells of the rule in a word of a frame: `there`, the cells of the memory the table has in that word."""
    turn = from_on(there, 7 * g)
    want = {0: 2, 1: 2}
    out = []
    for value in (0, 1):
        c = next((c for c in turn if c["parity"] and c["loaded"] == value), None)
        if c is not None:
            out.append(c)
            want[value] -= 1
    for c in turn:
        if not c["parity"] and want[c["loaded"]] > 0:
            out.append(c)
            want[c["loaded"]] -= 1
    return sorted(out, key=lambda c: c["cell"])


def word_of(there: list[dict], g: int, wanted=lambda c: True) -> list[dict]:
    """The cells of the memory in the word of the rule: of the words it has cells in in its frame the (g mod their
    number)-th — or the next, round, that has a cell that is wanted."""
    words = sorted({c["word"] for c in there})
    for w in from_on(words, g):
        mine = [c for c in there if c["word"] == w]
        if any(wanted(c) for c in mine):
            return mine
    raise ValueError("the memory has no such cell in its frame")


def cells_of(step: int, index: int, design: dict, census: dict, table) -> tuple[list[dict], list[int]]:
    """The cells of a run by the rule, each with the pair it is of as its "site"; and the frames the run writes."""
    kind_of(step, index)
    content = bs.words_of(design, CONTENT[step])
    lay, by, cols = lay_of(design, table), order(design, table), columns_with_cells(design, census, table)
    if step == 12:
        mine = columns_of_12(index, len(cols))
        return [], [frame_of(k, cols[k], cols) for k in (mine[:1] if index == 0 else mine)]
    if step == 13 and index == SECOND:
        g = len(by) // 4
        far = frame_of(g, lay[by[g]][0], cols, not_first=True)
        there = cells_in(design, table, by[g], far, content)
        cell = next(c for c in from_on(word_of(there, g, lambda c: not c["parity"]), 7 * g) if not c["parity"])
        before = next(c[c.index(far) - 1] for c in cols if far in c)
        return [dict(cell, site=0, written_at=far, the_frame_before=before)], [before, far]
    if step == 13:
        cells = []
        for j, wanted in enumerate((lambda c: not c["parity"] and c["loaded"] == 0, lambda c: not c["parity"] and c["loaded"] == 1, lambda c: c["parity"])):
            g = ((2 * j + index) * len(by)) // 6
            far = frame_of(g, lay[by[g]][0], cols)
            there = cells_in(design, table, by[g], far, content)
            cells.append(dict(next(c for c in from_on(word_of(there, g, wanted), 7 * g) if wanted(c)), site=j))
        if len({c["address"] for c in cells}) != len(cells):
            raise ValueError("two of the three cells of the run lie in one frame")
        return cells, [c["address"] for c in cells]
    runs = [by[at:at + A_RUN] for at in range(0, len(by), A_RUN)]
    if index >= len(runs):
        raise ValueError(f"the design has {len(by)} memories: BRAM.14 has {len(runs)} runs, 0 to {len(runs) - 1}; {index} is none of them")
    cells, fars = [], []
    for j in range(0, len(runs[index]), A_PAIR):
        pair = runs[index][j:j + A_PAIR]
        p = (A_RUN * index + j) // A_PAIR
        far = frame_of(p, frozenset.intersection(*(lay[h][0] for h in pair)), cols)
        fars.append(far)
        for h in pair:
            g = by.index(h)
            mine = cells_of_word(word_of(cells_in(design, table, h, far, content), g), g)
            if not mine:
                raise ValueError(f"memory {h} has no cell of the rule in {far:#010x}")
            cells += [dict(c, site=p) for c in mine]
    if len(set(fars)) != len(fars) or len(fars) > st.MAX_WRITE_FARS:
        raise ValueError(f"the run writes {len(fars)} frames, {len(set(fars))} of them different: more than a block holds, or one twice")
    return cells, fars


# ---------------------------------------------------------------------------------------------- what the memories hold
class Hold:
    """What the memories hold: a content, and cells turned over; and what the design then says of them."""

    def __init__(self, design: dict, name: str) -> None:
        self.design, self.name, self.f = design, name, bs.facts(design)
        self.pure = bs.words_of(design, name)
        self.over: frozenset = frozenset()
        self._said: dict = {}

    def turn(self, cell: int) -> None:
        self.over = self.over ^ {cell}

    def words(self) -> tuple:
        if not self.over:
            return self.pure
        out, words = list(self.pure), self.design["ram"]["words"]
        for n in self.over:
            out[(n >> 15) * words + (n >> 5 & 1023)] ^= 1 << (n & 31)
        return tuple(out)

    def word(self, half: int, index: int) -> int:
        return self.words()[half * self.design["ram"]["words"] + index]

    def unlike(self) -> int:
        """How many words a check through port A counts as unlike the content."""
        return len({n >> 5 for n in self.over})

    def whole(self, other: str) -> dict:
        """What the checks of every word say: the signatures through both ports, the words of port B unlike the
        content, and the words unlike another content."""
        if self.over not in self._said:
            every, against = self.words(), bs.words_of(self.design, other)
            self._said[self.over] = {"signature": bs.signature_of(every, self.f[3]), "signature_b": bs.signature_b_of(every, self.f),
                                     "unlike_b": bs.differing_b_of(every, self.pure, self.f), "control": bs.differing_of(every, against)}
        return self._said[self.over]


def port_b_of(design: dict, half: int, bit: int) -> dict:
    """How port B has a cell: "t", the data bit that names the word of port B read beside it; "shows", whether that
    word shows the cell — a parity cell shows through port B at nine bits only, and beside one that does not show the
    word of data bit 0 is read, which must not move —; and where: "register" and "bit" of the reading."""
    data, width = design["ram"]["data_bits"], design["ram"]["halves"][half]["width_b"]
    if bit < data:
        return {"t": bit, "shows": True, "register": "DATA", "bit": bit % 8 if width == 9 else bit % width}
    if width == 9:
        return {"t": 8 * (bit - data), "shows": True, "register": "PARITY", "bit": 0}
    return {"t": 0, "shows": False, "register": None, "bit": None}


# ---------------------------------------------------------------------------------------------- the list of accesses
STATES = {12: ("before", "sent back as read"), 13: ("before", "one cell turned over", "after"),
          (13, SECOND): ("before", "the question", "again", "the check", "back"), 14: ("before", "the cells", "after")}


def states_of(step: int, index: int) -> tuple:
    return STATES.get((step, index), STATES[step])


def turns_of(step: int, index: int, cells: list[dict], fars: list[int]) -> tuple[list[tuple], list[int]]:
    """The writes of a run in order — (which cell, whether it turns the cell back); for a frame sent as read (None,
    which of the run's frames) — and with which of them each state after the first begins."""
    if step == 12:
        return [(None, k) for k in range(len(fars))], [0]
    if step == 13 and index == SECOND:                                 # the question; again; the check; back
        return [(0, False), (0, True), (0, False), (0, True)], [0, 1, 2, 3]
    if step == 13:
        return [(0, False), (0, True)] + [(n, back) for n in range(1, len(cells)) for back in (False, True)], [0, 1]
    todo = schedule(cells)
    return todo, [0, len(todo) - len({c["site"] for c in cells})]


IN_SECOND = (0, 1)                                                     # the run on the second frame: the writes whose flip lies in the second frame of their stream


def accesses(step: int, index: int, design: dict, cells: list[dict], fars: list[int], taken: bool = False) -> tuple[list[tuple[int, int, int]], list[dict | None], list[dict]]:
    """The list of accesses of a run — (kind, address, value) an entry, the marks with address 0; for every entry that
    is no mark what the judge holds its reading to — None for a write, else {"state", "what", "wanted", ...}, `wanted`
    None where nothing is known beforehand; and the states. `taken`, of the run on the second frame only: what is
    wanted if the second frame of a stream is written. The entries are the same either way."""
    reg, do, show, record = st9.registers(design), design["do"], design["show"], design["record"]
    ram, f = design["ram"], bs.facts(design)
    name = CONTENT[step]
    k, other = bs.number_of(design, name), bs.control_of(design, name)
    hold = Hold(design, name)
    todo, begins = turns_of(step, index, cells, fars)
    second = step == 13 and index == SECOND
    stopped = step == 13 and index == STOPPED
    names = states_of(step, index)
    edges = begins + [len(todo)]
    out: list[tuple[int, int, int]] = []
    held: list[dict | None] = []
    at = {"state": 0, "write": None}

    def write(name_: str, value: int) -> None:
        out.append((A_WRITE, reg[name_], value)); held.append(None)

    def command(action: str | None, shows: str, low: int = 0, stop: bool = False) -> None:
        write("COMMAND", (STOP if stop else 0) | (do[action] << 8 if action else 0) | show[shows] << 12 | low)

    def read(name_: str, what: str, wanted, **more) -> None:
        """A reading. What depends on what a memory holds is compared by the prober — but in the run on the second
        frame once a write was sent, where either answer is a result."""
        compared = more.pop("compared", True) and wanted is not None and not (second and at["state"] > 0)
        out.append((A_EXPECT, reg[name_], wanted) if compared else (A_READ, reg[name_], 0))
        held.append(dict({"state": at["state"], "after_write": at["write"], "what": what, "wanted": wanted, "compared": compared}, **more))

    def the_record(when: str) -> None:
        """What the design recorded of its outputs: how many events, and of which memories, by port. Told only."""
        command(None, "record", record["events"]); read("OTHER", "the events", None, when=when)
        for port, places in (("A", record["moved_a"]), ("B", record["moved_b"])):
            for x, place in enumerate(places):
                command(None, "record", place); read("OTHER", f"the halves whose port {port} moved", None, port=port, first=32 * x, when=when)

    def the_word(c: dict, n: int) -> None:
        w = hold.word(c["half"], c["index"])
        write("WORD", c["half"] << 16 | c["index"])
        read("DATA", "a word", w & ((1 << ram["data_bits"]) - 1), cell=n)
        read("PARITY", "its parity bits", w >> ram["data_bits"], cell=n)
        t = c["port_b"]["t"]
        wb = bs.word_b(w, t, f[7][c["half"]], ram["data_bits"])
        write("WORD", 1 << 31 | c["half"] << 16 | t << 12 | c["index"])
        read("DATA", "a word of port B", wb & 0xFF, cell=n)
        read("PARITY", "its parity bit", wb >> 8, cell=n)

    def whole(when: str) -> None:
        """Every word of every memory, through both ports and against another content."""
        said = hold.whole(other)
        command("check", "differed", k)
        read("SIGNATURE", "the signature", said["signature"], when=when)
        read("OTHER", "the words that differ from the content", hold.unlike(), when=when)
        command("check_b", "differed", k)
        read("SIGNATURE", "the signature through port B", said["signature_b"], when=when)
        read("OTHER", "the words of port B that differ from the content", said["unlike_b"], when=when)
        command("check", "differed", bs.number_of(design, other))
        read("OTHER", f"the words that differ from {other}", said["control"], when=when, control=other)
        read("COUNT", "the counter", None, when=when)

    def state(s: int) -> None:
        at.update(state=s, write=None)
        for entry in range(edges[s], edges[s + 1]):
            n, back = todo[entry]
            command("forget", "state")
            if stopped:                                                # the memories' clock stands while the write is made
                command(None, "state", stop=True)
                read("OTHER", "the state, the clock stopped", bs.DIE_READ | bs.CLOCK_STOPPED, compared=False, before_write=entry)
            out.append(st.mark_write(entry)); held.append(None)
            at["write"] = entry
            if stopped:
                command(None, "state")
            if n is not None and (not second or taken or entry not in IN_SECOND):
                hold.turn(cells[n]["cell"])
            command(None, "state"); read("OTHER", "the state", None, when="after a write")
            the_record("after a write")
            if n is not None:
                the_word(cells[n], n)
            command("check", "differed", k)
            read("OTHER", "the words that differ from the content", hold.unlike(), when="after a write")
            read("COUNT", "the counter", None, when="after a write")   # as S5.5's lists have it: no step of the counter is longer than the frames of a state and its checks
        if s == 0:                                                     # each cell of the run before any write
            for n, c in enumerate(cells):
                the_word(c, n)
        whole("before the frames")
        command("forget", "state")
        read("OTHER", "the state", bs.DIE_READ, compared=False, when="before the frames")
        out.append((A_MARK, 0, MARK_FRAMES)); held.append(None)
        command(None, "state"); read("OTHER", "the state", None, when="after the frames")
        the_record("after the frames")
        whole("after the frames")
        out.append((A_MARK, 0, MARK_END)); held.append(None)

    if name != bs.LOADED_WITH:
        command("fill", "differed", k)
    command(None, "dna_low"); read("OTHER", "the die's number, low", None)
    command(None, "dna_high"); read("OTHER", "the die's number, high", None)
    standing = []
    edges = [0] + edges                                                # the first state has no write
    for s in range(len(names)):
        state(s)
        standing.append(sorted(n for n, c in enumerate(cells) if c["cell"] in hold.over))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out, held, [{"name": names[s], "turned_over": standing[s], "writes": edges[s + 1] - edges[s]} for s in range(len(names))]


# ---------------------------------------------------------------------------------------------- the list of reads
def reads_of(step: int, index: int, design: dict, census: dict, table, fars: list[int]) -> list[tuple[int, int]]:
    """The list of reads of a run, in the census's order."""
    cols = columns_with_cells(design, census, table)
    of_col = {far: n for n, c in enumerate(cols) for far in c}
    if any(far not in of_col for far in fars):
        raise ValueError("a frame written is no frame of a column the table has cells in")
    written = sorted({of_col[far] for far in fars})
    if step == 12:
        return [r for n in columns_of_12(index, len(cols)) for r in s2_2_shares.reads_of(cols[n])]
    if step == 13:
        return [r for n in written for r in s2_2_shares.reads_of(cols[n])]
    every = [r for c in cols for r in s2_2_shares.reads_of(c)]
    near = set()
    for far in fars:
        col = cols[of_col[far]]
        at = col.index(far)
        near |= {r for r in s2_2_shares.reads_of(col) if set(range(r[0], r[0] + r[1])) & set(col[at:at + 3])}
    mine = near | set(every[index % SHARE::SHARE])
    return [r for r in every if r in mine]


def plan_of(step: int, index: int, design: dict, census: dict, table) -> dict:
    """Everything a run is given and held to: its cells, its states, the list of accesses, the list of reads, the
    write block."""
    kind = kind_of(step, index)
    cells, fars = cells_of(step, index, design, census, table)
    lay = s2_2_shares.layout(census)
    after = {}
    for far in fars:
        after[far] = s2_2_shares.register_after(lay, far, 0)
        if after[far] != far + 1 or lay["column"].get(after[far]) != lay["column"][far]:
            raise ValueError(f"the address after {far:#010x} is not the next frame of its column")
    todo, _ = turns_of(step, index, cells, fars)
    second = step == 13 and index == SECOND
    if step == 12:
        places, wlist = [], [(fars[k], st.FLIP_NONE) for _, k in todo]
        block = st.write_block(fars, places, wlist)
    elif second:                                                       # as S4.4e's run on the second frame: host/s4_4es_states.py
        c = cells[0]
        before, far = fars
        in_second, mask = s4_block2.bit_of(s4_block2.second(c["word"]), c["bit"]), 1 << c["bit"]
        named = [(before, s4_block2.second(c["word"]), mask)]
        places = named + [(far, c["word"], mask)]
        with_names = [(before, in_second, (in_second,)) if entry in IN_SECOND else (far, c["flip"], ()) for entry in range(len(todo))]
        wlist = [(a, flip) for a, flip, _ in with_names]
        block = s4_block2.write_block(fars, places, named, with_names)
    else:
        places = [(far, word, sum(1 << c["bit"] for c in cells if (c["address"], c["word"]) == (far, word)))
                  for far in fars for word in sorted({c["word"] for c in cells if c["address"] == far})]
        wlist = [(cells[n]["address"], cells[n]["flip"]) for n, _ in todo]
        block = st.write_block(fars, places, wlist)
    acc, held, states = accesses(step, index, design, cells, fars)
    if_taken = accesses(step, index, design, cells, fars, taken=True) if second else None
    if if_taken and if_taken[0] != acc:
        raise ValueError("the list of the run on the second frame depends on the answer")
    writes = st.n_writes(acc)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    rd = reads_of(step, index, design, census, table, fars)
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    log = st9.planned_log(acc, design)
    words = st.result_words(len(states), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"kind": kind, "step": step, "run": index, "content": CONTENT[step], "cells": cells, "states": states, "reads": rd, "entries": acc, "held": held, "held_if_the_second_frame_is_written": if_taken[1] if if_taken else None, "log": log,
            "may_write": st9.may_write(acc, design), "acc": st9.acc_words(acc, design), "writes": writes, "schedule": todo, "write_list": wlist, "wblk": block,
            "places": places, "second_frame": second, "clock_stopped_for_a_write": step == 13 and index == STOPPED,
            "write": [{"address": far, "next": after[far]} for far in fars],
            "hdr": 64 + st.FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * st.REGS + len(states) * len(rd) + st.WRITE_RECORDS * writes, "result_words": words}


def plan(kind: str, design: dict, census: dict, table) -> dict:
    if kind not in KINDS:
        raise ValueError(f"no run of the kind {kind!r}")
    return plan_of(*KINDS[kind], design, census, table)


def main(argv: list[str]) -> int:
    design, census = json.loads(DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    table = stored_table(design)
    for step in STEPS:
        for index in range(RUNS[step]):
            p = plan_of(step, index, design, census, table)
            print(f"{set_name(step, index)}: {len(p['cells'])} cells, {p['writes']} writes, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, "
                  f"{len(p['states'])} states, may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
            for w in p["write"]:
                there = [c for c in p["cells"] if c["address"] == w["address"]]
                print(f"  {w['address']:#010x}: " + (", ".join(f"{c['name']} address {c['index']} bit {c['bit_of_word']} (holds {c['loaded']}) at {c['address']:#010x}/{c['word']}/{c['bit']}"
                                                               for c in there) or "sent back as read"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
