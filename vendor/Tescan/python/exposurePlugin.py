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


class ExposurePluginFactory(pya.PluginFactory):
    def __init__(self):
        pya.PluginFactory.__init__(self)
        self.register(100005, "exposure_plugin", "Exposure", os.path.join(os.path.dirname(os.path.realpath(__file__)), "../icons/exposure.png"))
        
    def create_plugin(self, manager, root, view):
        return ExposurePlugin()
    
class ExposurePlugin(pya.Plugin):
    CLEAN = 0 # inactive
    CENTER = 1 # lower-left corner defined
    
    def __init__(self):
        pya.Plugin.__init__(self)
        self.state = self.CLEAN
        self.marker = None
        self.center = None
        self.layer = -1
        self.data = None
    
    def mouse_click_event(self, p, buttons, prio):
        if prio and buttons == 8:
            if self.state == self.CLEAN:
                #check for layer
                self.layer, self.datatype = self.getLayer()
                if self.layer == -1 or self.datatype == -1:
                    pya.QMessageBox.critical(pya.Application.instance().main_window(), "Error", "Please select a layer first")
                    return True
                if self.datatype != TECHNOLOGY:
                    pya.QMessageBox.critical(pya.Application.instance().main_window(), "Error", "Exposure area can be inserted in technologic layer only")
                    return True
                # creating new object
                self.state = self.CENTER
                lv = pya.Application.instance().main_window().current_view()
                self.marker = pya.Marker(lv)
                self.center = pya.DPoint(p.x, p.y)
                self.set_cursor(pya.Cursor.Cross)
            else:
                #clean marker
                self.state = self.CLEAN
                self.marker.destroy()
                self.marker = None
                # build ui
                form = ExposureDialog(self.data)
                if not form.exec_():
                    return True
                # store data
                self.data = form.storeData()
                # calc size
                delta = p - self.center
                center = pya.DPoint(min(p.x, self.center.x), min(p.y, self.center.y))
                # build PCell object
                view = pya.Application.instance().main_window().current_view()
                layout = view.active_cellview().layout()
                lib = pya.Library.library_by_name("Tescan")
                if lib == None:
                    raise Exception("Cannot find PCell library Tescan")
                pcell_decl = lib.layout().pcell_declaration("Exposure");
                if pcell_decl == None:
                    raise Exception("Cannot find PCell Exposure")
                params = { 
                    "l": pya.LayerInfo(self.layer, 3),
                    "w": abs(delta.x),
                    "wu": abs(delta.x),
                    "h": abs(delta.y),
                    "hu": abs(delta.y),
                    "s": pya.DPoint(abs(delta.x), abs(delta.y)),
                    "layers": form.layerString(),
                }
                pv = []
                for par in pcell_decl.get_parameters():
                    if par.name in params:
                        pv.append(params[par.name])
                    else:
                        pv.append(par.default)
                t = pya.DTrans(center.x, center.y)
                view.transaction("Create exposure")
                pcell_var = layout.add_pcell_variant(lib, pcell_decl.id(), pv)
                inst = view.active_cellview().cell.insert(pya.DCellInstArray(pcell_var, t))
                view.commit()
                self.set_cursor(pya.Cursor.Arrow)
            return True
        return False
    
    def mouse_moved_event(self, p, buttons, prio):
        if self.state == self.CENTER:
            #generate marker geometry
            box = pya.DBox(self.center, p)
            self.marker.set(box)
            self.set_cursor(pya.Cursor.Cross)

    def deactivated(self):
        self.state = self.CLEAN
        if self.marker:
            self.marker.destroy()
            self.marker = None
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

class ExposureDialog():
    def __init__(self, data):
        thisScript = os.path.realpath(__file__)
        ui_file = pya.QFile(pya.QFileInfo(thisScript).dir().filePath("../ui/exposure.ui"))
        ui_file.open(pya.QIODevice.ReadOnly)
        self.form = pya.QFormBuilder().load(ui_file, pya.Application.instance().main_window())
        ui_file.close()
        self.layerModel = pya.QStandardItemModel()
        self.form.layers.setModel(self.layerModel)
        view = pya.Application.instance().main_window().current_view()
        layout = view.active_cellview().layout()
        layers = layout.layer_infos()
        for layer in layers:
            if layer.datatype == 1:
                item = pya.QStandardItem("Layer " + str(layer.layer))
                item.setCheckable(True)
                if data:
                    if layer.layer in data["layers"]:
                        item.setCheckState(pya.Qt_CheckState.Checked)
                item.setData(layer.layer, 32+1)
                self.layerModel.appendRow(item)
                item._unmanage()

    def exec_(self):
        return self.form.exec_()

    def layerString(self):
        layers = []
        for i in range(self.layerModel.rowCount(pya.QModelIndex())):
            item = self.layerModel.itemFromIndex(self.layerModel.index(i, 0, pya.QModelIndex()))
            if item.checkState == pya.Qt_CheckState.Checked:
                layers.append(str(item.data(33)))
        return ",".join(layers)
    
    def storeData(self):
        data = dict()
        layers = []
        for i in range(self.layerModel.rowCount(pya.QModelIndex())):
            item = self.layerModel.itemFromIndex(self.layerModel.index(i, 0, pya.QModelIndex()))
            if item.checkState == pya.Qt_CheckState.Checked:
                layers.append(item.data(33))
        data["layers"] = layers
        return data
