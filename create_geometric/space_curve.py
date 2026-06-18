"""
空间曲线模块：按关系式或空间点生成 3D 曲线
"""
import math
from typing import Callable, List, Optional, Tuple, Union

from OCP.gp import gp_Pnt, gp_Vec
from OCP.Geom import Geom_BSplineCurve, Geom_Line, Geom_Circle
from OCP.GeomAPI import GeomAPI_PointsToBSpline, GeomAPI_Interpolate
from OCP.TColgp import TColgp_Array1OfPnt, TColgp_HArray1OfPnt
from OCP.TColStd import TColStd_HArray1OfReal, TColStd_HArray1OfInteger
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopoDS import TopoDS_Edge, TopoDS_Wire
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve


class SpaceCurve:
    """
    空间曲线：支持参数方程、离散点插值/拟合两种方式生成
    """

    def __init__(self, name: str = "space_curve"):
        self._name_ = name
        self._edge_: Optional[TopoDS_Edge] = None
        self._wire_: Optional[TopoDS_Wire] = None

    # ------------------------------------------------------------------
    # 方式一：参数方程
    # ------------------------------------------------------------------

    def fromParametric(self,
                       func: Callable[[float], Tuple[float, float, float]],
                       t_range: Tuple[float, float] = (0.0, 1.0),
                       num_samples: int = 100) -> TopoDS_Edge:
        """
        从参数方程生成空间曲线

        Parameters
        ----------
        func : 参数方程 f(t) -> (x, y, z)，t ∈ [0, 1]
        t_range : 参数范围
        num_samples : 采样点数（控制精度）
        """
        points = []
        t0, t1 = t_range
        for i in range(num_samples + 1):
            t = t0 + (t1 - t0) * i / num_samples
            x, y, z = func(t)
            points.append(gp_Pnt(x, y, z))
        return self._pointsToBspline_(points)

    @staticmethod
    def helix(radius: float, pitch: float, height: float,
              center: Tuple[float, float, float] = (0, 0, 0),
              num_turns: Optional[int] = None) -> List[Tuple[float, float, float]]:
        """
        生成螺旋线采样点

        Returns
        -------
        螺旋线的 (x, y, z) 点列表，可直接传给 fromPoints
        """
        if num_turns is None:
            num_turns = int(height / pitch)
        total_angle = 2 * math.pi * num_turns
        n_pts = num_turns * 72
        pts = []
        cx, cy, cz = center
        for i in range(n_pts + 1):
            t = total_angle * i / n_pts
            x = cx + radius * math.cos(t)
            y = cy + radius * math.sin(t)
            z = cz + pitch * t / (2 * math.pi)
            pts.append((x, y, z))
        return pts

    # ------------------------------------------------------------------
    # 方式二：离散点插值 / 拟合
    # ------------------------------------------------------------------

    def fromPoints(self,
                   points: List[Union[Tuple[float, float, float], gp_Pnt]],
                   interpolate: bool = True) -> TopoDS_Edge:
        """
        从空间点列表生成曲线

        Parameters
        ----------
        points : 空间点列表
        interpolate : True 为插值（通过所有点），False 为拟合（逼近）
        """
        pts = [p if isinstance(p, gp_Pnt) else gp_Pnt(*p) for p in points]

        if interpolate:
            return self._pointsToInterpolate_(pts)
        else:
            return self._pointsToBspline_(pts)

    # ------------------------------------------------------------------
    # 方式三：直线 / 圆
    # ------------------------------------------------------------------

    def fromLine(self, p1: Union[Tuple, gp_Pnt], p2: Union[Tuple, gp_Pnt]
                 ) -> TopoDS_Edge:
        """创建直线"""
        pt1 = p1 if isinstance(p1, gp_Pnt) else gp_Pnt(*p1)
        pt2 = p2 if isinstance(p2, gp_Pnt) else gp_Pnt(*p2)
        line = Geom_Line(pt1, gp_Vec(pt1, pt2))
        self._edge_ = BRepBuilderAPI_MakeEdge(line).Edge()
        return self._edge_

    def fromCircle(self, center: Union[Tuple, gp_Pnt],
                   radius: float,
                   normal: Union[Tuple, gp_Vec] = (0, 0, 1)) -> TopoDS_Edge:
        """创建空间圆"""
        from OCP.gp import gp_Ax2, gp_Dir
        c = center if isinstance(center, gp_Pnt) else gp_Pnt(*center)
        n = normal if isinstance(normal, gp_Dir) else gp_Dir(*normal)
        ax2 = gp_Ax2(c, n)
        circle = Geom_Circle(ax2, radius)
        self._edge_ = BRepBuilderAPI_MakeEdge(circle).Edge()
        return self._edge_

    # ------------------------------------------------------------------
    # 结果
    # ------------------------------------------------------------------

    @property
    def edge(self) -> Optional[TopoDS_Edge]:
        return self._edge_

    @property
    def name(self) -> str:
        return self._name_

    def toVtkPolydata(self):
        """将曲线转为 vtkPolyData（折线近似）"""
        from vtkmodules.vtkCommonDataModel import vtkPolyData
        from vtkmodules.vtkCommonCore import vtkPoints
        from vtkmodules.vtkCommonDataModel import vtkCellArray

        if self._edge_ is None:
            return vtkPolyData()

        vtk_pts = vtkPoints()
        vtk_lines = vtkCellArray()

        adaptor = BRepAdaptor_Curve(self._edge_)
        n_samples = 200
        for i in range(n_samples + 1):
            t = (adaptor.FirstParameter() +
                 (adaptor.LastParameter() - adaptor.FirstParameter()) * i / n_samples)
            p = adaptor.Value(t)
            vtk_pts.InsertNextPoint(p.X(), p.Y(), p.Z())

        line_ids = list(range(n_samples + 1))
        vtk_lines.InsertNextCell(n_samples + 1, line_ids)

        polydata = vtkPolyData()
        polydata.SetPoints(vtk_pts)
        polydata.SetLines(vtk_lines)
        return polydata

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    def _pointsToBspline_(self, pts: List[gp_Pnt]) -> TopoDS_Edge:
        arr = TColgp_Array1OfPnt(1, len(pts))
        for i, p in enumerate(pts):
            arr.SetValue(i + 1, p)
        spline = GeomAPI_PointsToBSpline(arr).Curve()
        self._edge_ = BRepBuilderAPI_MakeEdge(spline).Edge()
        return self._edge_

    def _pointsToInterpolate_(self, pts: List[gp_Pnt]) -> TopoDS_Edge:
        arr = TColgp_HArray1OfPnt(1, len(pts))
        for i, p in enumerate(pts):
            arr.SetValue(i + 1, p)

        params = TColStd_HArray1OfReal(1, len(pts))
        for i in range(len(pts)):
            params.SetValue(i + 1, i / (len(pts) - 1))

        interpolator = GeomAPI_Interpolate(arr, params, False, 1e-6)
        interpolator.Perform()
        if interpolator.IsDone():
            self._edge_ = BRepBuilderAPI_MakeEdge(interpolator.Curve()).Edge()
        else:
            self._edge_ = self._pointsToBspline_(pts)
        return self._edge_
