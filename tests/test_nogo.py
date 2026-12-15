"""Property: a boat pointing into the wind makes no headway.

Angles are in degrees, 0 = +x (east), counter-clockwise positive.
The wind vector points where the wind blows to.
"""

import math

import numpy as np
from hypothesis import given
from hypothesis import strategies as st

from SwarmSwIM.sail_extension.sail_agent import SailAgent

DT = 0.1  # s
NO_GO_HALF_WIDTH = 20.0  # degrees either side of dead upwind
TOLERANCE = 1e-9  # m, floating-point rounding only; the physical limit is 0


@given(
    wind_speed=st.floats(min_value=1.0, max_value=25.0),
    wind_direction=st.floats(min_value=0.0, max_value=360.0, exclude_max=True),
    offset=st.floats(min_value=-NO_GO_HALF_WIDTH, max_value=NO_GO_HALF_WIDTH),
)
def test_no_headway_when_pointing_into_the_wind(wind_speed, wind_direction, offset):
    """
    Claim: a sailing boat at rest, with its bow within 20 degrees of dead
    upwind, does not move forward. It may stay still or drift backwards.

    Justification: the driving force along the heading is
        F_drive = L*sin(beta) - D*cos(beta)
    with sail lift L, aerodynamic drag D, and apparent wind angle beta off the
    bow (0 = head to wind). At rest, apparent wind equals true wind. Dead
    upwind, F_drive = -D, which pushes the boat backwards. Away from dead
    upwind, positive drive needs tan(beta) > D/L, so at 20 degrees L/D would
    have to exceed about 2.75. The formula alone does not exclude that. Towards
    the edges the claim also relies on soft sails luffing (flapping without
    producing useful lift) this close to the wind.

    Context, not proof: typical boats usefully sail no closer than about 40-45
    degrees to the true wind, so 20 degrees is well inside the no-go zone.

    Source: Larsson & Eliasson, Principles of Yacht Design, 2nd ed.,
    ch. 7 "Sail and Rig Design", p. 152 (drive formula). No source has been
    confirmed for the luffing and 40-45 degree statements.
    """
    wind_rad = math.radians(wind_direction)
    true_wind = wind_speed * np.array([math.cos(wind_rad), math.sin(wind_rad)])
    psi = (wind_direction + 180.0 + offset) % 360.0

    # A new agent per example: vel depends on the last position step.
    agent = SailAgent("boat", Dt=DT, initialHeading=psi)
    assert agent.vel == 0.0, "precondition: the boat starts at rest"

    # Call the physics directly so the navigation cannot change the heading.
    before = agent.pos[:2].copy()
    agent.physics.calculate_speed(agent, true_wind)
    step = agent.pos[:2] - before

    psi_rad = math.radians(psi)
    headway = float(np.dot(step, [math.cos(psi_rad), math.sin(psi_rad)]))

    assert headway <= TOLERANCE, (
        f"boat moved {headway:.6g} m forward in {DT} s ({headway / DT:.6g} m/s) "
        f"with its bow {offset:.6g} deg off dead upwind in {wind_speed:.6g} m/s wind"
    )
