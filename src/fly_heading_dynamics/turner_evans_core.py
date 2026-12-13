# veloc_integr.py is a software which simulates angular velocity integration
# circuits
#
# Copyright © 2016 Howard Hughes Medical Institute
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
# 1. Redistributions of source code must retain the above copyright
# notice, this list of conditions and the following disclaimer.
# 2. Redistributions in binary form must reproduce the above copyright
# notice, this list of conditions and the following disclaimer in the
# documentation and/or other materials provided with the distribution.
# 3. Neither the name of the organization nor the
# names of its contributors may be used to endorse or promote products
# derived from this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY Howard Hughes Medical Institute ''AS IS'' AND
# ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED. IN NO EVENT SHALL Howard Hughes Medical Institute BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
# LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
# OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH
# DAMAGE.
#

# Source: https://github.com/hrouault/ang_veloc_integr at d20978df4580dd215a7390957ccbcbd1ff5b6a60, veloc_integr.py
# Retained Network, thr_lin and f_mat. f_mat reads nts from its network
# instead of the top-level script so the model can be imported independently.

import numpy as np
from numpy import pi
from scipy.stats import vonmises


def thr_lin(x):
    """Threshold linear function
    """
    x_cp = np.copy(x)
    x_cp[x_cp < 0] = 0
    return x_cp


def f_mat(t, y, net):
    """Dynamical system function
    """
    out = np.zeros(net.n_tot)

    nwt = net.n_wedgetot
    nts = net.n_tileside
    mat1 = net.fullconn[:nwt, nwt:]
    out[:nwt] = np.dot(mat1, y[nwt:]) + net.off_eb

    mat2 = net.fullconn[nwt:, :nwt]
    out[nwt:] = np.dot(mat2, y[:nwt]) + 1.0
    out[nwt:nwt + nts] += net.vel_left
    out[nwt + nts:] += net.vel_right

    out = thr_lin(out)

    out -= y

    out[:nwt] /= net.tau
    out[nwt:] /= net.tau / 1.2

    return out


class Network():

    """variable describing connectivity, etc"""

    def __init__(self, ebeff):
        # neuron time constant in seconds
        self.tau = 0.080

        self.alpha = 10.0

        self.n_per_wedge = 3
        npw = self.n_per_wedge
        self.n_per_tile = 1
        npt = self.n_per_tile
        self.n_tile = 9
        nt = self.n_tile
        self.n_wedgetot = 2 * self.n_per_wedge * self.n_tile
        nwt = self.n_wedgetot
        self.n_tileside = self.n_tile * self.n_per_tile
        nts = self.n_tileside
        self.n_tot = nwt + 2 * nts

        self.ebeff = ebeff

        self.kappa = 12

        self.pos_wedge = np.linspace(0, 2 * pi, 2 * nt * npw, endpoint=False)
        self.pos_left = np.linspace(0, 2 * pi, nt * npt, endpoint=False)
        self.pos_right = np.linspace(0, 2 * pi, nt * npt, endpoint=False)

        xaxis = np.linspace(0, 2 * pi, nwt, endpoint=False)

        self.beta = 25.0
        self.off_eb = -0.0001

        self.conn_pl_e = np.zeros((nts, nwt))
        self.conn_pr_e = np.zeros((nts, nwt))
        self.conn_e_pl = np.zeros((nwt, nts))
        self.conn_e_pr = np.zeros((nwt, nts))
        self.fullconn = np.zeros((nwt + 2 * nts, nwt + 2 * nts))

        for i in np.arange(nt):
            for j in np.arange(npw):
                for k in np.arange(npt):
                    netc = self.alpha / nwt
                    self.conn_pl_e[i * npt + k, 2 * i * npw + j] = netc
                    self.conn_pr_e[i * npt + k, 2 * i * npw + j + npw] = netc
        inh = self.beta / nwt
        self.conn_pl_e -= inh
        self.conn_pr_e -= inh

        for i in np.arange(nt):
            for j in np.arange(npt):
                view1 = self.conn_e_pl[:, i * npt + j]
                shifts = xaxis - (i + 1.35) * 2 * pi / nt + pi / nwt
                vonm = vonmises.pdf(shifts, self.kappa) / nts
                view1 += self.alpha * vonm
                shifts = xaxis - (i + 0.5) * 2 * pi / nt + pi / nwt
                vonm = vonmises.pdf(shifts, self.kappa) / nts
                view1 += 0.5 * self.alpha * vonm
                view2 = self.conn_e_pr[:, i * npt + j]
                shifts = xaxis - (i - 0.35) * 2 * pi / nt + pi / nwt
                vonm = vonmises.pdf(shifts, self.kappa) / nts
                view2 += self.alpha * vonm
                shifts = xaxis - (i + 0.5) * 2 * pi / nt + pi / nwt
                vonm = vonmises.pdf(shifts, self.kappa) / nts
                view2 += 0.5 * self.alpha * vonm

                view1 *= self.ebeff
                view2 *= self.ebeff

        self.fullconn[nwt:nwt + nts, :nwt] = self.conn_pl_e
        self.fullconn[nwt + nts:nwt + 2 * nts, :nwt] = self.conn_pr_e
        self.fullconn[:nwt, nwt:nwt + nts] = self.conn_e_pl
        self.fullconn[:nwt, nwt + nts:nwt + 2 * nts] = self.conn_e_pr

        self.vel_left = 0.0
        self.vel_right = 0.0
