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
from tescanformat import EXP_FACTOR

class GrayImage(pya.PCellDeclarationHelper):

  def __init__(self):
    # Important: initialize the super class
    super(GrayImage, self).__init__()
    # declare the parameters
    self.param("l", self.TypeLayer, "Layer", default = pya.LayerInfo(1, 0))
    self.param("path", self.TypeString, "Path", default = "")
    self.param("conversion", self.TypeList, "Conversion method", default = 0, choices = [["Polygons", 0], ["Dots", 1]])
    self.param("px", self.TypeDouble, "Pixel size", default = 1)
    self.param("px_", self.TypeDouble, "Pixel size hidden", default = 1, hidden = True)
    self.param("t", self.TypeInt, "Tile size", default = 10)
    self.param("min", self.TypeDouble, "Min. exp. factor", default = 0.5)
    self.param("max", self.TypeDouble, "Max. exp. factor", default = 1.5)
    self.param("inv", self.TypeBoolean, "Inverted", default = False)
    self.param("s", self.TypeShape, "", default = pya.DPoint(0, 0))
    self.error = None

  def display_text_impl(self):
    if not self.error:
      return "GrayscaleImage(" + self.path + ")"
    else:
      return "GrayscaleImage(" + self.error + ")"
  
  def coerce_parameters_impl(self):
    image = pya.QImage(self.path)
    imgwidth = image.width()
    imgheight = image.height()
    if imgwidth == 0 or imgheight == 0:
      return
    if self.px == self.px_:
      # handle moved
      width = self.s.x
      height = self.s.y
      if (abs(width*imgheight/imgwidth) > abs(height)):
        height = width*imgheight/imgwidth
      else:
        width = height*imgwidth/imgheight
      width = abs(width)
      height = abs(height)
      self.px = self.px_ = width/imgwidth
      self.s = pya.DPoint(width, height)
    else:
      # params chenged
      self.s = pya.DPoint(imgwidth*self.px, imgheight*self.px)
      self.px_ = self.px    
  def can_create_from_shape_impl(self):
    return False
  
  def parameters_from_shape_impl(self):
    pass
    
  def transformation_from_shape_impl(self):
    pass
  
  def produce_impl(self):
    dbu = self.layout.dbu
    # resolve path
    path = self.path
    # open image
    image = pya.QImage(path)
    if image.isNull():
      self.error = "Error opening image"
      return
    image = image.convertToFormat(pya.QImage.Format_ARGB32)
    if self.inv:
      image.invertPixels()
    width = image.width()
    height = image.height()
    if self.conversion == 0:
      tilesx = math.ceil(width/self.t)
      tilesy = math.ceil(height/self.t)
      for tiley in range(tilesy):
        for tilex in range(tilesx):
          tile = image.copy(tilex*self.t, tiley*self.t, self.t, self.t)
          polygons = dict()
          # generate pixels
          rangex = rangey = self.t
          if self.t * (tilex + 1) > width:
            rangex = width % self.t
          if self.t * (tiley + 1) > height:
            rangey = height % self.t
          for y in range(rangey):
            for x in range(rangex):
              color = pya.QColor.fromRgba(tile.pixel(x, y))
              alpha = color.alpha
              if alpha > 127:
                x1 = (tilex*self.t+x)*self.px/dbu
                y1 = (height-tiley*self.t-y)*self.px/dbu
                x2 = (tilex*self.t+x+1)*self.px/dbu
                y2 = (height-tiley*self.t-(y+1))*self.px/dbu
                pixelColor = (color.red+color.blue+color.green)/3
                if not pixelColor in polygons:
                  polygons[pixelColor] = []
                polygons[pixelColor].append(pya.Polygon(pya.Box(pya.Point.from_dpoint(pya.DPoint(x1, y1)), pya.Point.from_dpoint(pya.DPoint(x2, y2)))))
          # merge
          for color, pixels in polygons.items():
            processor = pya.EdgeProcessor()
            merged = processor.simple_merge_p2p(pixels, False, False)
            exp = self.expFactor(color)
            for polygon in merged:
              shape = self.cell.shapes(self.l_layer).insert(polygon)
              if exp != 1.0:
                shape.set_property(EXP_FACTOR, str(exp))
    else:
      rangex = image.width()
      rangey = image.height()
      for y in range(rangey):
        for x in range(rangex):
          color = pya.QColor.fromRgba(image.pixel(x, y))
          alpha = color.alpha
          if alpha > 127:
            pixelColor = (color.red+color.blue+color.green)/3
            exp = self.expFactor(pixelColor)
            p = pya.DPoint((x+0.5)*self.px, (rangey-y-0.5)*self.px)
            pts = []
            pts.append(p)
            pts.append(p)
            path = pya.DPath(pts, 0)
            shape = self.cell.shapes(self.l_layer).insert(path)
            if exp != 1.0:
                shape.set_property(EXP_FACTOR, str(exp))
    self.error = None

  def expFactor(self, pixelValue):
    return self.min + (self.max - self.min)/255*pixelValue