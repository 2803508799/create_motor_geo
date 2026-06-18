"""
VTK 显示工具：统一的几何体可视化接口
"""
from typing import Optional, List, Tuple, Union

from OCP.TopoDS import TopoDS, TopoDS_Shape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
from OCP.TopLoc import TopLoc_Location
from OCP.BRep import BRep_Tool


DEFAULT_DEFLECTION = 1.0
DEFAULT_WINDOW_SIZE = (800, 600)
DEFAULT_WINDOW_TITLE = "Geometry Viewer"
DEFAULT_BG_COLOR = (0.2, 0.2, 0.2)
DEFAULT_SHAPE_COLOR = (0.7, 0.7, 0.7)


def topodsToVtk(shape: TopoDS_Shape, deflection: float = DEFAULT_DEFLECTION):
    """将任意 TopoDS_Shape 转为 vtkPolyData"""
    from vtkmodules.vtkCommonDataModel import vtkPolyData
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray

    mesh = BRepMesh_IncrementalMesh(shape, deflection)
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

    pd = vtkPolyData()
    pd.SetPoints(vtk_pts)
    pd.SetPolys(vtk_cells)
    return pd


def displayShape(shape: TopoDS_Shape,
                 color: Tuple[float, float, float] = DEFAULT_SHAPE_COLOR,
                 window_size: Tuple[int, int] = DEFAULT_WINDOW_SIZE,
                 window_title: str = DEFAULT_WINDOW_TITLE,
                 bg_color: Tuple[float, float, float] = DEFAULT_BG_COLOR,
                 show_edges: bool = True):
    """使用 VTK 渲染 TopoDS_Shape"""
    from vtkmodules.vtkInteractionStyle import vtkInteractorStyleTrackballCamera
    from vtkmodules.vtkRenderingCore import (
        vtkPolyDataMapper,
        vtkActor,
        vtkRenderer,
        vtkRenderWindow,
        vtkRenderWindowInteractor,
    )

    polydata = topodsToVtk(shape)

    mapper = vtkPolyDataMapper()
    mapper.SetInputData(polydata)
    mapper.ScalarVisibilityOff()

    actor = vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*color)
    if show_edges:
        actor.GetProperty().EdgeVisibilityOn()
        actor.GetProperty().SetEdgeColor(0.1, 0.1, 0.1)
        actor.GetProperty().SetLineWidth(1.0)

    renderer = vtkRenderer()
    renderer.SetBackground(*bg_color)
    renderer.AddActor(actor)

    ren_win = vtkRenderWindow()
    ren_win.SetSize(*window_size)
    ren_win.SetWindowName(window_title)
    ren_win.AddRenderer(renderer)

    iren = vtkRenderWindowInteractor()
    iren.SetRenderWindow(ren_win)
    iren.SetInteractorStyle(vtkInteractorStyleTrackballCamera())

    renderer.ResetCamera()
    ren_win.Render()
    iren.Start()


def displayMulti(shapes_color: List[Tuple[TopoDS_Shape, Tuple[float, float, float]]],
                 window_size: Tuple[int, int] = DEFAULT_WINDOW_SIZE,
                 window_title: str = DEFAULT_WINDOW_TITLE,
                 bg_color: Tuple[float, float, float] = DEFAULT_BG_COLOR):
    """同时显示多个几何体"""
    from vtkmodules.vtkInteractionStyle import vtkInteractorStyleTrackballCamera
    from vtkmodules.vtkRenderingCore import (
        vtkPolyDataMapper,
        vtkActor,
        vtkRenderer,
        vtkRenderWindow,
        vtkRenderWindowInteractor,
    )

    renderer = vtkRenderer()
    renderer.SetBackground(*bg_color)

    for shape, color in shapes_color:
        polydata = topodsToVtk(shape)
        mapper = vtkPolyDataMapper()
        mapper.SetInputData(polydata)
        mapper.ScalarVisibilityOff()
        actor = vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*color)
        actor.GetProperty().EdgeVisibilityOn()
        actor.GetProperty().SetEdgeColor(0.05, 0.05, 0.05)
        renderer.AddActor(actor)

    ren_win = vtkRenderWindow()
    ren_win.SetSize(*window_size)
    ren_win.SetWindowName(window_title)
    ren_win.AddRenderer(renderer)

    iren = vtkRenderWindowInteractor()
    iren.SetRenderWindow(ren_win)
    iren.SetInteractorStyle(vtkInteractorStyleTrackballCamera())

    renderer.ResetCamera()
    ren_win.Render()
    iren.Start()
