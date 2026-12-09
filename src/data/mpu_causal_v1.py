"""Versioned physical-time preprocessing for the Mobile Phone Use archive."""

from dataclasses import dataclass
from itertools import groupby

import numpy as np
import pandas as pd

from .mpu_pipeline import HEARTBEAT, NON_APP_PREFIX

VERSION = "mpu_causal_v1"
WINDOW = 1_800_000
DAY = 86_400_000
HOUR = 3_600_000
CAP = 3 * HOUR
FEATURES = ("screen_s", "sessions_started", "longest_run_s", "app_switches",
            "prev_session_s", "hour", "dow")
KINDS = ("long", "night", "rapid", "any")
SOURCE_COLUMNS = ["ts", "ts_raw", "sensor_id", "Screen_Value", "App_Value", "Notif_Action"]
SCREEN = {"Off", "On", "Unlocked"}
CLOCK_VOTES = 20
CLOCK_SPAN = 60_000
CLOCK_TOLERANCE = 2_000
CLOSE_ON_AFTER = 1_000
MISSING_APP_VALUES = {"", "null", "none", "nan", "<na>", "n/a", "na", "#n/a"}


@dataclass(frozen=True, slots=True)
class Marker:
    time: int
    screen: str | None
    packages: tuple
    missing: int
    vote: int | None


@dataclass(slots=True)
class Session:
    start: int
    estimated_end: int
    available_at: int | None
    reason: str
    screen_conflict: bool = False

    @property
    def duration(self):
        return self.estimated_end - self.start

    @property
    def feature_end(self):
        end = self.available_at if self.available_at is not None else self.estimated_end
        return min(end, self.start + CAP)


@dataclass(slots=True)
class Archive:
    reliable: np.ndarray
    heartbeat: np.ndarray
    markers: list
    diagnostics: dict
    app_only_times: np.ndarray


def is_package(value):
    return bool(value) and not value.startswith(NON_APP_PREFIX)


def normalize_package(value):
    value = value.strip()
    return "" if value.casefold() in MISSING_APP_VALUES else value


def known_packages(marker):
    return tuple(package for package in marker.packages if is_package(package))


def global_app_windows(markers, grid):
    """Project changes between consecutive unambiguous package observations."""
    observations = [(m.time, packages[0]) for m in markers
                    if len(packages := known_packages(m)) == 1]
    changes = [stamp for (_, previous), (stamp, current) in zip(observations, observations[1:])
               if previous != current]
    indices = (np.asarray(changes, dtype="int64") - grid[0]) // WINDOW
    return np.bincount(indices, minlength=len(grid))


def epoch_ms(value):
    return int((pd.Timestamp(value) - pd.Timestamp("1970-01-01")).total_seconds() * 1000)


def read_archive(path, info):
    raw = pd.read_csv(path, usecols=SOURCE_COLUMNS, dtype=str, keep_default_na=False)
    return clean_archive(raw, int(info.timezone) + 1, info.start_date, info.last_active)


def clean_archive(raw, prior, start_date, end_date):
    """Freeze archive admission independently of the causal replay."""
    n = len(raw)
    numeric = pd.to_numeric(raw.ts_raw, errors="coerce")
    finite = numeric.notna() & np.isfinite(numeric) & numeric.mod(1).eq(0)
    signal = finite & ~raw.sensor_id.isin(("Esm", "Photo")) & raw.sensor_id.ne("")
    retro = -np.diff(numeric[signal].to_numpy(dtype="int64"))
    all_retro = -np.diff(numeric[finite].to_numpy(dtype="int64"))
    lo = epoch_ms(start_date) - 2 * DAY - prior * HOUR
    hi = epoch_ms(end_date) + 2 * DAY - prior * HOUR
    keep = finite & numeric.between(lo, hi) & raw.sensor_id.ne("")
    events = raw.loc[keep].copy()
    events["ts_raw"] = numeric[keep].astype("int64")
    app_rows = events.sensor_id.eq("App")
    events.loc[app_rows, "App_Value"] = events.loc[app_rows, "App_Value"].map(normalize_package)
    # Preserve distinct calendar observations in the voting stream, while
    # matching the legacy payload projection for event counts and diagnostics.
    projected = SOURCE_COLUMNS[1:]
    dedup = events.drop_duplicates(projected)
    normal = dedup.loc[~dedup.sensor_id.isin(("Esm", "Photo"))]
    clock_rows = events.loc[events.sensor_id.isin(("Screen", "App"))]
    normalized = clock_rows.copy()
    wall = pd.to_datetime(normalized.ts, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    wall_ms = wall.to_numpy(dtype="datetime64[ms]").astype("int64")
    delta = wall_ms - normalized.ts_raw.to_numpy()
    nearest = np.rint(delta.astype(float) / HOUR).astype("int64")
    usable = wall.notna().to_numpy() & (np.abs(delta - nearest * HOUR) <= CLOCK_TOLERANCE)
    normalized["vote"] = np.where(usable, nearest, 99)
    normalized = normalized.drop_duplicates([*projected, "vote"]).sort_values("ts_raw", kind="stable")
    markers = []
    cols = ["ts_raw", "sensor_id", "Screen_Value", "App_Value", "vote"]
    for stamp, rows in groupby(normalized[cols].itertuples(index=False, name=None), key=lambda r: r[0]):
        screens, packages, votes = set(), set(), set()
        for _, sensor, screen, app, vote in rows:
            votes.add(vote)
            if sensor == "Screen":
                screens.add(screen)
            else:
                packages.add(app)
        sole = next(iter(screens), None)
        screen = sole if len(screens) <= 1 and (sole is None or sole in SCREEN) else "conflict"
        known = tuple(sorted(p for p in packages if is_package(p)))
        vote = votes.pop() if len(votes) == 1 and screen != "conflict" and len(known) <= 1 else 99
        markers.append(Marker(int(stamp), screen, tuple(sorted(packages)), int("" in packages),
                              None if vote == 99 else int(vote)))
    reliable = np.unique(normal.ts_raw.to_numpy())
    heartbeat = normal.loc[normal.sensor_id.isin(HEARTBEAT), "ts_raw"].to_numpy()
    apps = dedup.loc[dedup.sensor_id.eq("App")].sort_values("ts_raw", kind="stable")
    names = apps.App_Value
    apps = apps.loc[names.map(is_package)]
    names = apps.App_Value.to_numpy()
    changes = np.r_[False, names[1:] != names[:-1]] if len(names) else np.empty(0, bool)
    diagnostics = {
        "raw_rows": n, "retained_rows": len(dedup), "reliable_rows": len(normal),
        "excluded_rows": n - int(keep.sum()), "duplicates_removed": len(events) - len(dedup),
        "missing_app_rows": int((dedup.sensor_id.eq("App") & dedup.App_Value.eq("")).sum()),
        "raw_reversals_gt30m_all": int(np.sum(all_retro > WINDOW)),
        "raw_reversals_gt30m_reliable": int(np.sum(retro > WINDOW)),
        "missing_or_bad_local": int(wall.isna().sum()),
    }
    return Archive(reliable, heartbeat, markers, diagnostics, apps.ts_raw.to_numpy()[changes])


class Clock:
    def __init__(self, prior):
        self.offset = prior
        self.confirmed = False
        self.ever_confirmed = False
        self.confirmed_at = None
        self.candidate = None
        self.first = 0
        self.count = 0

    def snapshot(self):
        if self.candidate is not None:
            quality = "pending" if self.ever_confirmed else "initial_pending"
        else:
            quality = ("confirmed" if self.confirmed else
                       "revalidating" if self.ever_confirmed else "fallback")
        return self.offset, quality

    def reset(self):
        self.confirmed = False
        self.clear_candidate()

    def calendar_evidence(self):
        if not self.ever_confirmed:
            return "unconfirmed", None
        if self.candidate is not None and self.candidate != self.offset:
            return "different_candidate", self.confirmed_at
        if self.confirmed:
            state = "confirmed"
        else:
            state = "same_candidate" if self.candidate is not None else "carried"
        return state, self.confirmed_at

    def clear_candidate(self):
        self.candidate = None
        self.count = 0

    def observe(self, time, vote):
        if vote is None or (self.confirmed and vote == self.offset):
            self.clear_candidate()
            return
        if vote != self.candidate:
            self.candidate, self.first, self.count = vote, time, 0
        self.count += 1
        if self.count >= CLOCK_VOTES and time - self.first >= CLOCK_SPAN:
            self.offset, self.confirmed = vote, True
            self.ever_confirmed = True
            self.confirmed_at = time
            self.clear_candidate()


class State:
    def __init__(self, prior):
        self.clock = Clock(prior)
        self.start = self.last_unlock = self.app = None
        self.screen_conflict = False
        self.completed = []

    def close(self, estimated, known, reason):
        self.completed.append(Session(self.start, estimated, known, reason, self.screen_conflict))
        self.start = self.last_unlock = self.app = None
        self.screen_conflict = False

    def timeout(self, last):
        self.clock.reset()
        self.app = None
        if self.start is not None:
            self.close(last, last + WINDOW, "timeout")

    def observe(self, marker):
        t, screen = marker.time, marker.screen
        self.clock.observe(t, marker.vote)
        if screen is not None:
            self.app = None
        if screen == "conflict" and self.start is not None:
            self.screen_conflict = True
        if screen == "Unlocked":
            if self.start is None:
                self.start = t
            self.last_unlock = t
        elif self.start is not None and screen == "Off":
            self.close(t, t, "off")
        elif self.start is not None and screen == "On":
            if t - self.last_unlock > CLOSE_ON_AFTER:
                self.close(t, t, "on")
            else:
                self.screen_conflict = True
        known = known_packages(marker)
        if self.start is None or screen in {"On", "Off", "conflict"}:
            return 0
        if len(known) > 1:
            self.app = None
        if len(known) != 1:
            return 0
        changed = int(self.app is not None and self.app != known[0])
        self.app = known[0]
        return changed


def overlaps(start, end, grid):
    if end <= start or not len(grid):
        return
    first = max(0, (start - int(grid[0])) // WINDOW)
    last = min(len(grid) - 1, (end - 1 - int(grid[0])) // WINDOW)
    for i in range(first, last + 1):
        left = int(grid[i])
        yield i, min(end, left + WINDOW) - max(start, left)


@dataclass(slots=True)
class Replay:
    state: State
    marker_index: int = 0
    activity_index: int = 0
    last_known_app: str | None = None

    def advance(self, archive, boundary):
        """Consume only each observable prefix. Processing timers does not inspect its suffix."""
        state, markers, events = self.state, archive.markers, archive.reliable
        changes = session_changes = 0
        # Each marker is itself a reliable event. Between markers a slice of
        # reliability stamps can be consumed in one operation.
        while self.marker_index < len(markers) and markers[self.marker_index].time < boundary:
            marker = markers[self.marker_index]
            self.observe_activity(events, marker.time, inclusive=True)
            session_changes += state.observe(marker)
            packages = known_packages(marker)
            if len(packages) == 1:
                package = packages[0]
                changes += self.last_known_app is not None and package != self.last_known_app
                self.last_known_app = package
            self.marker_index += 1
        self.observe_activity(events, boundary, inclusive=False)
        if self.activity_index:
            last = int(events[self.activity_index - 1])
            # An event on the next boundary is not available to this snapshot.
            # At exact equality the timer is still pending.
            if last + WINDOW < boundary and not getattr(self, "timer_has_fired", False):
                self.fire(last)
        return changes, session_changes

    timer_has_fired: bool = False

    def fire(self, last):
        if not self.timer_has_fired:
            self.state.timeout(last)
            self.timer_has_fired = True

    def observe_activity(self, events, time, *, inclusive):
        end = int(np.searchsorted(events, time, side="right" if inclusive else "left"))
        first = self.activity_index
        if first == end:
            return
        if first and events[first] - events[first - 1] > WINDOW:
            self.fire(int(events[first - 1]))
        self.timer_has_fired = False
        if end - first > 1:
            chunk = events[first:end]
            gaps = np.flatnonzero(np.diff(chunk) > WINDOW)
            for j in gaps:
                self.fire(int(chunk[j]))
                self.timer_has_fired = False
        self.activity_index = end


def window_grid(reliable):
    if not len(reliable):
        raise ValueError("an archive with no reliable events does not define an observation grid")
    return np.arange(reliable[0] // WINDOW * WINDOW,
                     reliable[-1] // WINDOW * WINDOW + WINDOW, WINDOW, dtype="int64")


def project_features(grid, sessions):
    """Project recorded starts and as-of feature durations over a physical grid."""
    n = len(grid)
    screen, longest, starts, prev = (np.zeros(n, dtype="int64") for _ in range(4))
    closed = [s for s in sessions if s.available_at is not None]
    if closed:
        end = np.array([s.available_at for s in closed])
        dur = np.array([min(s.duration, CAP) for s in closed])
        i = np.searchsorted(end, grid, side="left") - 1
        prev = np.where(i >= 0, dur[i], 0)
    for session in sessions:
        j = (session.start - grid[0]) // WINDOW
        if 0 <= j < n:
            starts[j] += 1
        for i, value in overlaps(session.start, session.feature_end, grid):
            screen[i] += value
            longest[i] = max(longest[i], value)
    return screen, starts, longest, prev


def day_hour(t, offset):
    day = (t + offset * HOUR) // DAY
    hour = (t + offset * HOUR) % DAY // HOUR
    return day, hour, (day + 3) % 7


def scan_archive(archive, grid, prior):
    """Build an event-time ledger with batch gap scheduling and boundary snapshots."""
    state = State(prior)
    events, markers = archive.reliable, iter(archive.markers)
    gap_starts = iter(events[:-1][np.diff(events) > WINDOW])
    marker = next(markers, None)
    last = next(gap_starts, None)
    calendars, evidence, switches, conflicts, missing, within = [], [], [], [], [], []
    changes = 0
    for boundary in np.r_[grid, grid[-1] + WINDOW]:
        unsettled = not state.clock.confirmed or state.clock.candidate is not None
        while True:
            marker_time = marker.time if marker is not None else np.inf
            timeout_time = last + WINDOW if last is not None else np.inf
            if min(marker_time, timeout_time) >= boundary:
                break
            if timeout_time < marker_time:
                state.timeout(int(last))
                last = next(gap_starts, None)
            else:
                changes += state.observe(marker)
                if marker.screen == "conflict":
                    conflicts.append(marker.time)
                if marker.missing:
                    missing.append(marker.time)
                marker = next(markers, None)
            unsettled |= not state.clock.confirmed or state.clock.candidate is not None
        calendars.append(state.clock.snapshot())
        evidence.append(state.clock.calendar_evidence())
        switches.append(changes)
        within.append(unsettled)
        changes = 0
    if state.start is not None:
        # The final partial feature window can advance its clock beyond the
        # observed extent. Candidate labels never close a session at EOF.
        state.completed.append(Session(state.start, int(grid[-1] + WINDOW), None, "open",
                                       state.screen_conflict))
    return (state.completed, calendars, evidence, np.asarray(switches[1:]),
            conflicts, missing, np.asarray(within[1:]))


def prefix_check(archive, grid, prior, expected, calendars, evidence, switches, session_switches):
    """Independent window rollup from consecutively extended input prefixes."""
    replay = Replay(State(prior))
    state = replay.state
    replay.advance(archive, int(grid[0]))
    for i, g in enumerate(grid):
        begin, end = int(g), int(g + WINDOW)
        before = state.clock.snapshot()
        before_evidence = state.clock.calendar_evidence()
        seen = len(state.completed)
        previous = min(state.completed[-1].duration, CAP) if seen else 0
        changes, session_changes = replay.advance(archive, end)
        closed = state.completed[seen:]
        starts = sum(s.start >= begin for s in closed)
        occupied = [max(0, min(s.feature_end, end) - max(s.start, begin)) for s in closed]
        if state.start is not None:
            starts += state.start >= begin
            occupied.append(max(0, min(end, state.start + CAP) - max(state.start, begin)))
        values = (sum(occupied), starts, max(occupied, default=0), previous)
        if (values != tuple(column[i] for column in expected)
                or changes != switches[i] or before != calendars[i]
                or session_changes != session_switches[i]
                or state.clock.snapshot() != calendars[i + 1]
                or before_evidence != evidence[i] or state.clock.calendar_evidence() != evidence[i + 1]):
            raise ValueError(f"prefix and archive disagree at physical boundary {begin}")
    return len(grid)


def _span_add(seconds, long, grid, start, end, qualifies):
    for i, length in overlaps(start, end, grid):
        seconds[i] += length
        long[i] |= qualifies


def target_windows(grid, hours, uncertain_clock, sessions, conflicts, transform=None):
    """Operational candidates and conservative certified labels on the full grid."""
    n = len(grid)
    end = grid + WINDOW
    candidate_screen, minimum_screen, maximum_screen = (np.zeros(n, dtype="int64") for _ in range(3))
    candidate_long, minimum_long, maximum_long = (np.zeros(n, dtype=bool) for _ in range(3))
    starts, maximum_starts = (np.zeros(n, dtype="int64") for _ in range(2))
    duration_known, rapid_known = end.copy(), end.copy()
    ambiguous = np.zeros(n, dtype=bool)
    for t in conflicts:
        j = (t - grid[0]) // WINDOW
        if 0 <= j < n:
            maximum_starts[j] += 1
            ambiguous[j] = True
    for s in sessions:
        stop = s.estimated_end
        if s.reason == "open":
            stop = min(stop, s.start + CAP)
        upper = (min(stop, s.start + CAP) if s.reason in {"off", "on"}
                 else s.start + CAP)
        pieces, count_start, rapid_extra, duration_extra = ([(s.start, stop)], True, 0, 0)
        if transform is not None:
            pieces, count_start, rapid_extra, duration_extra = transform(s, stop)
        j = (s.start - grid[0]) // WINDOW
        if 0 <= j < n:
            starts[j] += count_start
            maximum_starts[j] += count_start
            rapid_known[j] = max(rapid_known[j], rapid_extra)
        reliable_off = s.reason == "off" and not s.screen_conflict
        candidate_clean = s.reason != "open" and s.duration <= CAP
        for a, b in pieces:
            if candidate_clean:
                _span_add(candidate_screen, candidate_long, grid, a, b, b - a >= 1_200_000)
                if reliable_off:
                    _span_add(minimum_screen, minimum_long, grid, a, b, b - a >= 1_200_000)
            if reliable_off and candidate_clean:
                _span_add(maximum_screen, maximum_long, grid, a, b, b - a >= 1_200_000)
        if not reliable_off:
            # Keep the full physical possibility envelope even when the
            # candidate clips an interval for category or inferred closure.
            _span_add(maximum_screen, maximum_long, grid, s.start, upper,
                      upper - s.start >= 1_200_000)
        known = max(s.available_at if s.available_at is not None else np.iinfo("int64").max,
                    duration_extra)
        for i, _ in overlaps(s.start, max(upper, min(s.feature_end, s.start + CAP)), grid):
            if not reliable_off or candidate_clean or s.duration > CAP:
                duration_known[i] = max(duration_known[i], known)
    night = hours < 5
    night_known = np.where(night | uncertain_clock, duration_known, end)
    ops = np.column_stack((candidate_long, night & (candidate_screen >= 300_000), starts >= 6))
    lower = np.column_stack((minimum_long & ~ambiguous,
                             night & ~uncertain_clock & ~ambiguous & (minimum_screen >= 300_000),
                             starts >= 6))
    upper = np.column_stack((maximum_long | ambiguous,
                             (night | uncertain_clock) & ((maximum_screen >= 300_000) | ambiguous),
                             maximum_starts >= 6))
    # Include the operational hypothesis in the possible range.
    lower &= ops
    upper |= ops
    known = np.column_stack((duration_known, night_known, rapid_known))
    any_op, any_lower, any_upper = ops.any(axis=1), lower.any(axis=1), upper.any(axis=1)
    any_known = np.where(any_lower, np.min(np.where(lower, known, np.iinfo("int64").max), axis=1),
                         known.max(axis=1))
    return (np.column_stack((ops, any_op)), np.column_stack((lower, any_lower)),
            np.column_stack((upper, any_upper)), np.column_stack((known, any_known)),
            candidate_screen)


def build_windows(archive, prior, *, verify=False):
    grid = window_grid(archive.reliable)
    sessions, calendars, evidence, session_switches, conflicts, missing, within = scan_archive(archive, grid, prior)
    inputs = project_features(grid, sessions)
    switches = global_app_windows(archive.markers, grid)
    checked = (prefix_check(archive, grid, prior, inputs, calendars, evidence, switches, session_switches)
               if verify else 0)
    off = np.asarray([x[0] for x in calendars])
    quality = np.asarray([x[1] for x in calendars])
    carry_quality, calibration = zip(*evidence)
    boundaries = np.r_[grid, grid[-1] + WINDOW]
    age = pd.Series(boundaries, dtype="Int64") - pd.Series(calibration, dtype="Int64")
    local_day, hour, dow = day_hour(grid, off[:-1])
    prediction_day, _, _ = day_hour(grid + WINDOW, off[1:])
    uncertain = within | (quality[:-1] != "confirmed") | (quality[1:] != "confirmed") | (off[:-1] != off[1:])
    bins = lambda ticks: np.bincount(((np.asarray(ticks, dtype="int64") - grid[0]) // WINDOW),
                                      minlength=len(grid))[:len(grid)]
    def first_in_window(ticks):
        stamps = np.fromiter(ticks, dtype="int64")
        index = np.searchsorted(stamps, grid)
        stamps = np.r_[stamps, np.iinfo("int64").max]
        first = stamps[index]
        return pd.Series(first, dtype="Int64").mask(first >= grid + WINDOW)

    heartbeat = bins(archive.heartbeat) > 0
    full_target = grid + 2 * WINDOW <= archive.reliable[-1]
    pair = heartbeat & np.r_[heartbeat[1:], False]
    windows = pd.DataFrame({
        "w_start_ms": grid, "target_start_ms": grid + WINDOW, "target_end_ms": grid + 2 * WINDOW,
        "local_day": local_day, "prediction_local_day": prediction_day,
        "local_offset_h": off[:-1], "prediction_offset_h": off[1:],
        "clock_status": quality[:-1], "prediction_clock_status": quality[1:],
        "calendar_policy_status": carry_quality[:-1],
        "calendar_offset_age_ms": age.iloc[:-1].reset_index(drop=True),
        "prediction_calendar_policy_status": carry_quality[1:],
        "prediction_calendar_offset_age_ms": age.iloc[1:].reset_index(drop=True),
        "clock_uncertain": uncertain, "clock_transition": off[:-1] != off[1:],
        "valid": heartbeat, "adjacent_valid": pair, "target_within_archive": full_target,
        "target_ok": pair & full_target, "missing_app": bins(missing),
        "screen_conflicts": bins(conflicts), "app_skip_only": bins(archive.app_only_times),
        "app_session_limited": session_switches,
        "first_off_ms": first_in_window(m.time for m in archive.markers if m.screen == "Off"),
        "first_known_app_ms": first_in_window(
            m.time for m in archive.markers if m.screen not in {"Off", "On", "conflict"}
            and sum(is_package(p) for p in m.packages) == 1),
        "screen_s": inputs[0] / 1000, "sessions_started": inputs[1],
        "longest_run_s": inputs[2] / 1000, "app_switches": switches,
        "prev_session_s": inputs[3] / 1000, "hour": hour, "dow": dow,
    })
    labels = target_windows(grid, hour, uncertain, sessions, conflicts)
    attach_targets(windows, labels)
    legacy_hour = ((grid + prior * HOUR) % DAY) // HOUR
    session_only = target_windows(grid, legacy_hour, np.zeros(len(grid), bool), sessions, conflicts)[0]
    for j, kind in enumerate(KINDS):
        windows[f"session_only_lab_{kind}"] = session_only[:, j].astype(np.int8)
    return windows, sessions, checked


def attach_targets(windows, labels):
    operational, lower, upper, known, screen = labels
    eligible = windows.target_ok
    windows["clean_screen_s"] = screen / 1000
    for j, k in enumerate(KINDS):
        op = pd.Series(operational[:, j], index=windows.index)
        uncertain = pd.Series(lower[:, j] != upper[:, j], index=windows.index)
        cert = op.astype("Int8").mask(uncertain)
        windows[f"lab_{k}"] = op.astype(np.int8)
        windows[f"uncertain_{k}"] = uncertain
        windows[f"cert_{k}"] = cert
        windows[f"y_next_{k}"] = op.astype("Int8").shift(-1).where(eligible)
        windows[f"y_cert_{k}"] = cert.shift(-1).where(eligible)
        windows[f"y_uncertain_{k}"] = uncertain.shift(-1, fill_value=False) & eligible
        evidence = pd.Series(known[:, j], index=windows.index, dtype="Int64")
        evidence = evidence.mask(evidence.eq(np.iinfo("int64").max))
        windows[f"evidence_{k}_ms"] = evidence.shift(-1).where(eligible)
