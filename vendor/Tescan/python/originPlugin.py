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
from tescanformat import *


class OriginPluginFactory(pya.PluginFactory):    
    def __init__(self):
        pya.PluginFactory.__init__(self)
        self.register(100004, "origin_plugin", "Origin", os.path.join(os.path.dirname(os.path.realpath(__file__)), "../icons/origin.png"))
        
    def create_plugin(self, manager, root, view):
        return OriginPlugin()
    
class OriginPlugin(pya.Plugin):
    CLEAN = 0 # inactive
    CENTER = 1 # center defined
    
    def __init__(self):
        pya.Plugin.__init__(self)
        self.state = self.CLEAN
        self.marker = None
        self.marker2 = None
        self.center = None
        self.layer = -1
    
    def mouse_click_event(self, p, buttons, prio):
        if prio and buttons == 8:
            if self.state == self.CLEAN:
                #check for layer
                self.layer, self.datatype = self.getLayer()
                if self.layer == -1 or self.datatype == -1:
                    pya.QMessageBox.critical(pya.Application.instance().main_window(), "Error", "Please select a layer first")
                    return True
                if self.datatype != TECHNOLOGY:
                    pya.QMessageBox.critical(pya.Application.instance().main_window(), "Error", "Origin can be inserted in technologic layer only")
                    return True
                # creating new object
                self.state = self.CENTER
                lv = pya.Application.instance().main_window().current_view()
                self.marker = pya.Marker(lv)
                self.marker2 = pya.Marker(lv)
                self.center = pya.DPoint(p.x, p.y)
                self.set_cursor(pya.Cursor.Cross)
            else:
                #clean marker
                self.state = self.CLEAN
                self.marker.destroy()
                self.marker = None
                self.marker2.destroy()
                self.marker2 = None
                # calc size
                delta = p - self.center
                size = max(abs(delta.x), abs(delta.y))
                # build PCell object
                view = pya.Application.instance().main_window().current_view()
                layout = view.active_cellview().layout()
                lib = pya.Library.library_by_name("Tescan")
                if lib == None:
                    raise Exception("Cannot find PCell library Tescan")
                pcell_decl = lib.layout().pcell_declaration("Origin");
                if pcell_decl == None:
                    raise Exception("Cannot find PCell Origin")
                params = { 
                    "l": pya.LayerInfo(self.layer, 3),
                    "r": size*2,
                    "ru": size*2,
                    "s": pya.DPoint(-size, 0)
                }
                pv = []
                for par in pcell_decl.get_parameters():
                    if par.name in params:
                        pv.append(params[par.name])
                    else:
                        pv.append(par.default)
                t = pya.DTrans(self.center.x, self.center.y)
                view.transaction("Create origin")
                pcell_var = layout.add_pcell_variant(lib, pcell_decl.id(), pv)
                inst = view.active_cellview().cell.insert(pya.DCellInstArray(pcell_var, t))
                view.commit()
                self.set_cursor(pya.Cursor.Arrow)
            return True
        return False
    
    def mouse_moved_event(self, p, buttons, prio):
        if self.state == self.CENTER:
            #calc size
            delta = p - self.center
            size = max(abs(delta.x), abs(delta.y))
            #generate marker geometry
            pts = []
            pts.append(pya.DPoint(-size, 0)+self.center)
            pts.append(pya.DPoint(size, 0)+self.center)
            polygon = pya.DPath(pts, 0)
            self.marker.set(polygon)
            pts = []
            pts.append(pya.DPoint(0, -size)+self.center)
            pts.append(pya.DPoint(0, size)+self.center)
            polygon = pya.DPath(pts, 0)
            self.marker2.set(polygon)
            self.set_cursor(pya.Cursor.Cross)

    def deactivated(self):
        self.state = self.CLEAN
        if self.marker:
            self.marker.destroy()
            self.marker = None
        if self.marker2:
            self.marker2.destroy()
            self.marker2 = None
        self.set_cursor(pya.Cursor.Arrow)
    
    def getLayer(self):
        view = pya.Application.instance().main_window().current_view()
        if view:
            layout = view.active_cellview().layout()
            layerItem = view.current_layer.current()
            layer = layerItem.source_layer
            datatype = layerItem.source_datatype
            return layer, datatype
        return -1, -1
