"""Fast checks for the shared inputs, angular conventions and solver."""

import numpy as np
import pytest

from fly_heading_dynamics import Network, decode, initial_bump, run_phases, run_trial, shift_state
from fly_heading_dynamics.simulation import READOUT, SAMPLE_DT, TARGET, TURN_END


@pytest.fixture
def circuit():
    net = Network(1.0)
    return net, initial_bump(net)


def test_equal_angle_and_mirror_symmetry(circuit):
    net, initial = circuit
    original = initial.copy()
    forward = run_trial(net, initial, 20)
    reverse = run_trial(net, initial, -20)
    stop = round(TURN_END / SAMPLE_DT)
    assert forward[2].shape == (round(READOUT / SAMPLE_DT) + 1, 54)
    np.testing.assert_allclose(forward[0][stop:], TARGET)
    np.testing.assert_allclose(forward[0], -reverse[0])
    np.testing.assert_allclose(forward[1], -reverse[1], atol=0.01)
    np.testing.assert_array_equal(initial, original)


def test_stationary_and_shifted_bump(circuit):
    net, initial = circuit
    _, decoded, _ = run_trial(net, initial, 0)
    np.testing.assert_allclose(decoded, 0, atol=1e-5)
    states = np.stack([initial, shift_state(net, initial, 40)])
    np.testing.assert_allclose(decode(states, net), [0, 40], atol=1e-10)


def test_switches_between_samples(circuit):
    net, initial = circuit
    ideal, decoded, _ = run_phases(net, initial, [(0.005, 10), (0.025, 20), (0.01, 0)])
    np.testing.assert_allclose(ideal, [0, 0.35, 0.55])
    assert decoded.shape == ideal.shape


def test_invalid_protocols(circuit):
    net, initial = circuit
    with pytest.raises(ValueError, match="fit"):
        run_trial(net, initial, 8)
    with pytest.raises(ValueError, match="multiple"):
        run_phases(net, initial, [(0.015, 0)])
    with pytest.raises(ValueError, match="negative"):
        run_phases(net, initial, [(-1, 0), (2, 10)])


def test_undefined_heading_is_rejected():
    net = Network(1.0)
    with pytest.raises(ValueError, match="weak"):
        decode(np.zeros((1, net.n_tot)), net)
