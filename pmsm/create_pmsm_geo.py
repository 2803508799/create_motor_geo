"""
PMSM 各部件几何建模

每个部件为一个独立 Builder 类，流程：1.建立草图 → 2.通过草图建立体 → 3.体修改
统一坐标系：Z 轴为旋转轴，原点位于电机轴向中心
"""
import math
from typing import List, Tuple, Optional

from create_geometric.sketch import Sketch
from create_geometric.extrude import Extrude
from create_geometric.sweep import Sweep, SweepPath
from create_geometric.space_curve import SpaceCurve
from modify_geometric.boolean_op import BooleanOp
from modify_geometric.transform import Transform
from modify_geometric.array_op import ArrayOp

from .pmsm_data import (
    StatorCore, RotorCore, DistributedWinding, RotorMagnet,
    RotorMagneticBarrier, Shaft, Bearing, Housing,
)


# ======================================================================
# 1. 定子铁芯
# ======================================================================

class StatorCoreBuilder:
    """定子铁芯几何建模"""

    def __init__(self, data: StatorCore):
        self._data_ = data

    # ----- 1. 建立草图 --------------------------------------------------
    def buildSketch(self):
        """构建轭部环形截面 + 单槽截面"""
        data = self._data_
        outer_r = data.outerDiameter_ / 2.0
        inner_r = data.innerDiameter_ / 2.0

        # 轭部环形面
        ring = Sketch("stator_ring")
        ring_face = ring.addRing((0, 0, 0), outer_r, inner_r)

        # 单槽截面（位于 +X 方向，平行槽或带肩角槽）
        slot = Sketch("stator_slot")
        slot_hw = data.slotWidth_ / 2.0
        slot_top_hw = data.slotTopWidth_ / 2.0
        slot_bottom_r = inner_r + data.slotDepth_

        if data.slotShoulderAngle_ > 0 and data.slotOpeningDepth_ > 0:
            opening_r = inner_r + data.slotOpeningDepth_
            slot.addFromPoints([
                (-slot_top_hw, inner_r, 0),
                (-slot_hw, opening_r, 0),
                (-slot_hw, slot_bottom_r, 0),
                (slot_hw, slot_bottom_r, 0),
                (slot_hw, opening_r, 0),
                (slot_top_hw, inner_r, 0),
            ])
        else:
            slot.addFromPoints([
                (-slot_hw, inner_r, 0),
                (-slot_hw, slot_bottom_r, 0),
                (slot_hw, slot_bottom_r, 0),
                (slot_hw, inner_r, 0),
            ])
        slot_face = slot.buildFace()

        return ring_face, slot_face

    # ----- 2. 通过草图建立体 --------------------------------------------
    def buildSolid(self, ring_face, slot_face):
        """拉伸轭部环形面和槽截面"""
        data = self._data_
        half_len = data.length_ / 2.0

        ext = Extrude(ring_face)
        ring_body = ext.prism((0, 0, -half_len))
        ring_body = BooleanOp.fuse(ring_body,
                                   Extrude(ring_face).prism((0, 0, half_len)))

        # 槽拉伸体（全长，后续移动到中心位置）
        ext_slot = Extrude(slot_face)
        slot_cutter = ext_slot.prism((0, 0, data.length_))
        slot_cutter = Transform.translate(slot_cutter, (0, 0, -half_len))

        return ring_body, slot_cutter

    # ----- 3. 体修改 ----------------------------------------------------
    def modifySolid(self, ring_body, slot_cutter) -> "TopoDS_Shape":
        """3.阵列单槽截面 → 4.定子外形圆环面减去阵列结果"""
        arrayed_slots = ArrayOp.circularArray(slot_cutter, self._data_.slotCount_)
        return BooleanOp.cut(ring_body, arrayed_slots)

    # ----- 完整流程 ------------------------------------------------------
    def build(self):
        ring_face, slot_face = self.buildSketch()
        ring_body, slot_cutter = self.buildSolid(ring_face, slot_face)
        return self.modifySolid(ring_body, slot_cutter)


# ======================================================================
# 2. 转子铁芯
# ======================================================================

class RotorCoreBuilder:
    """转子铁芯几何建模"""

    def __init__(self, data: RotorCore):
        self._data_ = data

    def buildSketch(self):
        data = self._data_
        outer_r = data.outerDiameter_ / 2.0
        inner_r = data.innerDiameter_ / 2.0

        ring = Sketch("rotor_ring")
        ring_face = ring.addRing((0, 0, 0), outer_r, inner_r)

        magnet_slot_face = None
        if data.magnetType_ == "interior" and data.magnetSlotWidth_ > 0:
            sw = data.magnetSlotWidth_
            sh = data.magnetSlotHeight_
            slot_center_r = outer_r - data.bridgeWidth_ - sh / 2.0
            slot = Sketch("magnet_slot")
            slot.addFromPoints([
                (slot_center_r - sh / 2, -sw / 2, 0),
                (slot_center_r + sh / 2, -sw / 2, 0),
                (slot_center_r + sh / 2, sw / 2, 0),
                (slot_center_r - sh / 2, sw / 2, 0),
            ])
            magnet_slot_face = slot.buildFace()

        return ring_face, magnet_slot_face

    def buildSolid(self, ring_face, magnet_slot_face):
        data = self._data_
        half_len = data.length_ / 2.0

        ext = Extrude(ring_face)
        body = ext.prism((0, 0, -half_len))
        body = BooleanOp.fuse(body, Extrude(ring_face).prism((0, 0, half_len)))

        cutter = None
        if magnet_slot_face is not None:
            ext_c = Extrude(magnet_slot_face)
            cutter = ext_c.prism((0, 0, data.length_))
            cutter = Transform.translate(cutter, (0, 0, -half_len))

        return body, cutter

    def modifySolid(self, body, cutter) -> "TopoDS_Shape":
        """3.阵列磁钢槽截面 → 4.转子圆环减去阵列结果"""
        if cutter is not None:
            slot_count = self._data_.poleCount_ * self._data_.magnetSlotCount_
            arrayed_cutters = ArrayOp.circularArray(cutter, slot_count)
            body = BooleanOp.cut(body, arrayed_cutters)
        return body

    def build(self):
        ring_face, mag_slot = self.buildSketch()
        body, cutter = self.buildSolid(ring_face, mag_slot)
        return self.modifySolid(body, cutter)


# ======================================================================
# 3. 分布式绕组
# ======================================================================

class DistributedWindingBuilder:
    """分布式绕组几何建模（简化线圈模型）"""

    def __init__(self, data: DistributedWinding, stator_data: StatorCore):
        self._data_ = data
        self._stator_data_ = stator_data

    def buildSketch(self):
        """线圈截面（矩形近似）"""
        sdata = self._stator_data_
        coil_w = sdata.slotWidth_ * 0.4
        coil_h = sdata.slotDepth_ * 0.45
        sk = Sketch("coil_profile")
        sk.addFromPoints([
            (-coil_w / 2, -coil_h / 2, 0),
            (-coil_w / 2, coil_h / 2, 0),
            (coil_w / 2, coil_h / 2, 0),
            (coil_w / 2, -coil_h / 2, 0),
        ])
        return sk.buildFace()

    def buildSolid(self, coil_profile):
        """沿线圈路径扫掠"""
        data = self._data_
        sdata = self._stator_data_
        inner_r = sdata.innerDiameter_ / 2.0
        slot_count = sdata.slotCount_
        pitch_angle = 2 * math.pi / slot_count
        half_core = sdata.length_ / 2.0
        slot_mid_r = inner_r + sdata.slotDepth_ / 2.0

        coils_per_group = data.slotsPerPolePerPhase_
        total_coils = data.polePairs_ * 2

        all_coils = None
        for coil_idx in range(total_coils):
            slot_a = coil_idx * coils_per_group
            slot_b = (slot_a + data.coilPitch_) % slot_count
            angle_a = slot_a * pitch_angle
            angle_b = slot_b * pitch_angle
            end_r = slot_mid_r + data.frontEndExtension_ * 0.3

            # 线圈路径关键点
            path_pts = [
                (slot_mid_r * math.cos(angle_a), slot_mid_r * math.sin(angle_a), -half_core),
                (end_r * math.cos(angle_a), end_r * math.sin(angle_a), -half_core - data.rearEndExtension_),
                (end_r * math.cos(angle_a), end_r * math.sin(angle_a), half_core + data.frontEndExtension_),
                (end_r * math.cos(angle_b), end_r * math.sin(angle_b), half_core + data.frontEndExtension_),
                (slot_mid_r * math.cos(angle_b), slot_mid_r * math.sin(angle_b), half_core),
                (slot_mid_r * math.cos(angle_b), slot_mid_r * math.sin(angle_b), -half_core),
                (end_r * math.cos(angle_b), end_r * math.sin(angle_b), -half_core - data.rearEndExtension_),
                (end_r * math.cos(angle_a), end_r * math.sin(angle_a), -half_core - data.rearEndExtension_),
            ]

            spine = SweepPath()
            spine.fromPoints(path_pts)
            spine_wire = spine.buildWire()

            sw = Sweep(coil_profile)
            coil_body = sw.pipe(spine_wire)

            all_coils = coil_body if all_coils is None else BooleanOp.fuse(all_coils, coil_body)

        return all_coils

    def modifySolid(self, solid) -> "TopoDS_Shape":
        return solid

    def build(self):
        profile = self.buildSketch()
        solid = self.buildSolid(profile)
        return self.modifySolid(solid)


# ======================================================================
# 4. 转子磁钢
# ======================================================================

class RotorMagnetBuilder:
    """转子磁钢几何建模"""

    def __init__(self, data: RotorMagnet, rotor_data: RotorCore):
        self._data_ = data
        self._rotor_data_ = rotor_data

    def buildSketch(self):
        """磁钢截面"""
        data = self._data_
        hw = data.width_ / 2.0
        ht = data.thickness_ / 2.0

        sk = Sketch("magnet")
        sk.addFromPoints([(-ht, -hw, 0), (ht, -hw, 0), (ht, hw, 0), (-ht, hw, 0)])
        return sk.buildFace()

    def buildSolid(self, mag_face):
        """拉伸 → 定位"""
        data = self._data_
        rotor = self._rotor_data_
        outer_r = rotor.outerDiameter_ / 2.0
        half_len = data.length_ / 2.0
        pole_angle = 2 * math.pi / data.poleCount_

        ext = Extrude(mag_face)
        mag_body = ext.prism((0, 0, -half_len))
        mag_body = BooleanOp.fuse(mag_body,
                                  Extrude(mag_face).prism((0, 0, half_len)))

        # 定位到第一极中心
        if data.magnetArrangement_ == "surface":
            # 表贴式：磁钢在转子外表面外侧
            center_r = outer_r + data.thickness_ / 2.0
            mag_body = Transform.translate(mag_body, (center_r, 0, 0))
        else:
            # 内置式：磁钢在转子内部磁钢槽中
            center_r = outer_r - rotor.bridgeWidth_ - data.thickness_ / 2.0
            mag_body = Transform.translate(mag_body, (center_r, 0, 0))

        mag_body = Transform.rotate(mag_body, math.degrees(pole_angle / 2))
        return mag_body

    def modifySolid(self, mag_body) -> "TopoDS_Shape":
        """圆周阵列到所有极"""
        return ArrayOp.circularArray(mag_body, self._data_.poleCount_)

    def build(self):
        face = self.buildSketch()
        solid = self.buildSolid(face)
        return self.modifySolid(solid)


# ======================================================================
# 5. 转子隔磁板
# ======================================================================

class RotorMagneticBarrierBuilder:
    """转子隔磁板几何建模"""

    def __init__(self, data: RotorMagneticBarrier):
        self._data_ = data

    def buildSketch(self):
        outer_r = self._data_.outerDiameter_ / 2.0
        inner_r = self._data_.innerDiameter_ / 2.0
        ring = Sketch("barrier")
        return ring.addRing((0, 0, 0), outer_r, inner_r)

    def buildSolid(self, ring_face):
        half_t = self._data_.thickness_ / 2.0
        ext = Extrude(ring_face)
        plate = ext.prism((0, 0, -half_t))
        return BooleanOp.fuse(plate, Extrude(ring_face).prism((0, 0, half_t)))

    def modifySolid(self, plate) -> "TopoDS_Shape":
        if self._data_.count_ > 1:
            plate2 = Transform.translate(plate,
                                         (0, 0, self._data_.thickness_ * 3))
            return BooleanOp.fuse(plate, plate2)
        return plate

    def build(self):
        face = self.buildSketch()
        solid = self.buildSolid(face)
        return self.modifySolid(solid)


# ======================================================================
# 6. 转轴
# ======================================================================

class ShaftBuilder:
    """转轴几何建模（阶梯轴，旋转成型）"""

    def __init__(self, data: Shaft):
        self._data_ = data

    def buildSketch(self) -> Sketch:
        """轴的半截面轮廓（XZ 平面 +X 侧）"""
        data = self._data_
        half_len = data.totalLength_ / 2.0

        rear_r = data.rearDiameter_ / 2.0
        seat_r = data.rotorSeatDiameter_ / 2.0
        front_r = data.frontDiameter_ / 2.0

        z0 = -half_len
        z1 = z0 + data.rearLength_
        z2 = z1 + data.rotorSeatLength_
        z3 = z2 + data.frontLength_

        sk = Sketch("shaft_profile")
        sk.addFromPoints([
            (0, 0, z0),
            (rear_r, 0, z0),
            (rear_r, 0, z1),
            (seat_r, 0, z1),
            (seat_r, 0, z2),
            (front_r, 0, z2),
            (front_r, 0, z3),
            (0, 0, z3),
        ])
        return sk

    def buildSolid(self, sk: Sketch) -> "TopoDS_Shape":
        """绕 Z 轴旋转"""
        face = sk.buildFace()
        ext = Extrude(face)
        return ext.revolve((0, 0, 0), (0, 0, 1), 360.0)

    def modifySolid(self, shaft_body) -> "TopoDS_Shape":
        """切键槽"""
        data = self._data_
        if data.keywayWidth_ <= 0 or data.keywayDepth_ <= 0:
            return shaft_body

        half_len = data.totalLength_ / 2.0
        front_r = data.frontDiameter_ / 2.0
        kw_hw = data.keywayWidth_ / 2.0
        kw_d = data.keywayDepth_
        kw_z = half_len - data.frontLength_ + data.keywayLength_ / 2.0

        # 键槽截面（在 +X 侧）
        kw_sk = Sketch("keyway")
        kw_sk.addFromPoints([
            (front_r - kw_d, -kw_hw, 0),
            (front_r, -kw_hw, 0),
            (front_r, kw_hw, 0),
            (front_r - kw_d, kw_hw, 0),
        ])
        kw_face = kw_sk.buildFace()

        ext = Extrude(kw_face)
        cutter = ext.prism((0, 0, data.keywayLength_))
        cutter = Transform.translate(cutter, (0, 0, kw_z - data.keywayLength_ / 2.0))

        return BooleanOp.cut(shaft_body, cutter)

    def build(self):
        sk = self.buildSketch()
        solid = self.buildSolid(sk)
        return self.modifySolid(solid)


# ======================================================================
# 7. 轴承
# ======================================================================

class BearingBuilder:
    """轴承几何建模（内外圈 + 简化为环形体）"""

    def __init__(self, data: Bearing):
        self._data_ = data

    def buildSketch(self):
        """轴承内外圈截面（XZ 平面）"""
        data = self._data_
        in_r = data.innerDiameter_ / 2.0
        out_r = data.outerDiameter_ / 2.0
        hw = data.width_ / 2.0
        mid_r = (in_r + out_r) / 2.0
        ball_r = (out_r - in_r) * 0.22

        # 外圈截面
        outer_sk = Sketch("outer_ring")
        outer_sk.addFromPoints([
            (out_r, 0, -hw),
            (out_r - ball_r * 1.5, 0, -hw),
            (out_r - ball_r * 1.5, 0, -hw * 0.4),
            (out_r - ball_r * 0.3, 0, 0),
            (out_r - ball_r * 1.5, 0, hw * 0.4),
            (out_r - ball_r * 1.5, 0, hw),
            (out_r, 0, hw),
        ])

        # 内圈截面
        inner_sk = Sketch("inner_ring")
        inner_sk.addFromPoints([
            (in_r, 0, -hw),
            (in_r + ball_r * 1.5, 0, -hw),
            (in_r + ball_r * 1.5, 0, -hw * 0.4),
            (in_r + ball_r * 0.3, 0, 0),
            (in_r + ball_r * 1.5, 0, hw * 0.4),
            (in_r + ball_r * 1.5, 0, hw),
            (in_r, 0, hw),
        ])

        return outer_sk, inner_sk, mid_r, ball_r

    def buildSolid(self, outer_sk, inner_sk, mid_r, ball_r):
        """旋转成型"""
        outer_face = outer_sk.buildFace()
        inner_face = inner_sk.buildFace()

        outer_ring = Extrude(outer_face).revolve((0, 0, 0), (0, 0, 1), 360.0)
        inner_ring = Extrude(inner_face).revolve((0, 0, 0), (0, 0, 1), 360.0)

        # 钢球（用球体近似，置于中心位置一个，后续阵列）
        ball_face = None
        # 简化：在 mid_r 处放置一个球体
        from create_geometric.surface import Surface
        ball_body = Surface("ball").fromSphere(ball_r, (mid_r, 0, 0))

        return outer_ring, inner_ring, ball_body

    def modifySolid(self, outer_ring, inner_ring, ball_body) -> "TopoDS_Shape":
        """融合 + 阵列钢球"""
        data = self._data_
        mid_r = (data.innerDiameter_ / 2.0 + data.outerDiameter_ / 2.0) / 2.0
        ball_r = (data.outerDiameter_ / 2.0 - data.innerDiameter_ / 2.0) * 0.22
        ball_count = max(8, int(2 * math.pi * mid_r / (ball_r * 3)))

        balls = ArrayOp.circularArray(ball_body, ball_count)

        body = BooleanOp.fuse(outer_ring, inner_ring)
        return BooleanOp.fuse(body, balls)

    def build(self):
        outer_sk, inner_sk, mid_r, ball_r = self.buildSketch()
        outer_ring, inner_ring, ball_body = self.buildSolid(outer_sk, inner_sk, mid_r, ball_r)
        return self.modifySolid(outer_ring, inner_ring, ball_body)


# ======================================================================
# 8. 机壳
# ======================================================================

class HousingBuilder:
    """机壳几何建模（含端盖 + 散热筋）"""

    def __init__(self, data: Housing):
        self._data_ = data

    def buildSketch(self):
        """机壳截面（XZ 平面 +X 侧）"""
        data = self._data_
        in_r = data.innerDiameter_ / 2.0
        out_r = data.outerDiameter_ / 2.0
        hl = data.length_ / 2.0
        fbr = data.frontBearingSeatDiameter_ / 2.0
        rbr = data.rearBearingSeatDiameter_ / 2.0
        fc = data.frontEndCapThickness_
        rc = data.rearEndCapThickness_

        sk = Sketch("housing_profile")
        sk.addFromPoints([
            (0, 0, -hl - rc),
            (rbr, 0, -hl - rc),
            (rbr, 0, -hl),
            (in_r, 0, -hl),
            (out_r, 0, -hl),
            (out_r, 0, hl),
            (in_r, 0, hl),
            (fbr, 0, hl),
            (fbr, 0, hl + fc),
            (0, 0, hl + fc),
        ])
        return sk

    def buildSolid(self, sk):
        """旋转成型"""
        face = sk.buildFace()
        return Extrude(face).revolve((0, 0, 0), (0, 0, 1), 360.0)

    def modifySolid(self, housing_body) -> "TopoDS_Shape":
        """添加散热筋"""
        data = self._data_
        if data.finHeight_ <= 0 or data.finPitch_ <= 0:
            return housing_body

        out_r = data.outerDiameter_ / 2.0
        hl = data.length_ / 2.0
        fin_count = max(4, int(2 * math.pi * out_r / data.finPitch_))
        fin_w = data.finPitch_ * 0.4

        fin_sk = Sketch("fin")
        fin_sk.addFromPoints([
            (out_r, -fin_w / 2, -hl),
            (out_r, fin_w / 2, -hl),
            (out_r + data.finHeight_, fin_w / 2, -hl),
            (out_r + data.finHeight_, -fin_w / 2, -hl),
        ])
        fin_face = fin_sk.buildFace()
        fin_body = Extrude(fin_face).prism((0, 0, data.length_))

        all_fins = ArrayOp.circularArray(fin_body, fin_count)
        return BooleanOp.fuse(housing_body, all_fins)

    def build(self):
        sk = self.buildSketch()
        solid = self.buildSolid(sk)
        return self.modifySolid(solid)


# ======================================================================
# 电机总体装配
# ======================================================================

def buildPmsmMotor(data):
    """
    在统一坐标系下建立全部电机部件几何模型

    Returns
    -------
    dict[str, TopoDS_Shape]  各部件名称到几何体的映射
    """
    components = {}

    components["statorCore"] = StatorCoreBuilder(data.stator_).build()
    components["rotorCore"] = RotorCoreBuilder(data.rotor_).build()
    components["winding"] = DistributedWindingBuilder(
        data.winding_, data.stator_).build()
    components["rotorMagnet"] = RotorMagnetBuilder(
        data.magnet_, data.rotor_).build()
    components["magneticBarrier"] = RotorMagneticBarrierBuilder(
        data.magneticBarrier_).build()
    components["shaft"] = ShaftBuilder(data.shaft_).build()

    bset = data.bearings_
    components["bearingFront"] = BearingBuilder(bset.front_).build()
    components["bearingRear"] = BearingBuilder(bset.rear_).build()

    components["housing"] = HousingBuilder(data.housing_).build()

    return components
