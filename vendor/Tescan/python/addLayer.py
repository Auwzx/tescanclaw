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

from pya import *
import os
from tescanformat import *


class addLayerWin:
    def __init__(self):
        thisScript = os.path.realpath(__file__)
        ui_file = QFile(QFileInfo(thisScript).dir().filePath("../ui/layerEdit.ui"))
        ui_file.open(QIODevice.ReadOnly)
        self.form = QFormBuilder().load(ui_file, Application.instance().main_window())
        ui_file.close()
        self.form.datatypeLabel.setHidden(True)
        self.form.datatype.setHidden(True)
        self.form.type.currentIndexChanged(self.onIndexChanged)

    def onIndexChanged(self, index):
        if index == 3:
            self.form.datatype.setHidden(False)
            self.form.datatypeLabel.setHidden(False)
        else:
            self.form.datatype.setHidden(True)
            self.form.datatypeLabel.setHidden(True)

    def newLayer(self):
        view = Application.instance().main_window().current_view()
        if view:
            if self.form.exec_():
                layout = view.active_cellview().layout()
                lay = self.form.layer.value
                datatype = self.form.type.currentIndex+1
                if datatype == 4:
                    datatype = self.form.datatype.value
                layid = layout.find_layer(lay, datatype)
                if layid is None:
                    layid = layout.insert_layer(LayerInfo(lay, datatype))
                    view.add_missing_layers()
                else:
                    QMessageBox.critical(self.form, "Error", "Specified layer allready exists")
        else:
            QMessageBox.critical(Application.instance().main_window(), "Error", "No view open for operation: create new layer")

    def editLayer(self):
        view = Application.instance().main_window().current_view()
        if view:
            layout = view.active_cellview().layout()
            layerItem = view.current_layer.current()
            layer = layerItem.source_layer
            datatype = layerItem.source_datatype
            if layer == -1 or datatype == -1:
                QMessageBox.critical(Application.instance().main_window(), "Error", "No valid layer selected for editing it's properties")
                return
            if datatype == GRAPHIC or datatype == MARKER or datatype == TECHNOLOGY:
                self.form.type.setCurrentIndex(datatype - 1)
            else:
                self.form.type.setCurrentIndex(3)
                self.form.datatype.setValue(datatype)
            self.form.layer.setValue(layer)
            layerindex = layout.layer(layer, datatype)
            if self.form.exec_():
                lay = self.form.layer.value
                datatype = self.form.type.currentIndex+1
                if datatype == 4:
                    datatype = self.form.datatype.value
                layid = layout.find_layer(lay, datatype)
                if layid is None:
                    view.delete_layer(view.current_layer)
                    layout.set_info(layerindex, LayerInfo(lay, datatype))
                    view.add_missing_layers()
                else:
                    QMessageBox.critical(self.form, "Error", "Specified layer allready exists")
        else:
            QMessageBox.critical(Application.instance().main_window(), "Error", "No view open for operation: edit layer specification")
