"""
曲面模块：通过 UV 参数形式创建空间曲面
"""
from typing import Callable, List, Optional, Tuple, Union

from OCP.gp import gp_Pnt, gp_Vec, gp_Dir
from OCP.Geom import (
    Geom_BSplineSurface,
    Geom_BezierSurface,
    Geom_Plane,
    Geom_CylindricalSurface,
    Geom_ConicalSurface,
    Geom_SphericalSurface,
    Geom_ToroidalSurface,
)
from OCP.TColgp import TColgp_Array2OfPnt, TColgp_Array1OfPnt
from OCP.TColStd import TColStd_Array1OfReal, TColStd_Array1OfInteger
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopoDS import TopoDS, TopoDS_Face, TopoDS_Shape
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool


class Surface:
    """
    UV 曲面：通过参数方程或控制点定义曲面
    """

    def __init__(self, name: str = "surface"):
        self._name_ = name
        self._face_: Optional[TopoDS_Face] = None

    # ------------------------------------------------------------------
    # 方式一：UV 参数方程
    # ------------------------------------------------------------------

    def fromParametric(self,
                       func: Callable[[float, float], Tuple[float, float, float]],
                       u_range: Tuple[float, float] = (0.0, 1.0),
                       v_range: Tuple[float, float] = (0.0, 1.0),
                       u_samples: int = 20,
                       v_samples: int = 20,
                       degree_u: int = 3,
                       degree_v: int = 3) -> TopoDS_Face:
        """
        从 UV 参数方程创建曲面

        Parameters
        ----------
        func : f(u, v) -> (x, y, z)
        u_range, v_range : 参数范围
        u_samples, v_samples : 采样点数目（用作 B 样条的控制点）
        degree_u, degree_v : B 样条阶数
        """
        pts = []
        u0, u1 = u_range
        v0, v1 = v_range

        for i in range(u_samples + 1):
            u = u0 + (u1 - u0) * i / u_samples
            row = []
            for j in range(v_samples + 1):
                v = v0 + (v1 - v0) * j / v_samples
                x, y, z = func(u, v)
                row.append(gp_Pnt(x, y, z))
            pts.append(row)

        return self._buildBsplineFromGrid_(pts, degree_u, degree_v)

    # ------------------------------------------------------------------
    # 方式二：控制点网格
    # ------------------------------------------------------------------

    def fromControlPoints(self,
                          control_grid: List[List[Union[Tuple[float, float, float], gp_Pnt]]],
                          degree_u: int = 3,
                          degree_v: int = 3) -> TopoDS_Face:
        """
        从控制点网格创建 B 样条曲面

        Parameters
        ----------
        control_grid : 二维控制点网格 control_grid[u][v]
        degree_u, degree_v : U/V 方向阶数
        """
        pts = []
        for row in control_grid:
            pt_row = []
            for p in row:
                pt_row.append(p if isinstance(p, gp_Pnt) else gp_Pnt(*p))
            pts.append(pt_row)

        return self._buildBsplineFromGrid_(pts, degree_u, degree_v)

    def fromPointsInterpolate(self,
                              points: List[List[Union[Tuple[float, float, float], gp_Pnt]]]
                              ) -> TopoDS_Face:
        """
        从采样点插值生成曲面（通过所有点）

        Parameters
        ----------
        points : 二维采样点网格 points[u][v]
        """
        nu = len(points)
        nv = len(points[0]) if points else 0

        arr = TColgp_Array2OfPnt(1, nu, 1, nv)
        for i, row in enumerate(points):
            for j, p in enumerate(row):
                pt = p if isinstance(p, gp_Pnt) else gp_Pnt(*p)
                arr.SetValue(i + 1, j + 1, pt)

        api = GeomAPI_PointsToBSplineSurface(arr, 3, 8, 0, 1e-6)
        surface = api.Surface()
        self._face_ = BRepBuilderAPI_MakeFace(surface, 1e-6).Face()
        return self._face_

    # ------------------------------------------------------------------
    # 方式三：基本解析曲面
    # ------------------------------------------------------------------

    def fromPlane(self, origin: Tuple[float, float, float],
                  normal: Tuple[float, float, float],
                  size_u: float = 100.0, size_v: float = 100.0) -> TopoDS_Face:
        """创建平面"""
        from OCP.gp import gp_Ax3, gp_Pnt, gp_Dir
        ax3 = gp_Ax3(gp_Pnt(*origin), gp_Dir(*normal))
        plane = Geom_Plane(ax3)
        self._face_ = BRepBuilderAPI_MakeFace(plane, -size_u / 2, size_u / 2,
                                              -size_v / 2, size_v / 2, 1e-6).Face()
        return self._face_

    def fromCylinder(self, radius: float, height: float,
                     center: Tuple[float, float, float] = (0, 0, 0),
                     axis_dir: Tuple[float, float, float] = (0, 0, 1)) -> TopoDS_Face:
        """创建圆柱面"""
        from OCP.gp import gp_Ax3, gp_Pnt, gp_Dir
        ax3 = gp_Ax3(gp_Pnt(*center), gp_Dir(*axis_dir))
        cylinder = Geom_CylindricalSurface(ax3, radius)
        self._face_ = BRepBuilderAPI_MakeFace(cylinder, 0, 2 * 3.141592653589793,
                                              0, height, 1e-6).Face()
        return self._face_

    def fromSphere(self, radius: float,
                   center: Tuple[float, float, float] = (0, 0, 0)) -> TopoDS_Face:
        """创建球面"""
        from OCP.gp import gp_Ax3, gp_Pnt, gp_Dir
        ax3 = gp_Ax3(gp_Pnt(*center), gp_Dir(0, 0, 1))
        sphere = Geom_SphericalSurface(ax3, radius)
        self._face_ = BRepBuilderAPI_MakeFace(sphere, 0, 2 * 3.141592653589793,
                                              0, 3.141592653589793, 1e-6).Face()
        return self._face_

    # ------------------------------------------------------------------
    # 工具：常用 UV 函数
    # ------------------------------------------------------------------

    @staticmethod
    def ruledSurfaceFunc(p1: Tuple[float, float, float],
                         p2: Tuple[float, float, float]
                         ) -> Callable[[float, float], Tuple[float, float, float]]:
        """直纹面：f(u, v) = (1-v)*P1(u) + v*P2(u)"""
        def f(u, v):
            x = (1 - v) * p1[0] + v * p2[0]
            y = (1 - v) * p1[1] + v * p2[1]
            z = (1 - v) * p1[2] + v * p2[2]
            return x, y, z
        return f

    @staticmethod
    def revolutionFunc(profile_points: List[Tuple[float, float, float]],
                       axis_dir: Tuple[float, float, float] = (0, 0, 1),
                       axis_origin: Tuple[float, float, float] = (0, 0, 0)
                       ) -> Callable[[float, float], Tuple[float, float, float]]:
        """旋转面参数方程：将轮廓绕轴旋转"""
        import math

        def f(u, v):
            idx = int(u * (len(profile_points) - 1))
            frac = u * (len(profile_points) - 1) - idx
            if idx >= len(profile_points) - 1:
                p = profile_points[-1]
            else:
                px = profile_points[idx][0] + frac * (profile_points[idx + 1][0] - profile_points[idx][0])
                py = profile_points[idx][1] + frac * (profile_points[idx + 1][1] - profile_points[idx][1])
                pz = profile_points[idx][2] + frac * (profile_points[idx + 1][2] - profile_points[idx][2])
                p = (px, py, pz)

            angle = v * 2 * math.pi
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            x = p[0] * cos_a - p[1] * sin_a
            y = p[0] * sin_a + p[1] * cos_a
            z = p[2]
            return x, y, z

        return f

    # ------------------------------------------------------------------
    # 结果与可视化
    # ------------------------------------------------------------------

    @property
    def face(self) -> Optional[TopoDS_Face]:
        return self._face_

    @property
    def name(self) -> str:
        return self._name_

    def toVtkPolydata(self):
        """将曲面转为 vtkPolyData"""
        from vtkmodules.vtkCommonDataModel import vtkPolyData
        from vtkmodules.vtkCommonCore import vtkPoints
        from vtkmodules.vtkCommonDataModel import vtkCellArray

        if self._face_ is None:
            return vtkPolyData()

        mesh = BRepMesh_IncrementalMesh(self._face_, 1.0)
        mesh.Perform()

        vtk_pts = vtkPoints()
        vtk_cells = vtkCellArray()
        pt_index = 0

        explorer = TopExp_Explorer(self._face_, TopAbs_FACE)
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
    # 内部
    # ------------------------------------------------------------------

    def _buildBsplineFromGrid_(self, pts: List[List[gp_Pnt]],
                               deg_u: int, deg_v: int) -> TopoDS_Face:
        nu = len(pts)
        nv = len(pts[0]) if pts else 0
        arr = TColgp_Array2OfPnt(1, nu, 1, nv)
        for i, row in enumerate(pts):
            for j, p in enumerate(row):
                arr.SetValue(i + 1, j + 1, p)

        api = GeomAPI_PointsToBSplineSurface(arr, deg_u, deg_v, 0, 1e-6)
        geom_surface = api.Surface()
        self._face_ = BRepBuilderAPI_MakeFace(geom_surface, 1e-6).Face()
        return self._face_
