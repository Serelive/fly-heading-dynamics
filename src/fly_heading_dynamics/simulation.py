"""Shared circuit protocols. Times are in seconds and speeds in degrees per second."""

import numpy as np
from scipy.integrate import solve_ivp

from .turner_evans_core import f_mat

SAMPLE_DT = 0.02
TURN_END = 10.0
READOUT = 12.0
TARGET = 90.0
SPEEDS = (10, 15, 20, 30, 45, 60)
MIN_STRENGTH = 0.05
INPUT_SCALE = 99.64  # From veloc_integr.py: rad/s per model drive unit


def set_speed(net, speed):
    """Set the two directional drives on a single trial's network."""
    drive = np.deg2rad(speed) / INPUT_SCALE
    net.vel_left, net.vel_right = max(drive, 0), max(-drive, 0)


def integrate(rhs, state, times, *, tight=False):
    """Integrate one continuous segment, returning one row per sample."""
    sol = solve_ivp(
        rhs,
        (times[0], times[-1]),
        state,
        t_eval=times,
        method="RK45",
        rtol=1e-8 if tight else 1e-6,
        atol=1e-11 if tight else 1e-9,
        max_step=0.02 if tight else 0.05,
    )
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol.y.T


def advance(net, state, duration, speed, *, tight=False):
    """Run a constant drive and include both endpoints in the returned states."""
    if duration <= 0:
        raise ValueError("Segment duration must be positive.")
    set_speed(net, speed)
    times = np.linspace(0, duration, max(1, round(duration / SAMPLE_DT)) + 1)
    return integrate(lambda t, y: f_mat(t, y, net), state, times, tight=tight)


def initial_bump(net, tight=False):
    """Pre-equilibrate a localized E-PG bump without external drive."""
    state = np.zeros(net.n_tot)
    middle = net.n_wedgetot // 2
    state[middle - 1 : middle + 2] = 0.1
    return advance(net, state, 20.5, 0, tight=tight)[-1]


def shift_state(net, state, angle):
    """Rotate each population by angle degrees on its own circular grid."""
    bounds = [net.n_wedgetot, net.n_wedgetot + net.n_tileside]
    shifted = []
    for rates in np.split(state, bounds):
        grid = np.arange(rates.size)
        shifted.append(np.interp(grid - angle * rates.size / 360, grid, rates, period=rates.size))
    return np.concatenate(shifted)


def population_vector(states, net):
    """Return the E-PG population vector and its normalized strength."""
    rates = states[:, : net.n_wedgetot]
    vector = rates @ np.exp(1j * net.pos_wedge)
    mass = rates.sum(axis=1)
    strength = np.divide(np.abs(vector), mass, out=np.zeros_like(mass), where=mass > 1e-9)
    return vector, strength


def decode(states, net, origin=None):
    """Unwrap heading in degrees relative to the first sample or a fixed origin in radians."""
    vector, strength = population_vector(states, net)
    if not np.all(np.isfinite(strength)) or strength.min() < MIN_STRENGTH:
        raise ValueError("Bump too weak to assign a reliable direction.")
    if origin is not None:
        vector = vector * np.exp(-1j * origin)
    angle = np.rad2deg(np.unwrap(np.angle(vector)))
    return angle - angle[0] if origin is None else angle


def run_phases(net, initial, phases, *, origin=None, tight=False):
    """Simulate (duration, speed) pairs. Return ideal heading, decoded heading and E-PG rates.

    Only the total duration must be a multiple of SAMPLE_DT. Integrate up to each
    switch even if it falls between samples, so the commanded angle stays exact.
    """
    phases = list(phases)
    duration = sum(seconds for seconds, _ in phases)
    steps = round(duration / SAMPLE_DT)
    if steps < 1 or not np.isclose(steps * SAMPLE_DT, duration, rtol=0, atol=1e-12):
        raise ValueError("Total duration must be a positive multiple of SAMPLE_DT.")
    grid = np.arange(steps + 1) * SAMPLE_DT
    states = np.empty((len(grid), net.n_tot))
    state = initial
    states[0] = initial
    reference = np.zeros(len(grid))
    start = target = 0.0
    first = 1
    for seconds, speed in phases:
        if seconds < 0:
            raise ValueError("Phase durations cannot be negative.")
        if seconds == 0:
            continue
        end = start + seconds
        last = np.searchsorted(grid, end + 1e-12, side="right")
        times = grid[first:last] - start
        reference[first:last] = target + times * speed
        # The endpoint is also the initial state for the next phase.
        interior = times[times < seconds - 1e-12]
        set_speed(net, speed)
        segment = integrate(
            lambda t, y: f_mat(t, y, net), state, np.r_[0.0, interior, seconds], tight=tight
        )
        states[first:last] = segment[1 : 1 + len(times)]
        state = segment[-1]
        target += seconds * speed
        first, start = last, end
    decoded = decode(states, net, origin)
    return reference + decoded[0], decoded, states[:, : net.n_wedgetot]


def run_trial(net, initial, speed, tight=False):
    """Run the shared ±90° trial (or a stationary control at zero speed)."""
    turn_time = TARGET / abs(speed) if speed else 0
    if turn_time > TURN_END:
        raise ValueError("A 90° turn must fit before the 10 s stop.")
    phases = [(TURN_END - turn_time, 0), (turn_time, speed), (READOUT - TURN_END, 0)]
    return run_phases(net, initial, phases, tight=tight)
