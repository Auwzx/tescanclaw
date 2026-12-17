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
from drawing import drawCircle


class Circle(pya.PCellDeclarationHelper):
    def __init__(self):
        super(Circle, self).__init__()
        # declare the parameters
        self.param("l", self.TypeLayer, "Layer", default = pya.LayerInfo(1, 0))
        self.param("s", self.TypeShape, "", default = pya.DPoint(0, 0))
        self.param("r", self.TypeDouble, "Radius", default = 0.1)
        # this hidden parameter is used to determine whether the radius has changed
        self.param("ru", self.TypeDouble, "Radius", default = 0.0, hidden = True)

    def display_text_impl(self):
        return "Circle(L=" + str(self.l) + ",R=" + ('%.3f' % self.r) + ")"
    
    def coerce_parameters_impl(self):
        rs = None
        if isinstance(self.s, pya.DPoint): 
            rs = self.s.distance(pya.DPoint(0, 0))
        if rs != None and abs(self.r-self.ru) < 1e-6:
            self.ru = rs
            self.r = rs 
        else:
            self.ru = self.r
            self.s = pya.DPoint(-self.r, 0)
        
    def can_create_from_shape_impl(self):
        # circle can be created from aby bounding box
        return self.shape.is_box() or self.shape.is_polygon() or self.shape.is_path()
    
    def parameters_from_shape_impl(self):
        # we are yusing BBox width as diameter
        self.r = self.shape.bbox().width() * self.layout.dbu / 2
        self.l = self.layout.get_info(self.layer)
    
    def transformation_from_shape_impl(self):
        return pya.Trans(self.shape.bbox().center())
    
    def produce_impl(self):
        # draw polygonial representation of the Circle
        pts = drawCircle(self.ru, self.layout.dbu)
        points = []
        for point in pts:
            points.append(pya.Point.from_dpoint(point))
        polygon = pya.Polygon(points)
        shape = self.cell.shapes(self.l_layer).insert(polygon)
        # set Tescan related user properties
        shape.set_property(OBJ_TYPE, ANNULUS)
        shape.set_property(R_MAX, str(self.r / self.layout.dbu))
        shape.set_property(R_MIN, "0")
        shape.set_property(TH_MIN, "0")
        shape.set_property(TH_MAX, "360")
