"""Score grid and section pickups for lyric placement."""

import collections
import dataclasses


@dataclasses.dataclass(frozen=True)
class Seam:
    """Where an edit can open at one bar line, in score units before that bar's downbeat.

    ``pickup`` is where the phrase sounding across the bar line begins, before
    the downbeat; negative when the voice comes in after it. ``low`` and ``high``
    bound where a seam may go: from the phrase's start back to the end of the
    phrase before it, which is one point when the singing runs on without a rest.
    """

    bar: int
    pickup: float
    low: float
    high: float

    @property
    def room(self) -> float:
        return self.high - self.low

def starts_of(sheet) -> tuple:
    """Every bar's start in units of L:, and the end of the score after the last."""
    return tuple(bar["start"] for bar in sheet["bars"]) + (sheet["total"],)


def phrases(notes) -> list:
    """The sung notes as runs that touch end to start: ``[(start, end, [note starts])]``, a rest of any length ending one."""
    out = []
    for note in sorted(notes, key=lambda item: item["start"]):
        end = note["start"] + note["length"]
        if out and note["start"] <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end), out[-1][2] + [note["start"]])
        else:
            out.append((note["start"], end, [note["start"]]))
    return out


def _section_bounds(sheet, bar: int):
    """The first bar line and the last of the section ``bar`` belongs to, in units of L:."""
    starts = starts_of(sheet)
    for section in sheet["sections"]:
        if section["bar"] <= bar < section["bar"] + section["bars"]:
            return starts[section["bar"]], starts[section["bar"] + section["bars"]]
    return starts[0], starts[-1]


def usual_pickup(sheet, runs, bar: int):
    """How far before a bar line the phrases of ``bar``'s section most often begin, or None when none cross one.

    Every phrase that begins after a rest inside the section counts: one that
    starts on a bar line with nothing before it, and one that starts in a bar
    and runs across the next line with the distance to that line. A tie
    between two lengths goes to the shorter.
    """
    first, last = _section_bounds(sheet, bar)
    starts = starts_of(sheet)
    leads = []
    for start, end, _notes in runs:
        if not first <= start < last:
            continue
        line = next((value for value in starts if value >= start), None)
        if line == start:
            leads.append(0)
        elif line is not None and end > line:
            leads.append(line - start)
    if not leads:
        return None
    counted = collections.Counter(leads)
    most = max(counted.values())
    return min(lead for lead, count in counted.items() if count == most)


def seam_at(sheet, runs, bar: int) -> Seam:
    """The Seam of one bar line of the score; bar 0 is the song's start and the last line its end.

    What decides it is the phrase sounding across the line, or the first one
    after it. When that phrase begins after the line, or within the bar before
    it, it is the new section's own, and a seam may go anywhere in the rest
    before it. When the singing runs on from further back, the note on the
    line tells the cases apart. A note held across the line ends the phrase
    before, and the section begins with the next phrase, after the rest; so
    does a note struck on the line of a section with no phrase of its own, an
    interlude after the last word of a chorus. Otherwise a note struck on the
    line means the phrase runs through it, and the section begins where its
    own phrases usually begin before their bars, if a note starts there, or
    else on the line itself.
    """
    starts = starts_of(sheet)
    if bar <= 0:
        return Seam(0, 0.0, 0.0, 0.0)
    if bar >= len(starts) - 1:
        return Seam(len(starts) - 1, 0.0, 0.0, 0.0)
    down = starts[bar]
    index = next((i for i, run in enumerate(runs) if run[1] > down), len(runs))
    before = runs[index - 1][1] if index > 0 else starts[0]
    if index == len(runs):
        return Seam(bar, float(down - starts[-1]), float(down - starts[-1]), float(down - before))
    start, end, onsets = runs[index]
    if start >= starts[bar - 1]:
        return Seam(bar, float(down - start), float(down - start), float(down - before))
    if down not in onsets and index + 1 < len(runs) and end <= starts[bar + 1]:
        following = runs[index + 1][0]
        return Seam(bar, float(down - following), float(down - following), float(down - end))
    lead = usual_pickup(sheet, runs, bar)
    if lead is None:
        following = runs[index + 1][0] if index + 1 < len(runs) else starts[-1]
        return Seam(bar, float(down - following), float(down - following), float(down - end))
    if down - lead in onsets:
        return Seam(bar, float(lead), float(lead), float(lead))
    return Seam(bar, 0.0, 0.0, 0.0)


def seams(sheet) -> list:
    """A Seam for every bar line of a sheet from ``notation.read``, from the song's start to its end."""
    runs = phrases(sheet["notes"]["Vocal"])
    return [seam_at(sheet, runs, bar) for bar in range(len(sheet["bars"]) + 1)]
