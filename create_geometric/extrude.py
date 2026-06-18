"""
拉伸模块：从草图沿方向矢量拉伸生成实体/壳体
"""
from typing import Optional, Tuple, Union, List

from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax1
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRepTools import BRepTools
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopoDS import TopoDS, TopoDS_Shape, TopoDS_Face, TopoDS_Wire, TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface


class Extrude:
    """拉伸操作：草图 → 方向矢量 → 实体"""

    def __init__(self, profile: Union[TopoDS_Wire, TopoDS_Face, "Sketch"]):
        if hasattr(profile, "face") and hasattr(profile, "wire"):
            sketch = profile
            self._profile_ = sketch.face if sketch.face is not None else sketch.wire
        elif isinstance(profile, (TopoDS_Wire, TopoDS_Face)):
            self._profile_ = profile
        else:
            raise TypeError("profile must be Sketch, TopoDS_Wire, or TopoDS_Face")

        self._shape_: Optional[TopoDS_Shape] = None
        self._result_faces_: List[TopoDS_Face] = []

    # ------------------------------------------------------------------
    # 直线拉伸
    # ------------------------------------------------------------------

    def prism(self, direction: Union[Tuple[float, float, float], gp_Vec, gp_Dir],
              distance: Optional[float] = None,
              follow_normal: bool = False) -> TopoDS_Shape:
        """
        沿方向矢量拉伸

        Parameters
        ----------
        direction : 方向矢量
        distance : 拉伸距离（当 direction 为 gp_Dir 时需要）
        follow_normal : 若为 True，截面法向始终跟随方向矢量；否则截面保持原始朝向
        """
        vec = self._toVec_(direction)
        self._shape_ = BRepPrimAPI_MakePrism(self._profile_, vec).Shape()
        return self._shape_

    def prismByVector(self, dx: float, dy: float, dz: float,
                      follow_normal: bool = False) -> TopoDS_Shape:
        """通过分量值拉伸"""
        return self.prism(gp_Vec(dx, dy, dz), follow_normal=follow_normal)

    # ------------------------------------------------------------------
    # 旋转拉伸（绕指定轴）
    # ------------------------------------------------------------------

    def revolve(self, axis_point: Union[Tuple[float, float, float], gp_Pnt],
                axis_dir: Union[Tuple[float, float, float], gp_Dir],
                angle_deg: float = 360.0) -> TopoDS_Shape:
        """绕指定轴旋转拉伸"""
        pt = Extrude._toPnt_(axis_point)
        d = Extrude._toDir_(axis_dir)
        self._shape_ = BRepPrimAPI_MakeRevol(
            self._profile_, gp_Ax1(pt, d), angle_deg * 3.1415926535 / 180.0
        ).Shape()
        return self._shape_

    # ------------------------------------------------------------------
    # 多截面放样（Loft / ThruSections）
    # ------------------------------------------------------------------

    @staticmethod
    def loft(profiles: List[Union[TopoDS_Wire, TopoDS_Face]],
             solid: bool = True) -> TopoDS_Shape:
        """通过多个截面放样生成实体"""
        loft_builder = BRepOffsetAPI_ThruSections(solid, False)
        for prof in profiles:
            if isinstance(prof, TopoDS_Wire):
                loft_builder.AddWire(prof)
            elif isinstance(prof, TopoDS_Face):
                loft_builder.AddWire(BRepTools.OuterWire_s(prof))
        loft_builder.Build()
        return loft_builder.Shape()

    # ------------------------------------------------------------------
    # 结果
    # ------------------------------------------------------------------

    @property
    def shape(self) -> Optional[TopoDS_Shape]:
        return self._shape_

    def toVtkPolydata(self):
        """将拉伸结果转为 vtkPolyData"""
        from vtkmodules.vtkCommonDataModel import vtkPolyData
        from vtkmodules.vtkCommonCore import vtkPoints
        from vtkmodules.vtkCommonDataModel import vtkCellArray

        if self._shape_ is None:
            return vtkPolyData()

        mesh = BRepMesh_IncrementalMesh(self._shape_, 1.0)
        mesh.Perform()

        vtk_pts = vtkPoints()
        vtk_cells = vtkCellArray()
        pt_index = 0

        explorer = TopExp_Explorer(self._shape_, TopAbs_FACE)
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
    # 工具
    # ------------------------------------------------------------------

    @staticmethod
    def _toVec_(v) -> gp_Vec:
        if isinstance(v, gp_Vec):
            return v
        if isinstance(v, gp_Dir):
            return gp_Vec(v)
        return gp_Vec(v[0], v[1], v[2])

    @staticmethod
    def _toPnt_(pt) -> gp_Pnt:
        if isinstance(pt, gp_Pnt):
            return pt
        return gp_Pnt(pt[0], pt[1], pt[2])

    @staticmethod
    def _toDir_(d) -> gp_Dir:
        if isinstance(d, gp_Dir):
            return d
        return gp_Dir(d[0], d[1], d[2])
