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

import pya
import math
from tescanformat import *


class Origin(pya.PCellDeclarationHelper):
    def __init__(self):
        super(Origin, self).__init__()
        # declare the parameters
        self.param("l", self.TypeLayer, "Layer", default = pya.LayerInfo(1, 0))
        self.param("s", self.TypeShape, "", default = pya.DPoint(0, 0))
        self.param("r", self.TypeDouble, "Size", default = 0.1)
        # this hidden parameter is used to determine whether the radius has changed
        # or the "s" handle has been moved
        self.param("ru", self.TypeDouble, "Size", default = 0.0, hidden = True)

    def display_text_impl(self):
        # Provide a descriptive text for the cell
        return "Origin"
    
    def coerce_parameters_impl(self):
    
        # We employ coerce_parameters_impl to decide whether the handle or the 
        # numeric parameter has changed (by comparing against the effective 
        # radius ru) and set ru to the effective radius. We also update the 
        # numerical value or the shape, depending on which on has not changed.
        rs = None
        if isinstance(self.s, pya.DPoint): 
            # compute distance in micron
            rs = max(abs(self.s.x), abs(self.s.y))
        if rs != None and abs(self.r-self.ru) < 1e-6:
            self.ru = rs*2
            self.r = rs*2 
        else:
            self.ru = self.r
            self.s = pya.DPoint(-self.r/2, 0)
        
    def can_create_from_shape_impl(self):
        return self.shape.is_box() or self.shape.is_polygon() or self.shape.is_path()
    
    def parameters_from_shape_impl(self):
        self.r = self.shape.bbox().width() * self.layout.dbu
        self.l = self.layout.get_info(self.layer)
    
    def transformation_from_shape_impl(self):
        return pya.Trans(self.shape.bbox().center())
    
    def produce_impl(self):
        # check, if the Origin is inserted into technological layer
        if self.l.datatype != TECHNOLOGY:
            self.cell.shapes(self.l_layer).insert(pya.Text("Error: origin PCell should be placed only in technologic layers", 0, 0))
            return
        # This is the main part of the implementation: create the layout

        # fetch the parameters
        ru_dbu = self.ru / self.layout.dbu
        # draw cross
        points = []
        points.append(pya.Point(-ru_dbu/2,0))
        points.append(pya.Point(+ru_dbu/2,0))
        self.cell.shapes(self.l_layer).insert(pya.Path(points,0))
        points = []
        points.append(pya.Point(0,-ru_dbu/2))
        points.append(pya.Point(0,+ru_dbu/2))
        self.cell.shapes(self.l_layer).insert(pya.Path(points,0))
        points = []
        # draw point, that is recognized by EBL kit as center object
        points.append(pya.Point(0,0))
        points.append(pya.Point(0,0))
        self.cell.shapes(self.l_layer).insert(pya.Path(points,0))
        self.cell.shapes(self.l_layer).insert(pya.Text("Origin", 0, 0))
