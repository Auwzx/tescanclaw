# Tescan EBL add-on for KLayout GDSII editor
# Copyright (C) 2019-2021 Tescan Brno s.r.o.
#
# Tescan EBL kit add-on for KLayout GDSII editor is free software:
# you can redistribute it and/or modify it under the terms of the GNU
# General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later
# version.
#
# Tescan EBL kit add-on for KLayout GDSII editor is distributed in
# the hope that it will be useful, but WITHOUT ANY WARRANTY; without
# even the implied warranty of MERCHANTABILITY or FITNESS FOR A
# PARTICULAR PURPOSE.  See the GNU General Public License for more
# details.
#
# You should have received a copy of the GNU General Public License
# along with Tescan EBL kit add-on for KLayout GDSII editor. If not,
# see <https://www.gnu.org/licenses/>.

import math
import pya

# common drawing code

# Draw arc
# r - arc radius
# start - arc start angle
# stop - arc end angle
# dbu - scale factor
# offset - arc center
# orientation - 0 - counter-clockwise, 1 - clockwise
# returns - list of points describing arc
def drawArc(r, start, stop, dbu = 1, offset = pya.DPoint(0,0), orientation = 0):
    if stop <= start:
        stop += 360
    pts = []
    anglestep = 11.25
    # first point
    if orientation == 0:
        angle = start
    else:
        angle = stop
    pts.append(pya.DPoint(math.cos(math.radians(angle))*r / dbu, math.sin(math.radians(angle))*r / dbu) + offset)
    next = True
    while next:
        if orientation == 0:
            angle += anglestep
            angle -= math.fmod(angle, anglestep)
        else:
            angle -= anglestep
            shift = math.fmod(angle, anglestep)
            if shift > 1e-6:
                angle += anglestep - shift
        if (orientation == 0 and angle >= stop) or (orientation == 1 and angle <= start):
            next = False
        else:
            # draw point
            pts.append(pya.DPoint(math.cos(math.radians(angle))*r / dbu, math.sin(math.radians(angle))*r / dbu) + offset)
    # last point
    if orientation == 0:
        pts.append(pya.DPoint(math.cos(math.radians(stop))*r / dbu, math.sin(math.radians(stop))*r / dbu) + offset)
    else:
        pts.append(pya.DPoint(math.cos(math.radians(start))*r / dbu, math.sin(math.radians(start))*r / dbu) + offset)
    return pts

# Draw pie
# r - pie radius
# start - pie start angle
# stop - pie end angle
# dbu - scale factor
# offset - center
# returns - list of points describing Pie
def drawPie(r, start, stop, dbu = 1, offset = pya.DPoint(0,0)):
    # draw pie arc
    # draw central point
    pts = drawArc(r, start, stop, dbu, offset)
    pts.append(pya.DPoint(0, 0) + offset)
    return pts

# Draw annulus
# r1 - inner radius
# r2 - outer radius
# start - pie start angle
# stop - pie end angle
# dbu - scale factor
# offset - center
# returns - list of points describing Annulus
def drawAnnulus(r1, r2, start, stop, dbu = 1, offset = pya.DPoint(0,0)):
    pts = drawArc(r1, start, stop, dbu, offset)
    arc = drawArc(r2, start, stop, dbu, offset, 1)
    for point in arc:
        pts.append(point)
    return pts

# Draw circle
# r - radius
# dbu - scale factor
# offset - center
# iangle - polygon angle offset
# returns - list of points describing Circle
def drawCircle(r, dbu = 1, offset = pya.DPoint(0,0), iangle = 0):
    pts = []
    da = math.pi * 2 / 32
    iangle = iangle * math.pi / 180
    for i in range(0, 32):
        pts.append(pya.DPoint(r / dbu * math.cos(i * da + iangle), r / dbu * math.sin(i * da + iangle))+offset)
    return pts
