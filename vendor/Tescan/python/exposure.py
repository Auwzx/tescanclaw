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


class Exposure(pya.PCellDeclarationHelper):
    def __init__(self):

        # Important: initialize the super class
        super(Exposure, self).__init__()

        # declare the parameters
        #basic
        self.param("l", self.TypeLayer, "Layer", default = pya.LayerInfo(1, 0))
        self.param("s", self.TypeShape, "", default = pya.DPoint(0, 0))
        #geometry
        self.param("w", self.TypeDouble, "Width", default=10.0)
        self.param("h", self.TypeDouble, "Height", default=10.0)
        #previous
        self.param("wu", self.TypeDouble, "Width", default = 0.0, hidden = True)
        self.param("hu", self.TypeDouble, "Width", default = 0.0, hidden = True)
        #Exposure params
        self.param("layers", self.TypeString, "Exposed layers", default="")


    def display_text_impl(self):
        # Provide a descriptive text for the cell
        return "Exposure"
    
    def coerce_parameters_impl(self):
    
        # We employ coerce_parameters_impl to decide whether the handle or the 
        # numeric parameter has changed (by comparing against the effective 
        # radius ru) and set ru to the effective radius. We also update the 
        # numerical value or the shape, depending on which on has not changed.
        ws = None
        hs = None
        if isinstance(self.s, pya.DPoint): 
            ws = self.s.x
            hs = self.s.y
        if (ws != None and abs(self.w-self.wu) < 1e-6) and (hs != None and abs(self.h-self.hu) < 1e-6):
            self.wu = ws
            self.w = ws 
            self.hu = hs
            self.h = hs
        else:
            self.wu = self.w
            self.hu = self.h
            self.s = pya.DPoint(self.wu, self.hu)
    
    def can_create_from_shape_impl(self):
        # Exposure area can be created from any bounding box
        return self.shape.is_box() or self.shape.is_polygon() or self.shape.is_path()
    
    def parameters_from_shape_impl(self):
        # we use the BBox dimensions for our exposure area
        self.w = self.shape.bbox().width() * self.layout.dbu
        self.h = self.shape.bbox().height() * self.layout.dbu
        self.l = self.layout.get_info(self.layer)
    
    def transformation_from_shape_impl(self):
        # Implement the "Create PCell from shape" protocol: we use the center of the shape's
        # bounding box to determine the transformation
        return pya.Trans(self.shape.bbox().left, self.shape.bbox().bottom)
    
    def produce_impl(self):
        # check, if the exposure area is inside technological layer
        if self.l.datatype != TECHNOLOGY:
            self.cell.shapes(self.l_layer).insert(pya.Text("Error: exposure PCell should be placed only in technologic layers", 0, 0))
            return
        if self.layers == "":
            self.cell.shapes(self.l_layer).insert(pya.Text("Error: no layers selected for patterning", 0, 0))
            return
        # fetch the parameters
        w_dbu = self.wu / self.layout.dbu
        h_dbu = self.hu / self.layout.dbu
        
        # create the shape
        points = []
        points.append(pya.Point(0,0))
        points.append(pya.Point(w_dbu,0))
        points.append(pya.Point(w_dbu,h_dbu))
        points.append(pya.Point(0,h_dbu))
        points.append(pya.Point(0,0))
        shape = self.cell.shapes(self.l_layer).insert(pya.Polygon(points,0))
        # fill layer list
        shape.set_property(LAYERS, self.layers)
        text = "Layers " + self.layers
        shape = self.cell.shapes(self.l_layer).insert(pya.Text(text, 0, 0))
