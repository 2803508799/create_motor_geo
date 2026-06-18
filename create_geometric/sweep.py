"""
扫掠模块：草图沿扫掠路径（脊线）生成实体
"""
from typing import Optional, Tuple, Union, List

from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax1
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe, BRepOffsetAPI_MakePipeShell
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopoDS import TopoDS, TopoDS_Shape, TopoDS_Wire, TopoDS_Face, TopoDS_Edge
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
from OCP.GC import GC_MakeSegment, GC_MakeArcOfCircle
from OCP.GeomAPI import GeomAPI_PointsToBSpline
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.GeomAbs import GeomAbs_C0
from OCP.BRepAdaptor import BRepAdaptor_Curve


class SweepPath:
    """扫掠路径构建器"""

    def __init__(self):
        self._edges_: List[TopoDS_Edge] = []

    def addLine(self, p1: Union[Tuple[float, float, float], gp_Pnt],
                p2: Union[Tuple[float, float, float], gp_Pnt]):
        pt1 = p1 if isinstance(p1, gp_Pnt) else gp_Pnt(*p1)
        pt2 = p2 if isinstance(p2, gp_Pnt) else gp_Pnt(*p2)
        seg = GC_MakeSegment(pt1, pt2).Value()
        self._edges_.append(BRepBuilderAPI_MakeEdge(seg).Edge())

    def addArc(self, p1: Union[Tuple[float, float, float], gp_Pnt],
               p2: Union[Tuple[float, float, float], gp_Pnt],
               p3: Union[Tuple[float, float, float], gp_Pnt]):
        pt1 = p1 if isinstance(p1, gp_Pnt) else gp_Pnt(*p1)
        pt2 = p2 if isinstance(p2, gp_Pnt) else gp_Pnt(*p2)
        pt3 = p3 if isinstance(p3, gp_Pnt) else gp_Pnt(*p3)
        arc = GC_MakeArcOfCircle(pt1, pt2, pt3).Value()
        self._edges_.append(BRepBuilderAPI_MakeEdge(arc).Edge())

    def fromPoints(self, points: List[Union[Tuple[float, float, float], gp_Pnt]]):
        """从离散点拟合为 B 样条路径"""
        arr = TColgp_Array1OfPnt(1, len(points))
        for i, p in enumerate(points):
            pt = p if isinstance(p, gp_Pnt) else gp_Pnt(*p)
            arr.SetValue(i + 1, pt)
        spline = GeomAPI_PointsToBSpline(arr).Curve()
        self._edges_.append(BRepBuilderAPI_MakeEdge(spline).Edge())

    def buildWire(self) -> TopoDS_Wire:
        builder = BRepBuilderAPI_MakeWire()
        for e in self._edges_:
            builder.Add(e)
        return builder.Wire()


class Sweep:
    """扫掠操作：将截面沿脊线扫掠"""

    def __init__(self, profile: Union[TopoDS_Wire, TopoDS_Face, "Sketch"]):
        if hasattr(profile, "face") and hasattr(profile, "wire"):
            sketch = profile
            self._profile_ = sketch.face if sketch.face is not None else sketch.wire
        elif isinstance(profile, (TopoDS_Wire, TopoDS_Face)):
            self._profile_ = profile
        else:
            raise TypeError("profile must be Sketch, TopoDS_Wire, or TopoDS_Face")

        self._spine_: Optional[TopoDS_Wire] = None
        self._shape_: Optional[TopoDS_Shape] = None

    # ------------------------------------------------------------------
    # 普通扫掠 - 截面法向跟随路径切线
    # ------------------------------------------------------------------

    def pipe(self, spine: TopoDS_Wire) -> TopoDS_Shape:
        """
        沿脊线扫掠，截面法向自动跟随路径切线方向

        Parameters
        ----------
        spine : 扫掠路径（脊线 Wire）
        """
        self._spine_ = spine
        self._shape_ = BRepOffsetAPI_MakePipe(spine, self._profile_).Shape()
        return self._shape_

    # ------------------------------------------------------------------
    # 高级扫掠 - 可控制截面朝向
    # ------------------------------------------------------------------

    def pipeShell(self, spine: TopoDS_Wire,
                  with_correction: bool = False) -> TopoDS_Shape:
        """
        使用 MakePipeShell 进行高级扫掠

        Parameters
        ----------
        spine : 扫掠路径
        with_correction : 是否启用截面自交修正
        """
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
        from OCP.Law import Law_Function
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform

        pipe_shell = BRepOffsetAPI_MakePipeShell(spine)
        if isinstance(self._profile_, TopoDS_Wire):
            pipe_shell.Add(self._profile_)
        else:
            explorer = TopExp_Explorer(self._profile_, TopAbs_FACE)
            if explorer.More():
                pipe_shell.Add(TopoDS.Wire_s(explorer.Current()))
        pipe_shell.Build()
        pipe_shell.MakeSolid()
        self._spine_ = spine
        self._shape_ = pipe_shell.Shape()
        return self._shape_

    # ------------------------------------------------------------------
    # 沿自定义路径直接扫掠
    # ------------------------------------------------------------------

    def sweepAlongPoints(self,
                         profile: Union[TopoDS_Wire, TopoDS_Face],
                         path_points: List[Union[Tuple[float, float, float], gp_Pnt]]
                         ) -> TopoDS_Shape:
        """沿点列表生成的路径扫掠"""
        path = SweepPath()
        path.fromPoints(path_points)
        spine = path.buildWire()
        return self.pipe(spine)

    # ------------------------------------------------------------------
    # 结果与可视化
    # ------------------------------------------------------------------

    @property
    def shape(self) -> Optional[TopoDS_Shape]:
        return self._shape_

    @property
    def spine(self) -> Optional[TopoDS_Wire]:
        return self._spine_

    def toVtkPolydata(self):
        """将扫掠结果转为 vtkPolyData"""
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

    def toVtkPolydataForSpine(self):
        """将脊线转为 vtkPolyData 用于渲染"""
        from vtkmodules.vtkCommonDataModel import vtkPolyData
        from vtkmodules.vtkCommonCore import vtkPoints
        from vtkmodules.vtkCommonDataModel import vtkCellArray

        if self._spine_ is None:
            return vtkPolyData()

        vtk_pts = vtkPoints()
        vtk_lines = vtkCellArray()

        explorer = TopExp_Explorer(self._spine_, 2)  # TopAbs_EDGE
        idx = 0
        while explorer.More():
            edge = TopoDS_Edge(explorer.Current())
            adaptor = BRepAdaptor_Curve(edge)
            n_samples = 50
            for i in range(n_samples + 1):
                t = adaptor.FirstParameter() + (adaptor.LastParameter() - adaptor.FirstParameter()) * i / n_samples
                p = adaptor.Value(t)
                vtk_pts.InsertNextPoint(p.X(), p.Y(), p.Z())
            line_ids = list(range(idx, idx + n_samples + 1))
            vtk_lines.InsertNextCell(n_samples + 1, line_ids)
            idx += n_samples + 1
            explorer.Next()

        polydata = vtkPolyData()
        polydata.SetPoints(vtk_pts)
        polydata.SetLines(vtk_lines)
        return polydata
