"""
变换操作模块：平移、旋转、镜像
"""
import math
from typing import Tuple, Union

from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax1, gp_Ax2, gp_Trsf
from OCP.TopoDS import TopoDS_Shape
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform


class Transform:
    """几何变换工具类"""

    @staticmethod
    def translate(shape: TopoDS_Shape, vector: Union[Tuple[float, float, float], gp_Vec]
                  ) -> TopoDS_Shape:
        """平移"""
        vec = vector if isinstance(vector, gp_Vec) else gp_Vec(*vector)
        trsf = gp_Trsf()
        trsf.SetTranslation(vec)
        return BRepBuilderAPI_Transform(shape, trsf, True).Shape()

    @staticmethod
    def rotate(shape: TopoDS_Shape,
               angle_deg: float,
               axis_point: Union[Tuple[float, float, float], gp_Pnt] = (0, 0, 0),
               axis_dir: Union[Tuple[float, float, float], gp_Dir] = (0, 0, 1)
               ) -> TopoDS_Shape:
        """绕轴旋转"""
        pt = axis_point if isinstance(axis_point, gp_Pnt) else gp_Pnt(*axis_point)
        d = axis_dir if isinstance(axis_dir, gp_Dir) else gp_Dir(*axis_dir)
        trsf = gp_Trsf()
        trsf.SetRotation(gp_Ax1(pt, d), math.radians(angle_deg))
        return BRepBuilderAPI_Transform(shape, trsf, True).Shape()

    @staticmethod
    def mirror(shape: TopoDS_Shape,
               point: Union[Tuple[float, float, float], gp_Pnt] = (0, 0, 0),
               normal: Union[Tuple[float, float, float], gp_Dir] = (0, 0, 1)
               ) -> TopoDS_Shape:
        """镜像"""
        pt = point if isinstance(point, gp_Pnt) else gp_Pnt(*point)
        n = normal if isinstance(normal, gp_Dir) else gp_Dir(*normal)
        trsf = gp_Trsf()
        trsf.SetMirror(gp_Ax2(pt, n))
        return BRepBuilderAPI_Transform(shape, trsf, True).Shape()

    @staticmethod
    def scale(shape: TopoDS_Shape, factor: float,
              center: Union[Tuple[float, float, float], gp_Pnt] = (0, 0, 0)
              ) -> TopoDS_Shape:
        """缩放"""
        pt = center if isinstance(center, gp_Pnt) else gp_Pnt(*center)
        trsf = gp_Trsf()
        trsf.SetScale(pt, factor)
        return BRepBuilderAPI_Transform(shape, trsf, True).Shape()

    @staticmethod
    def copyTransform(shape: TopoDS_Shape,
                      translation: Union[Tuple[float, float, float], gp_Vec] = (0, 0, 0),
                      rotate_deg: float = 0.0,
                      axis_dir: Union[Tuple[float, float, float], gp_Dir] = (0, 0, 1)
                      ) -> TopoDS_Shape:
        """平移 + 旋转的复合变换副本"""
        trsf = gp_Trsf()
        vec = translation if isinstance(translation, gp_Vec) else gp_Vec(*translation)
        trsf.SetTranslation(vec)
        if rotate_deg != 0.0:
            rotation = gp_Trsf()
            d = axis_dir if isinstance(axis_dir, gp_Dir) else gp_Dir(*axis_dir)
            rotation.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), d), math.radians(rotate_deg))
            trsf.Multiply(rotation)
        return BRepBuilderAPI_Transform(shape, trsf, True).Shape()
