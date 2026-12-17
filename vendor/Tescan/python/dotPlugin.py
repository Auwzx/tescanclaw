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
import os


class DotPluginFactory(pya.PluginFactory):
    def __init__(self):
        pya.PluginFactory.__init__(self)
        self.register(100006, "dot_plugin", "Dot", os.path.join(os.path.dirname(os.path.realpath(__file__)), "../icons/dot.png"))
        
    def create_plugin(self, manager, root, view):
        return DotPlugin()
    
class DotPlugin(pya.Plugin):
    
    def __init__(self):
        pya.Plugin.__init__(self)
    
    def mouse_click_event(self, p, buttons, prio):
        if prio and buttons == 8:
            layer = self.getLayer()
            if layer == -1:
                pya.QMessageBox.critical(pya.Application.instance().main_window(), "Error", "Please select a layer first")
                return True
            pts = []
            pts.append(p)
            pts.append(p)
            path = pya.DPath(pts, 0)
            view = pya.Application.instance().main_window().current_view()
            view.transaction("Create dot")
            inst = view.active_cellview().cell.shapes(layer).insert(path)
            view.commit()
            return True
        return False
    
    def mouse_moved_event(self, p, buttons, prio):
        pass
        
    def deactivated(self):
        pass

    # get active layer
    def getLayer(self):
        view = pya.Application.instance().main_window().current_view()
        if view:
            layout = view.active_cellview().layout()
            layerItem = view.current_layer.current()
            layer = layerItem.source_layer
            datatype = layerItem.source_datatype
            if layer == -1 or datatype == -1:
                return -1
            return layout.layer(layer, datatype)
        return -1
