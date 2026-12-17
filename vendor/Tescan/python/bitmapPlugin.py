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
import types
import math


class BitmapPluginFactory(pya.PluginFactory):
    def __init__(self):
        pya.PluginFactory.__init__(self)
        self.register(100007, "bitmap_plugin", "Bitmap", os.path.join(os.path.dirname(os.path.realpath(__file__)), "../icons/bitmap.png"))
        
    def create_plugin(self, manager, root, view):
        return BitmapPlugin()
    
class BitmapPlugin(pya.Plugin):
    CLEAN = 0 # inactive
    FIRST = 1 # lower-left corner defined
    
    def __init__(self):
        pya.Plugin.__init__(self)
        self.file = ""
        self.type = 0
        self.inverted = False
        self.conversion = 0
        self.tile = 10
        self.threshold = 127
        self.min = 0.5
        self.max = 1.5
        self.state = self.CLEAN
        self.marker = None
        self.first = None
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
                self.state = self.FIRST
                lv = pya.Application.instance().main_window().current_view()
                self.marker = pya.Marker(lv)
                self.first = pya.DPoint(p.x, p.y)
                self.set_cursor(pya.Cursor.Cross)
            else:
                #get params
                view = pya.Application.instance().main_window().current_view()
                designfile = view.active_cellview().filename()
                form = BitmapDialog(self.file, self.type, self.inverted, self.conversion, self.tile, self.threshold, self.min, self.max)
                res = form.exec_()
                #clean marker
                self.state = self.CLEAN
                self.marker.destroy()
                self.marker = None
                self.set_cursor(pya.Cursor.Arrow)
                if not res:
                    return True
                image = pya.QImage(pya.QDir.fromNativeSeparators(form.form.file.text))
                self.type = form.form.type.currentIndex
                self.inverted = form.form.invert.isChecked()
                if form.form.polygons.isChecked():
                    self.conversion = 0
                else:
                    self.conversion = 1
                self.tile = form.form.tile.value
                self.threshold = form.form.threshold.value
                self.min = form.form.min.value
                self.max = form.form.max.value
                if not image.isNull():
                    self.file = pya.QDir.fromNativeSeparators(form.form.file.text)
                else:
                    pya.QMessageBox.critical(pya.Application.instance().main_window(), "Error", "Error opening selected image")
                    return True
                # calc size
                delta = p - self.first
                first = pya.DPoint(min(p.x, self.first.x), min(p.y, self.first.y))
                # build PCell object
                view = pya.Application.instance().main_window().current_view()
                layout = view.active_cellview().layout()
                lib = pya.Library.library_by_name("Tescan")
                if lib == None:
                    raise Exception("Cannot find PCell library Tescan")
                if self.type == 0:
                    pcell_decl = lib.layout().pcell_declaration("Binary Image");
                else:
                    pcell_decl = lib.layout().pcell_declaration("Grayscale Image");
                if pcell_decl == None:
                    raise Exception("Cannot find Image PCell")
                #calc width, height
                width = p.x - self.first.x
                height = p.y - self.first.y
                if (abs(width*image.height()/image.width()) > abs(height)):
                    height = width*image.height()/image.width()
                else:
                    width = height*image.width()/image.height()
                width = math.copysign(width, p.x - self.first.x)
                height = math.copysign(height, p.y - self.first.y)
                params = { 
                    "l": pya.LayerInfo(self.layer, self.datatype),
                    "path": self.file,
                    "conversion": self.conversion,
                    "t": self.tile,
                    "th": self.threshold,
                    "inv": self.inverted,
                    "min": self.min,
                    "max": self.max,
                    "px": abs(width/image.width()),
                    "px_": abs(width/image.width()),
                    "s": pya.DPoint(abs(width), abs(height))
                }
                pv = []
                for par in pcell_decl.get_parameters():
                    if par.name in params:
                        pv.append(params[par.name])
                    else:
                        pv.append(par.default)
                # determine reference point
                if width > 0:
                    x = self.first.x
                else:
                    x = self.first.x+width
                if height > 0:
                    y = self.first.y
                else:
                    y = self.first.y+height
                t = pya.DTrans(x, y)
                view.transaction("Create bitmap")
                pcell_var = layout.add_pcell_variant(lib, pcell_decl.id(), pv)
                inst = view.active_cellview().cell.insert(pya.DCellInstArray(pcell_var, t))
                view.commit()
            return True
        return False
    
    def mouse_moved_event(self, p, buttons, prio):
        if self.state == self.FIRST:
            #generate marker geometry
            box = pya.DBox(self.first, p)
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

class BitmapDialog():
    def __init__(self, file, celltype, invert, conversion, tile, threshold, min, max):
        thisScript = os.path.realpath(__file__)
        ui_file = pya.QFile(pya.QFileInfo(thisScript).dir().filePath("../ui/bitmap.ui"))
        ui_file.open(pya.QIODevice.ReadOnly)
        self.form = pya.QFormBuilder().load(ui_file, pya.Application.instance().main_window())
        ui_file.close()
        self.form.minLabel.setHidden(True)
        self.form.maxLabel.setHidden(True)
        self.form.min.setHidden(True)
        self.form.max.setHidden(True)
        self.form.browse.clicked(self.onBrowse)
        self.form.type.currentIndexChanged(self.onTypeChanged)
        self.form.file.setText(pya.QDir.toNativeSeparators(file))
        self.form.type.setCurrentIndex(celltype)
        self.form.invert.setChecked(invert)
        if conversion == 0:
            self.form.polygons.setChecked(True)
        else:
            self.form.dots.setChecked(True)
        self.form.tile.setValue(tile)
        self.form.threshold.setValue(threshold)
        self.form.min.setValue(min)
        self.form.max.setValue(max)

    def exec_(self):
        return self.form.exec_()     
    
    def onBrowse(self, parent):
        formats = pya.QImageReader.supportedImageFormats()
        formatString = ""
        shortString = ""
        if "bmp" in formats:
            formatString += "Windows bitmap (*.bmp);;"
            shortString += "*.bmp "
        if "gif" in formats:
            formatString += "Graphics Interchange Format (*.gif);;"
            shortString += "*.gif "
        if "png" in formats:
            formatString += "Portable Network Graphics (*.png);;"
            shortString += "*.png "
        if "tga" in formats:
            formatString += "Targa (*.tga);;"
            shortString += "*.tga "
        if "tif" in formats:
            formatString += "Tagged Image File Format (*.tif *.tiff);;"
            shortString += "*.tif *.tiff"
        imagesString = f"Images ({shortString})"
        formatString += imagesString
        file = pya.QFileDialog.getOpenFileName(self.form, "Select image", pya.QDir.homePath(), formatString, imagesString)
        if file != "":
            self.form.file.setText(pya.QDir.toNativeSeparators(file))
    
    def onTypeChanged(self, index):
        if index == 0:
            self.form.min.setHidden(True)
            self.form.max.setHidden(True)
            self.form.threshold.setHidden(False)
            self.form.minLabel.setHidden(True)
            self.form.maxLabel.setHidden(True)
            self.form.thLabel.setHidden(False)
        else:
            self.form.min.setHidden(False)
            self.form.max.setHidden(False)
            self.form.threshold.setHidden(True)
            self.form.minLabel.setHidden(False)
            self.form.maxLabel.setHidden(False)
            self.form.thLabel.setHidden(True)