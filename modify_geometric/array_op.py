"""
阵列操作模块：圆周阵列、线性阵列
"""
import math
from typing import Tuple, Union, List, Optional

from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax1, gp_Trsf
from OCP.TopoDS import TopoDS_Shape
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse


class ArrayOp:
    """阵列操作工具类"""

    @staticmethod
    def circularArray(shape: TopoDS_Shape, count: int,
                      axis_point: Union[Tuple[float, float, float], gp_Pnt] = (0, 0, 0),
                      axis_dir: Union[Tuple[float, float, float], gp_Dir] = (0, 0, 1),
                      fuse: bool = True) -> TopoDS_Shape:
        """
        圆周阵列

        Parameters
        ----------
        shape : 源形体
        count : 阵列数量（含原始形体）
        axis_point : 旋转轴原点
        axis_dir : 旋转轴方向
        fuse : 是否融合为一个形体
        """
        if count <= 1:
            return shape

        pt = axis_point if isinstance(axis_point, gp_Pnt) else gp_Pnt(*axis_point)
        d = axis_dir if isinstance(axis_dir, gp_Dir) else gp_Dir(*axis_dir)
        angle = 2 * math.pi / count

        if fuse:
            result = shape
            for i in range(1, count):
                trsf = gp_Trsf()
                trsf.SetRotation(gp_Ax1(pt, d), angle * i)
                copy_shape = BRepBuilderAPI_Transform(shape, trsf, True).Shape()
                result = BRepAlgoAPI_Fuse(result, copy_shape).Shape()
            return result
        else:
            # 返回列表暂不支持，返回融合体
            result = shape
            for i in range(1, count):
                trsf = gp_Trsf()
                trsf.SetRotation(gp_Ax1(pt, d), angle * i)
                copy_shape = BRepBuilderAPI_Transform(shape, trsf, True).Shape()
                result = BRepAlgoAPI_Fuse(result, copy_shape).Shape()
            return result

    @staticmethod
    def circularCut(main: TopoDS_Shape,
                    cutter: TopoDS_Shape,
                    count: int,
                    axis_point: Union[Tuple[float, float, float], gp_Pnt] = (0, 0, 0),
                    axis_dir: Union[Tuple[float, float, float], gp_Dir] = (0, 0, 1)
                    ) -> TopoDS_Shape:
        """
        圆周阵列切割：将 cutter 绕轴阵列 count 份，依次切去 main

        Parameters
        ----------
        main : 被切割形体
        cutter : 单个切割体
        count : 阵列数量
        """
        if count <= 0:
            return main

        pt = axis_point if isinstance(axis_point, gp_Pnt) else gp_Pnt(*axis_point)
        d = axis_dir if isinstance(axis_dir, gp_Dir) else gp_Dir(*axis_dir)
        angle = 2 * math.pi / count

        result = main
        for i in range(count):
            trsf = gp_Trsf()
            trsf.SetRotation(gp_Ax1(pt, d), angle * i)
            copy_cutter = BRepBuilderAPI_Transform(cutter, trsf, True).Shape()
            result = BRepAlgoAPI_Cut(result, copy_cutter).Shape()
        return result

    @staticmethod
    def linearArray(shape: TopoDS_Shape, count: int,
                    spacing: Union[Tuple[float, float, float], gp_Vec],
                    fuse: bool = True) -> TopoDS_Shape:
        """
        线性阵列

        Parameters
        ----------
        shape : 源形体
        count : 数量
        spacing : 间距矢量
        fuse : 是否融合
        """
        if count <= 1:
            return shape

        vec = spacing if isinstance(spacing, gp_Vec) else gp_Vec(*spacing)
        result = shape
        for i in range(1, count):
            trsf = gp_Trsf()
            trsf.SetTranslation(vec * i)
            copy_shape = BRepBuilderAPI_Transform(shape, trsf, True).Shape()
            if fuse:
                result = BRepAlgoAPI_Fuse(result, copy_shape).Shape()
        return result
