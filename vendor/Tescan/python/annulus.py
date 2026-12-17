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
from drawing import drawAnnulus

class Annulus(pya.PCellDeclarationHelper):
    def __init__(self):
        super(Annulus, self).__init__()
        # declare the parameters
        self.param("l", self.TypeLayer, "Layer", default = pya.LayerInfo(1, 0))
        self.param("s", self.TypeShape, "", default = pya.DPoint(0, 0.2))
        self.param("s2", self.TypeShape, "", default = pya.DPoint(0.1, 0))
        self.param("r", self.TypeDouble, "Outer radius", default = 0.2)
        self.param("ri", self.TypeDouble, "Inner radius", default = 0.1)
        self.param("aa", self.TypeDouble, "Start angle", default = 0)
        self.param("ab", self.TypeDouble, "End angle", default = 90)
        # this hidden parameter is used to determine whether the radius has changed
        self.param("r_", self.TypeDouble, "Outer radius", default = 0.0, hidden = True)
        self.param("ri_", self.TypeDouble, "Inner radius", default = 0.0, hidden = True)
        self.param("aa_", self.TypeDouble, "Start angle", default = 0, hidden = True)
        self.param("ab_", self.TypeDouble, "End angle", default = 0, hidden = True)

    def display_text_impl(self):
        return "Annulus(L=" + str(self.l) + ",Ro=" + ('%.3f' % self.r) + ",Ri=" + ('%.3f' % self.ri) + ")"
    
    def coerce_parameters_impl(self):
        # determine if numerical parameters were changed or handle was moved
        if self.r != self.r_ or self.ri != self.ri_ or self.aa != self.aa_ or self.ab != self.ab_:
            self.check_sanity()
            self.s = pya.DPoint(math.cos(math.radians(self.aa))*self.r, math.sin(math.radians(self.aa))*self.r)
            self.s2 = pya.DPoint(math.cos(math.radians(self.ab))*self.ri, math.sin(math.radians(self.ab))*self.ri)
        else:
            # handle moved
            self.aa = self.aa_ = math.degrees(math.atan2(self.s.y, self.s.x))
            self.ab = self.ab_ = math.degrees(math.atan2(self.s2.y, self.s2.x))
            self.r = self.r_ = math.sqrt(self.s.x**2+self.s.y**2)
            self.ri = self.ri_ = math.sqrt(self.s2.x**2+self.s2.y**2)
            self.check_sanity()
            self.s = pya.DPoint(math.cos(math.radians(self.aa))*self.r, math.sin(math.radians(self.aa))*self.r)
            self.s2 = pya.DPoint(math.cos(math.radians(self.ab))*self.ri, math.sin(math.radians(self.ab))*self.ri)
        self.aa_ = self.aa
        self.ab_ = self.ab
        self.r_ = self.r
        self.ri_ = self.ri
        
    def check_sanity(self):
        if self.r < self.ri:
            self.r, self.ri = self.ri, self.r
        while self.aa > self.ab:
            self.ab += 360
        while self.ab - 360 > self.aa:
            self.ab -= 360
                
    def can_create_from_shape_impl(self):
        # annulus can be created using any bounding box
        return self.shape.is_box() or self.shape.is_polygon() or self.shape.is_path()
    
    def parameters_from_shape_impl(self):
        # we are using BBox width as annulus diameter
        self.r = self.shape.bbox().width() * self.layout.dbu / 2
        self.l = self.layout.get_info(self.layer)
    
    def transformation_from_shape_impl(self):
        return pya.Trans(self.shape.bbox().center())
    
    def produce_impl(self):
        # draw polygonial representation of annulus
        pts = drawAnnulus(self.ri, self.r, self.aa, self.ab, self.layout.dbu)
        points = []
        for point in pts:
            points.append(pya.Point.from_dpoint(point))
        polygon = pya.Polygon(points)
        shape = self.cell.shapes(self.l_layer).insert(polygon)
        # set Tescan related user properties
        shape.set_property(OBJ_TYPE, ANNULUS)
        shape.set_property(R_MAX, str(self.r / self.layout.dbu))
        shape.set_property(R_MIN, str(self.ri / self.layout.dbu))
        shape.set_property(TH_MIN, str(self.aa))
        shape.set_property(TH_MAX, str(self.ab))
