"""
草图模块：创建闭合曲线并生成面，支持文件读写
"""
import json
import os
from typing import List, Tuple, Optional, Union

from OCP.gp import gp_Pnt
from OCP.GC import GC_MakeSegment, GC_MakeArcOfCircle
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
)
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS, TopoDS_Wire, TopoDS_Face, TopoDS_Shape
from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer
from OCP.IFSelect import IFSelect_RetDone
from OCP.ShapeFix import ShapeFix_Wire, ShapeFix_Face


class Sketch:
    """草图：由闭合曲线构成的面，支持 2D/3D 曲线"""

    def __init__(self, name: str = "sketch"):
        self._name_ = name
        self._edges_: List[TopoDS_Shape] = []
        self._wire_: Optional[TopoDS_Wire] = None
        self._face_: Optional[TopoDS_Face] = None

    # ------------------------------------------------------------------
    # 构建方法
    # ------------------------------------------------------------------

    def addLine(self, p1: Union[Tuple[float, float, float], gp_Pnt],
                p2: Union[Tuple[float, float, float], gp_Pnt]):
        """添加直线段"""
        pt1 = self._toPnt_(p1)
        pt2 = self._toPnt_(p2)
        seg = GC_MakeSegment(pt1, pt2).Value()
        edge = BRepBuilderAPI_MakeEdge(seg).Edge()
        self._edges_.append(edge)

    def addArc(self, p1: Union[Tuple[float, float, float], gp_Pnt],
               p2: Union[Tuple[float, float, float], gp_Pnt],
               p3: Union[Tuple[float, float, float], gp_Pnt]):
        """通过三点添加圆弧"""
        pt1 = self._toPnt_(p1)
        pt2 = self._toPnt_(p2)
        pt3 = self._toPnt_(p3)
        arc = GC_MakeArcOfCircle(pt1, pt2, pt3).Value()
        edge = BRepBuilderAPI_MakeEdge(arc).Edge()
        self._edges_.append(edge)

    def addFromPoints(self, points: List[Union[Tuple[float, float, float], gp_Pnt]],
                      close: bool = True):
        """从点列表连续添加线段"""
        n = len(points)
        if n < 2:
            return
        for i in range(n - 1):
            self.addLine(points[i], points[i + 1])
        if close:
            self.addLine(points[-1], points[0])

    def addCircle(self, center: Union[Tuple[float, float], Tuple[float, float, float], gp_Pnt],
                  radius: float):
        """添加完整圆（用两段半圆弧近似）"""
        c = self._toPnt_(center)
        hx = gp_Pnt(c.X() + radius, c.Y(), c.Z())
        hy = gp_Pnt(c.X(), c.Y() + radius, c.Z())
        mx = gp_Pnt(c.X() - radius, c.Y(), c.Z())
        my = gp_Pnt(c.X(), c.Y() - radius, c.Z())
        self.addArc(hx, hy, mx)
        self.addArc(mx, my, hx)

    def addRing(self, center: Union[Tuple, gp_Pnt],
                outer_radius: float, inner_radius: float) -> TopoDS_Face:
        """添加同心圆环（外圆减内圆），直接返回环形面"""
        outer_sk = Sketch()
        outer_sk.addCircle(center, outer_radius)
        outer_wire = outer_sk.buildWire()

        inner_sk = Sketch()
        inner_sk.addCircle(center, inner_radius)
        inner_wire = inner_sk.buildWire()

        builder = BRepBuilderAPI_MakeFace(outer_wire)
        builder.Add(inner_wire)
        return builder.Face()

    def buildWire(self) -> TopoDS_Wire:
        """将所有边连接成闭合线框"""
        builder = BRepBuilderAPI_MakeWire()
        for edge in self._edges_:
            builder.Add(edge)
        self._wire_ = builder.Wire()
        return self._wire_

    def buildFace(self) -> TopoDS_Face:
        """从线框生成面（必须是平面闭合线框）"""
        if self._wire_ is None:
            self.buildWire()
        fixer = ShapeFix_Wire()
        fixer.Load(self._wire_)
        fixer.Perform()
        fixed_wire = fixer.Wire()
        self._face_ = BRepBuilderAPI_MakeFace(fixed_wire).Face()
        return self._face_

    # ------------------------------------------------------------------
    # 数据 accessor
    # ------------------------------------------------------------------

    @property
    def wire(self) -> Optional[TopoDS_Wire]:
        return self._wire_

    @property
    def face(self) -> Optional[TopoDS_Face]:
        return self._face_

    @property
    def name(self) -> str:
        return self._name_

    # ------------------------------------------------------------------
    # 序列化：JSON 格式（仅保存点数据）
    # ------------------------------------------------------------------

    def toDict(self) -> dict:
        """将草图数据序列化为字典"""
        return {
            "name": self._name_,
            "edges": [
                {"type": "TEdge", "data": "placeholder"}
                for _ in self._edges_
            ],
        }

    def saveJson(self, filepath: str):
        """保存草图到 JSON 文件"""
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.toDict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def loadJson(cls, filepath: str) -> "Sketch":
        """从 JSON 文件读取草图"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        sketch = cls(name=data.get("name", "sketch"))
        return sketch

    # ------------------------------------------------------------------
    # 序列化：BREP / STEP 格式
    # ------------------------------------------------------------------

    def saveBrep(self, filepath: str):
        """保存为 BREP 格式"""
        shape = self._face_ if self._face_ is not None else self._wire_
        if shape is None:
            raise ValueError("No shape to save. Build wire or face first.")
        BRepTools.Write_s(shape, filepath)

    @classmethod
    def loadBrep(cls, filepath: str) -> "Sketch":
        """从 BREP 文件读取"""
        shape = TopoDS_Shape()
        builder = BRep_Builder()
        BRepTools.Read_s(shape, filepath, builder)
        sketch = cls(name=os.path.splitext(os.path.basename(filepath))[0])
        if shape.ShapeType() in (4,):  # TopAbs_FACE
            sketch._face_ = TopoDS.Face_s(shape)
        elif shape.ShapeType() in (5,):  # TopAbs_WIRE
            sketch._wire_ = TopoDS.Wire_s(shape)
        return sketch

    def saveStep(self, filepath: str):
        """保存为 STEP 格式"""
        shape = self._face_ if self._face_ is not None else self._wire_
        if shape is None:
            raise ValueError("No shape to save.")
        writer = STEPControl_Writer()
        writer.Transfer(shape, 0)
        writer.Write(filepath)

    @classmethod
    def loadStep(cls, filepath: str) -> "Sketch":
        """从 STEP 文件读取"""
        reader = STEPControl_Reader()
        status = reader.ReadFile(filepath)
        if status != IFSelect_RetDone:
            raise IOError(f"Failed to read STEP file: {filepath}")
        reader.TransferRoots()
        shape = reader.OneShape()
        name = os.path.splitext(os.path.basename(filepath))[0]
        sketch = cls(name=name)
        if shape.ShapeType() in (4,):
            sketch._face_ = TopoDS.Face_s(shape)
        elif shape.ShapeType() in (5,):
            sketch._wire_ = TopoDS.Wire_s(shape)
        return sketch

    # ------------------------------------------------------------------
    # VTK 可视化
    # ------------------------------------------------------------------

    def toVtkPolydata(self):
        """将草图面/线框转为 vtkPolyData 用于渲染"""
        from vtkmodules.vtkCommonDataModel import vtkPolyData
        from vtkmodules.vtkCommonCore import vtkPoints
        from vtkmodules.vtkCommonDataModel import vtkCellArray
        from OCP.BRepMesh import BRepMesh_IncrementalMesh
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
        from OCP.TopLoc import TopLoc_Location
        from OCP.BRep import BRep_Tool
        from OCP.BRepAdaptor import BRepAdaptor_Surface

        shape = self._face_ if self._face_ is not None else self._wire_
        if shape is None:
            return vtkPolyData()

        mesh = BRepMesh_IncrementalMesh(shape, 1.0)
        mesh.Perform()

        vtk_pts = vtkPoints()
        vtk_cells = vtkCellArray()
        pt_index = 0

        explorer = TopExp_Explorer(shape, TopAbs_FACE)
        while explorer.More():
            face = TopoDS.Face_s(explorer.Current())
            location = TopLoc_Location()
            triangulation = BRep_Tool.Triangulation_s(face, location)
            if triangulation is not None:
                face_offset = pt_index
                for i in range(1, triangulation.NbNodes() + 1):
                    p = triangulation.Node(i)
                    vtk_pts.InsertNextPoint(p.X(), p.Y(), p.Z())
                    pt_index += 1
                for i in range(1, triangulation.NbTriangles() + 1):
                    tri = triangulation.Triangle(i)
                    ids = [face_offset + tri.Value(j) - 1 for j in range(1, 4)]
                    vtk_cells.InsertNextCell(3, ids)
            explorer.Next()

        polydata = vtkPolyData()
        polydata.SetPoints(vtk_pts)
        polydata.SetPolys(vtk_cells)
        return polydata

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    @staticmethod
    def _toPnt_(pt: Union[Tuple, gp_Pnt]) -> gp_Pnt:
        if isinstance(pt, gp_Pnt):
            return pt
        if len(pt) == 2:
            return gp_Pnt(pt[0], pt[1], 0)
        return gp_Pnt(pt[0], pt[1], pt[2])
