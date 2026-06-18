"""
布尔操作模块：并集、差集、交集
"""
from typing import Optional

from OCP.TopoDS import TopoDS_Shape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse, BRepAlgoAPI_Common


class BooleanOp:
    """布尔操作工具类"""

    @staticmethod
    def cut(main: TopoDS_Shape, tool: TopoDS_Shape) -> TopoDS_Shape:
        """差集：main - tool"""
        return BRepAlgoAPI_Cut(main, tool).Shape()

    @staticmethod
    def fuse(shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> TopoDS_Shape:
        """并集：shape_a ∪ shape_b"""
        return BRepAlgoAPI_Fuse(shape_a, shape_b).Shape()

    @staticmethod
    def common(shape_a: TopoDS_Shape, shape_b: TopoDS_Shape) -> TopoDS_Shape:
        """交集：shape_a ∩ shape_b"""
        return BRepAlgoAPI_Common(shape_a, shape_b).Shape()

    @staticmethod
    def batchFuse(shapes: list) -> Optional[TopoDS_Shape]:
        """批量融合多个形体"""
        if not shapes:
            return None
        result = shapes[0]
        for s in shapes[1:]:
            result = BRepAlgoAPI_Fuse(result, s).Shape()
        return result

    @staticmethod
    def batchCut(main: TopoDS_Shape, cutters: list) -> TopoDS_Shape:
        """批量差集：main 依次减去 cutters 中的每个形体"""
        result = main
        for c in cutters:
            result = BRepAlgoAPI_Cut(result, c).Shape()
        return result
