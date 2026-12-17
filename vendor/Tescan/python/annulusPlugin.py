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
import os
from drawing import *


class AnnulusPluginFactory(pya.PluginFactory):
    def __init__(self):
        pya.PluginFactory.__init__(self)
        self.register(100003, "annulus_plugin", "Annulus", os.path.join(os.path.dirname(os.path.realpath(__file__)), "../icons/annulus.png"))
        
    def create_plugin(self, manager, root, view):
        return AnnulusPlugin()

class AnnulusPlugin(pya.Plugin):
    CLEAN = 0 # inactive
    CENTER = 1 # center defined
    RADIUS = 2 # center and inner radius defined
    
    def __init__(self):
        pya.Plugin.__init__(self)
        self.state = self.CLEAN
        self.marker = None
        self.radiusMarker = None
        self.iCircleMarker = None
        self.oCircleMarker = None
        self.center = None
        self.radius = None
        self.start = None
        self.layer = -1
        self.datatype = -1
    
    def mouse_click_event(self, p, buttons, prio):
        if prio and buttons == 8:
            if self.state == self.CLEAN:
                #check for layer
                self.layer, self.datatype = self.getLayer()
                if self.layer == -1 or self.datatype == -1:
                    pya.QMessageBox.critical(pya.Application.instance().main_window(), "Error", "Please select a layer first")
                    return True
                # creating new object
                self.state = self.CENTER
                lv = pya.Application.instance().main_window().current_view()
                self.marker = pya.Marker(lv)
                self.radiusMarker = pya.Marker(lv)
                self.radiusMarker.line_style = 1
                self.radiusMarker.frame_color = 8421504
                self.center = pya.DPoint(p.x, p.y)
                self.set_cursor(pya.Cursor.Cross)
            elif self.state == self.CENTER:
                self.state = self.RADIUS
                #clean step 1 markers
                self.marker.destroy()
                self.marker = None
                self.radiusMarker.destroy()
                self.radiusMarker = None
                # calc radius
                delta = p - self.center
                self.radius = math.sqrt(delta.x**2+delta.y**2)
                # calc start angle
                self.start = math.degrees(math.atan2(delta.y, delta.x))
                #create step 2 marker
                lv = pya.Application.instance().main_window().current_view()
                self.marker = pya.Marker(lv)
                self.iCircleMarker = pya.Marker(lv)
                self.iCircleMarker.line_style = 1
                self.iCircleMarker.vertex_size = 0
                self.iCircleMarker.frame_color = 8421504
                self.oCircleMarker = pya.Marker(lv)
                self.oCircleMarker.line_style = 1
                self.oCircleMarker.vertex_size = 0
                self.oCircleMarker.frame_color = 8421504
                pts = drawCircle(self.radius, offset=self.center)
                polygon = pya.DPolygon(pts)
                self.iCircleMarker.set(polygon)
                self.set_cursor(pya.Cursor.Cross)
                self.mouse_moved_event(p, buttons, prio)
            else:
                #clean marker
                self.state = self.CLEAN
                self.marker.destroy()
                self.marker = None
                self.iCircleMarker.destroy()
                self.iCircleMarker = None
                self.oCircleMarker.destroy()
                self.oCircleMarker = None
                # calc radius
                delta = p - self.center
                radius2 = math.sqrt(delta.x**2+delta.y**2)
                # calc end angle
                end = math.degrees(math.atan2(delta.y, delta.x))
                # coerce parameters
                self.start = math.fmod(self.start, 360);
                if self.start < 0:
                    self.start += 360
                end = math.fmod(end, 360);
                if end < 0:
                    end += 360
                # build PCell object
                view = pya.Application.instance().main_window().current_view()
                layout = view.active_cellview().layout()
                lib = pya.Library.library_by_name("Tescan")
                if lib == None:
                    raise Exception("Cannot find PCell library Tescan")
                pcell_decl = lib.layout().pcell_declaration("Annulus");
                if pcell_decl == None:
                    raise Exception("Cannot find PCell Annulus")
                if self.radius > radius2:
                    self.radius, radius2 = radius2, self.radius
                params = { 
                    "l": pya.LayerInfo(self.layer, self.datatype),
                    "ri": self.radius,
                    "ri_": self.radius,
                    "r": radius2,
                    "r_": radius2,
                    "aa": self.start,
                    "aa_": self.start,
                    "ab": end,
                    "ab_": end,
                    "s": pya.DPoint(math.cos(math.radians(self.start))*self.radius, math.sin(math.radians(self.start))*self.radius),
                    "s2": pya.DPoint(math.cos(math.radians(end))*radius2, math.sin(math.radians(end))*radius2)
                }
                pv = []
                for par in pcell_decl.get_parameters():
                    if par.name in params:
                        pv.append(params[par.name])
                    else:
                        pv.append(par.default)
                t = pya.DTrans(self.center.x, self.center.y)
                view.transaction("Create annulus")
                pcell_var = layout.add_pcell_variant(lib, pcell_decl.id(), pv)
                inst = view.active_cellview().cell.insert(pya.DCellInstArray(pcell_var, t))
                view.commit()
                self.set_cursor(pya.Cursor.Arrow)
            return True
        return False
    
    def mouse_moved_event(self, p, buttons, prio):
        if self.state == self.CENTER:
            # calc radius
            delta = p - self.center
            r = math.sqrt(delta.x**2+delta.y**2)
            # generate marker geometry
            pts = drawCircle(r, offset=self.center)
            polygon = pya.DPolygon(pts)
            self.marker.set(polygon)
            pts = []
            pts.append(self.center)
            pts.append(p)
            path = pya.DPath(pts, 0)
            self.radiusMarker.set(path)
            self.set_cursor(pya.Cursor.Cross)
        elif self.state == self.RADIUS:
            # calc radius
            delta = p - self.center
            radius2 = math.sqrt(delta.x**2+delta.y**2)
            # calc end angle
            end = math.degrees(math.atan2(delta.y, delta.x))
            pts = drawAnnulus(self.radius, radius2, self.start, end, offset=self.center)
            polygon = pya.DPolygon(pts)
            self.marker.set(polygon)
            pts = drawCircle(radius2, offset=self.center)
            polygon = pya.DPolygon(pts)
            self.oCircleMarker.set(polygon)
            self.set_cursor(pya.Cursor.Cross)

    def deactivated(self):
        self.state = self.CLEAN
        if self.marker:
            self.marker.destroy()
            self.marker = None
        if self.radiusMarker:
            self.radiusMarker.destroy()
            self.radiusMarker = None
        if self.iCircleMarker:
            self.iCircleMarker.destroy()
            self.iCircleMarker = None
        if self.oCircleMarker:
            self.oCircleMarker.destroy()
            self.oCircleMarker = None
        self.set_cursor(pya.Cursor.Arrow)

    # get active layer
    def getLayer(self):
        view = pya.Application.instance().main_window().current_view()
        if view:
            layout = view.active_cellview().layout()
            layerItem = view.current_layer.current()
            layer = layerItem.source_layer
            datatype = layerItem.source_datatype
            return layer, datatype
        return -1, -1
