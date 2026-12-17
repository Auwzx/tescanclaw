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

from addLayer import addLayerWin
from tescanformat import *
import pya, os


def removeLayer():
    app = pya.Application.instance()
    mw = app.main_window()
    mw.cancel()
    action = mw.menu().action("edit_menu.layer_menu.delete_layer")
    action.trigger()

def addLayer():
    win = addLayerWin()
    win.newLayer()
    
def editLayer():
    win = addLayerWin()
    win.editLayer()

def expProp():
    app = pya.Application.instance()
    mw = app.main_window()
    action = mw.menu().action("edit_menu.macro_in_menu_editProperties")
    action.trigger()

def viewReloaded():
    view = pya.Application.instance().main_window().current_view_index
    viewCreated(view)
    
def viewCreated(index):
    #index layers
    view = pya.Application.instance().main_window().current_view()
    view.clear_layers()
    indexLayers()
    view.on_layer_list_changed(layerListChanged)
         
def indexLayers():
    view = pya.Application.instance().main_window().current_view()
    for cell in range(view.cellviews()):
        layout = view.cellview(cell).layout()
        if not layout:
            return
        layers = layout.layer_infos()
        for layer in layers:
            registerLayer(layer.layer, layer.datatype)

def layerListChanged(flags):
    if flags & 0b0010:
        groupLayerList()
    
def groupLayerList():
    view = pya.Application.instance().main_window().current_view()
    iter = view.begin_layers()
    while True:
        name = iter.current().name
        if name != "Graphic" or name != "Marker" or name != "Technologic" or name != "Other":
            layer = iter.current().source_layer
            datatype = iter.current().source_datatype
            cell = iter.current().source_cellview
            if layer != -1 or datatype != -1:
                iter.current().delete()
                registerLayer(layer, datatype)
        if not iter.at_end():
            iter.next_sibling(1)
        else:
            break
    
def createGraphicsGroup(index):
    win = pya.Application.instance().main_window()
    view = win.view(index)
    begin = view.begin_layers()
    props = pya.LayerProperties()
    props.name = "Graphic"
    view.insert_layer(begin, props)

def createOtherGroup(index):
    win = pya.Application.instance().main_window()
    view = win.view(index)
    begin = view.begin_layers()
    props = pya.LayerProperties()
    props.frame_color = 12632256
    props.fill_color = 12632256
    props.name = "Other"
    view.insert_layer(begin, props)

def createMarkersGroup(index):
    win = pya.Application.instance().main_window()
    view = win.view(index)
    begin = view.begin_layers()
    props = pya.LayerProperties()
    props.name = "Marker"
    props.dither_pattern = 3
    view.insert_layer(begin, props)

def createTechnologyGroup(index):
    win = pya.Application.instance().main_window()
    view = win.view(index)
    begin = view.begin_layers()
    props = pya.LayerProperties()
    props.name = "Technologic"
    props.dither_pattern = 1
    props.line_style = 2
    view.insert_layer(begin, props)

def findLayer(name):
    parent = None
    view = pya.Application.instance().main_window().current_view()
    iter = view.begin_layers()
    while True:
        props = iter.current()
        if props.name == name:
            parent = iter
            break
        if not iter.at_end():
            iter.next_sibling(1)
        else:
            break
    return parent

def registerLayer(lay, datatype):
    view = pya.Application.instance().main_window().current_view()
    #find parent
    if datatype == GRAPHIC:
        searched = "Graphic"
    elif datatype == MARKER:
        searched = "Marker"
    elif datatype == TECHNOLOGY:
        searched = "Technologic"
    else:
        searched = "Other"
    parent = findLayer(searched)
    #when not found create it
    if parent is None:
        index = pya.Application.instance().main_window().current_view_index
        if datatype == GRAPHIC:
            createGraphicsGroup(index)
        elif datatype == MARKER:
            createMarkersGroup(index)
        elif datatype == TECHNOLOGY:
            createTechnologyGroup(index)
        else:
            createOtherGroup(index)
        #sort entries
        win = pya.Application.instance().main_window()
        win.cm_lv_sort_by_dli()
    parent = findLayer(searched)
    props = pya.LayerProperties()
    props.source = str(lay)+"/"+str(datatype)
    view.init_layer_properties(props)
    props.name = "Layer " + str(lay)
    view.insert_layer(parent.last_child(), props)
