"""Offline, assisted review of support on T entries. No model or profile writes.

Discovery can look across the round to locate clips. Only a separate, attributed
assessment can identify a decision. A site change by itself never earns a score.
"""
from collections import Counter
from dataclasses import dataclass, replace
from typing import Iterable

from .survey import _area, build_survey

_SITES = ('BombsiteA', 'BombsiteB')


@dataclass(frozen=True)
class Evidence:
    id: str
    observed: int
    available: int
    access: str
    condition: str
    area: str | None
    alive: bool | None

    @classmethod
    def from_row(cls, row, alias=None):
        return cls(alias or row['evidence_id'], row['observation_tick'], row['availability_tick'],
                   row['access'], row['condition'], _area(row), row['record'].get('alive'))


@dataclass(frozen=True)
class Signal:
    archive_ref: str
    target: str
    ally: str
    approach: Evidence | None
    own: Evidence | None
    crossing: Evidence
    disposition: str | None
    before_tick: int

    @property
    def id(self):
        return f'{self.archive_ref}/{self.crossing.id}'

    def includes(self, tick):
        """Retrospective replay range only. It never sets the action deadline."""
        return (self.approach or self.crossing).available <= tick < self.before_tick


@dataclass(frozen=True)
class Advance:
    """One ally's interval in a collective entry. No site crossing is implied."""
    archive_ref: str
    target: str
    ally: str
    site: str
    group_start: int
    trace: tuple[Evidence, ...]
    positions: tuple[tuple[float, float], ...]
    volumes: tuple[str | None, ...]
    own: Evidence
    own_volume: str | None
    routes: tuple[tuple[int, str], ...]
    inside_tick: int | None
    before_tick: int
    end_reason: str

    @property
    def approach(self):
        return self.trace[-1]

    @property
    def group_id(self):
        return f'{self.archive_ref}/advance/{self.group_start}{self.site}'

    @property
    def id(self):
        return f'{self.group_id}/{self.ally}/{self.approach.available}'

    def includes(self, tick):
        return self.approach.available <= tick < self.before_tick


@dataclass(frozen=True)
class Scan:
    source_alias: str
    participant_ref: str
    round: int
    target: str
    archive_ref: str
    units: int
    selected: int
    missing_areas: int
    plant: Evidence | None
    death_tick: int | None
    end_tick: int
    signals: tuple[Signal, ...]
    movements: tuple[Signal, ...]


def _planted(row):
    record = row['record']
    return row['access'] == 'public_or_objective_proxy' and (
        (row['kind'] == 'event' and record.get('type') == 'bomb_plant')
        or (row['kind'] == 'bomb' and record.get('state') == 'planted'))


def _disposition(plant, death_tick, approach, own, crossing):
    start = approach.available if approach else crossing.available
    if plant and plant.available < start:
        return 'after_plant'
    if plant and plant.available == start:
        return 'plant_order_unknown'
    if death_tick is not None and death_tick <= start:
        return 'target_dead'
    if not approach:
        return 'missing_approach'
    if not own or own.alive is None:
        return 'missing_target_state'
    if own.alive is False:
        return 'target_dead'
    if approach.available >= crossing.available:
        return 'approach_order_unknown'
    return None


def detect_entries(archive) -> Scan:
    """Scan all cells of an admitted round, without annotations or top-k filtering.

    The first dated sample of the preceding area is a replay anchor, not a
    decision. Keep the matching self sample and the ally's conditional access.
    """
    survey = build_survey(archive)
    meta = survey['metadata']
    if meta['side'] != 'T':
        raise ValueError('entry support requires a T perspective')
    target = meta['target_label']
    rows = [r for unit in survey['units'] for r in unit['records']]
    # A boundary row for a new ally can survive the survey without its
    # simultaneous self sample. Resolve that pair in the admitted originals.
    # E aliases are archive ordinals, not positions in the compact survey.
    own = {}
    plant = None
    death_tick = meta['target_life'].get('public_death_tick')
    for index, row in enumerate(archive['context']['model_input']['records'], 1):
        if _planted(row) and (plant is None or row['availability_tick'] < plant.available):
            plant = Evidence.from_row(row, f'E{index}')
        if (row['kind'] == 'player_state' and row['access'] == 'self_state'
                and row['record'].get('team') == 'T' and row['record'].get('steam_id') == target):
            stamp = row['observation_tick'], row['availability_tick']
            own[stamp] = Evidence.from_row(row, f'E{index}')
            if own[stamp].alive is False and (death_tick is None or death_tick > stamp[1]):
                death_tick = stamp[1]
    states = [r for r in rows if r['kind'] == 'player_state' and r['record'].get('team') == 'T']
    previous, open_sites = {}, {}
    signals, movements = [], []
    missing = 0
    scope = archive['archive_sha256']
    for row in states:
        player = row['record']['steam_id']
        if player == target or row['access'] != 'team_context_conditional':
            continue
        if row['record'].get('alive') is not True:
            _close_clip(open_sites, signals, player, row['availability_tick'])
            previous.pop(player, None)
            continue
        current = Evidence.from_row(row)
        if not current.area:
            missing += 1
            continue
        approach = previous.get(player)
        if approach and approach.area == current.area:
            continue
        _close_clip(open_sites, signals, player, current.available)
        previous[player] = current
        paired = own.get((approach.observed, approach.available)) if approach else None
        reason = _disposition(plant, death_tick, approach, paired, current)
        before = archive['end_tick'] + 1
        if plant and approach and approach.available < plant.available:
            before = plant.available
        signal = Signal(scope, target, player, approach, paired, current, reason, before)
        if current.area in _SITES:
            open_sites[player] = len(signals)
            signals.append(signal)
        elif approach:
            # Keep neutral transitions for a reviewer to locate an aborted
            # attempt. A turn or a stop alone is not evidence of cancellation.
            movements.append(replace(signal, before_tick=min(before, current.available + 1)))
    return Scan(meta['source_alias'], meta['participant_ref'], meta['round'], target, scope,
                len(survey['units']), len(rows), missing, plant, death_tick, archive['end_tick'],
                tuple(signals), tuple(movements))


def _close_clip(open_sites, signals, player, tick):
    index = open_sites.pop(player, None)
    if index is not None and tick < signals[index].before_tick:
        signals[index] = replace(signals[index], before_tick=tick)


@dataclass(frozen=True)
class Cancellation:
    """Reviewer identifies an attempt that stopped short of its intended site."""
    site: str
    tick: int


@dataclass(frozen=True)
class Restart:
    cancelled_tick: int
    reason: str


@dataclass(frozen=True)
class Assessment:
    """A separate assisted reading, never an input to detection."""
    signal: Signal | Advance
    cut_tick: int
    reviewer: str
    status: str
    reason: str
    action: str | None = None
    alternative: str | None = None
    restart: Restart | None = None
    cancelled: Cancellation | None = None


@dataclass(frozen=True)
class Occasion:
    signals: tuple[Signal | Advance, ...]
    status: str
    reason: str
    assessment: Assessment | None

    @property
    def id(self):
        first = self.signals[0]
        return first.group_id if isinstance(first, Advance) else first.id

    @property
    def selected(self):
        return self.assessment.signal if self.assessment else self.signals[0]

    @property
    def decision_evidence(self):
        # The crossing, later signals and final round state are retrospective.
        if self.assessment is None:
            return ()
        return self.selected.own, self.selected.approach


_STATUSES = ('fulfilled', 'failed', 'valid_alternative', 'excluded', 'insufficient', 'pending')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _check_assessment_fields(item):
    if item.status not in _STATUSES or not _text(item.reason) or not _text(item.reviewer):
        raise ValueError('ineligible or incomplete assessment')
    if item.status in ('fulfilled', 'failed', 'valid_alternative') and not _text(item.action):
        raise ValueError('missing observed action')
    if item.status in ('failed', 'valid_alternative') and not _text(item.alternative):
        raise ValueError('missing alternative')


def _check_assessment(scan, item):
    signal = item.signal
    _check_assessment_fields(item)
    if signal.disposition:
        raise ValueError('ineligible or incomplete assessment')
    if type(item.cut_tick) is not int or not signal.approach.available <= item.cut_tick <= signal.crossing.available:
        raise ValueError('decision outside dated approach')
    if scan.death_tick is not None and item.cut_tick >= scan.death_tick:
        raise ValueError('decision at or after recorded death')
    if scan.plant and item.cut_tick >= scan.plant.available:
        raise ValueError('decision at or after plant')
    if signal.crossing.area not in _SITES:
        stop = item.cancelled
        if (not stop or stop.site not in _SITES or type(stop.tick) is not int
                or not signal.crossing.available <= stop.tick <= scan.end_tick
                or (scan.plant and stop.tick >= scan.plant.available)):
            raise ValueError('movement requires a dated cancellation before reaching the site')
    elif item.cancelled is not None:
        raise ValueError('the site was reached')


def _card(signals, assessment):
    if assessment is not None:
        return Occasion(tuple(signals), assessment.status, assessment.reason, assessment)
    reason = None if isinstance(signals[0], Advance) else signals[0].disposition
    if reason is None:
        return Occasion(tuple(signals), 'pending', 'decision_not_reviewed', None)
    status = 'excluded' if reason in ('after_plant', 'target_dead') else 'insufficient'
    return Occasion(tuple(signals), status, reason, None)


def _check_unique_decisions(cards):
    seen = set()
    for card in cards:
        if card.status in ('fulfilled', 'failed', 'valid_alternative'):
            tick = card.assessment.cut_tick
            if tick in seen:
                raise ValueError('two outcomes for the same decision')
            seen.add(tick)


def review_entries(scan: Scan, assessments: Iterable[Assessment] = ()) -> tuple[Occasion, ...]:
    """Account for each signal exactly once, including exclusions and missing data.

    Repeat crossings by the same ally at the same site are retained on one
    card unless a reviewer dates both a cancellation and a fresh choice.
    """
    by_id = {}
    known = {signal.id: signal for signal in (*scan.signals, *scan.movements)}
    for item in assessments:
        key = item.signal.id
        if key in by_id or known.get(key) != item.signal:
            raise ValueError('unknown, foreign or duplicate entry assessment')
        _check_assessment(scan, item)
        by_id[key] = item

    groups, active = [], {}
    signals = list(scan.signals) + [s for s in scan.movements if s.id in by_id]
    for signal in sorted(signals, key=lambda s: s.crossing.available):
        item = by_id.get(signal.id)
        site = item.cancelled.site if item and item.cancelled else signal.crossing.area
        key = signal.ally, site
        group = active.get(key)
        prior = by_id.get(group[0].id) if group else None
        if item and item.restart:
            reset = item.restart
            if (not group or not _text(reset.reason) or type(reset.cancelled_tick) is not int
                    or (prior and prior.cancelled and prior.cancelled.tick != reset.cancelled_tick)
                    or (not (prior and prior.cancelled) and reset.cancelled_tick == group[-1].crossing.available)
                    or not group[-1].crossing.available <= reset.cancelled_tick < item.cut_tick):
                raise ValueError('restart requires a dated cancellation followed by another choice')
        elif group and signal.disposition is None:
            if item:
                raise ValueError('repeat assessment requires a documented restart')
            if not (prior and prior.cancelled):
                group.append(signal)
                continue
            # The first attempt explicitly ended. A later unreviewed crossing
            # remains pending and must never inherit the earlier outcome.
        group = [signal]
        groups.append(group)
        if signal.disposition is None:
            active[key] = group
    cards = tuple(_card(group, by_id.get(group[0].id)) for group in groups)
    _check_unique_decisions(cards)
    return cards


def review_advances(signals: Iterable[Advance], assessments: Iterable[Assessment] = ()) -> tuple[Occasion, ...]:
    """Keep gaps and re-openings separate within one unscored team entry."""
    groups, known, by_group = {}, {}, {}
    for signal in signals:
        if not isinstance(signal, Advance) or signal.id in known:
            raise ValueError('invalid or duplicate advance')
        known[signal.id] = signal
        groups.setdefault(signal.group_id, []).append(signal)
    for item in assessments:
        s = item.signal
        if not isinstance(s, Advance) or known.get(s.id) != s:
            raise ValueError('unknown or foreign advance')
        if s.group_id in by_group:
            raise ValueError('multiple judgments for one collective entry')
        if item.cancelled is not None or item.restart is not None:
            raise ValueError('advance intervals do not require a synthetic crossing or cancellation')
        if type(item.cut_tick) is not int or not s.includes(item.cut_tick):
            raise ValueError('decision outside active advance')
        _check_assessment_fields(item)
        by_group[s.group_id] = item
    cards = tuple(_card(rows, by_group.get(key)) for key, rows in groups.items())
    _check_unique_decisions(cards)
    return cards


def summarize_entries(cards: Iterable[Occasion]):
    """Progress covers the whole review. Only the internal examples are limited."""
    cards = tuple(cards)
    if len({s.archive_ref for card in cards for s in card.signals}) > 1:
        raise ValueError('mixed archive scope')
    _check_unique_decisions(cards)
    counts = Counter(dict.fromkeys(_STATUSES, 0))
    seen, highlights = set(), []
    for card in cards:
        for signal in card.signals:
            if signal.id in seen:
                raise ValueError('duplicate entry signal')
            seen.add(signal.id)
        counts[card.status] += 1
        if card.status == 'failed' and len(highlights) < 3:
            highlights.append(card.id)
    scored = counts['fulfilled'] + counts['failed']
    measurement = f"{counts['fulfilled']} de {scored}" if scored else 'sin medición'
    return {'counts': dict(counts), 'scored': scored, 'measurement': measurement, 'highlights': highlights}
