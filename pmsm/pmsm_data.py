"""
PMSM 电机组件数据类
"""
from dataclasses import dataclass, field
from typing import Optional, List, Tuple


# ======================================================================
# 1. 定子铁芯
# ======================================================================

@dataclass
class StatorCore:
    """定子铁芯参数"""
    outerDiameter_: float = 0.0            # 外径 [mm]
    innerDiameter_: float = 0.0            # 内径 [mm]
    length_: float = 0.0                   # 铁芯长度 [mm]
    slotCount_: int = 0                    # 槽数
    slotType_: str = "parallel"            # 槽型: parallel / tapered / round
    slotDepth_: float = 0.0                # 槽深 [mm]
    slotWidth_: float = 0.0                # 槽宽 [mm] (平行槽)
    slotTopWidth_: float = 0.0             # 槽口宽 [mm]
    slotOpeningDepth_: float = 0.0          # 槽开口深度 [mm]
    slotShoulderAngle_: float = 0.0         # 槽口肩角 [deg]
    material_: str = "DW310_35"            # 硅钢片牌号
    stackingFactor_: float = 0.95          # 叠压系数


# ======================================================================
# 2. 转子铁芯
# ======================================================================

@dataclass
class RotorCore:
    """转子铁芯参数"""
    outerDiameter_: float = 0.0            # 外径 [mm]
    innerDiameter_: float = 0.0            # 内径（轴孔）[mm]
    length_: float = 0.0                   # 铁芯长度 [mm]
    poleCount_: int = 4                    # 极数
    magnetType_: str = "interior"          # 磁钢布置: surface / interior
    magnetSlotCount_: int = 4              # 每极磁钢槽数
    magnetSlotWidth_: float = 0.0          # 磁钢槽宽 [mm]
    magnetSlotHeight_: float = 0.0         # 磁钢槽高 [mm]
    bridgeWidth_: float = 0.0              # 隔磁桥宽 [mm]
    ribWidth_: float = 0.0                 # 肋宽 [mm]
    material_: str = "DW310_35"            # 硅钢片牌号
    stackingFactor_: float = 0.95          # 叠压系数


# ======================================================================
# 3. 分布式绕组
# ======================================================================

@dataclass
class DistributedWinding:
    """分布式绕组参数"""
    phaseCount_: int = 3                   # 相数
    polePairs_: int = 2                    # 极对数
    slotsPerPolePerPhase_: int = 2         # 每极每相槽数
    coilPitch_: int = 5                    # 线圈节距（槽数）
    parallelBranches_: int = 1             # 并联支路数
    conductorsPerSlot_: int = 0            # 每槽导体数
    wireDiameter_: float = 0.0             # 线径 [mm]
    strandsInHand_: int = 1                # 并绕根数
    windingLayers_: int = 2                # 绕组层数
    windingType_: str = "I-pin"       # 绕组形式:   I-pin / Hair-pin / X-pin / S-winding
    connectionType_: str = "star"          # 接法: star / delta
    frontEndExtension_: float = 0.0         # 前端（输出端）绕组伸出量 [mm]
    rearEndExtension_: float = 0.0          # 后端绕组伸出量 [mm]
    insulationThickness_: float = 0.0      # 绝缘厚度 [mm]
    slotFillFactor_: float = 0.0           # 槽满率 (计算值)



# ======================================================================
# 4. 转子磁钢
# ======================================================================

@dataclass
class RotorMagnet:
    """转子磁钢参数"""
    magnetArrangement_: str = "interior_v" # 布置形式: surface / interior_v / interior_bar
    material_: str = "N38SH"               # 磁钢牌号
    remanence_: float = 0.0                # 剩磁 Br [T]
    coercivity_: float = 0.0               # 矫顽力 Hc [kA/m]
    width_: float = 0.0                    # 宽度 [mm]
    thickness_: float = 0.0                # 厚度（充磁方向）[mm]
    length_: float = 0.0                   # 轴向长度 [mm]
    poleCount_: int = 4                    # 极数
    segmentsPerPole_: int = 1              # 每极分段数
    magnetizationAngle_: float = 0.0       # 充磁方向角 [deg]（内置式）
    maxTemp_: float = 150.0                # 最高工作温度 [°C]
    tempCoeffBr_: float = -0.12            # 剩磁温度系数 [%/°C]


# ======================================================================
# 5. 转子隔磁板
# ======================================================================

@dataclass
class RotorMagneticBarrier:
    """转子隔磁板参数"""
    innerDiameter_: float = 0.0            # 内径 [mm]
    outerDiameter_: float = 0.0            # 外径 [mm]
    thickness_: float = 0.0                # 厚度 [mm]
    bridgeWidth_: float = 0.0              # 隔磁桥最小宽度 [mm]
    material_: str = "stainless_steel"     # 材料
    count_: int = 2                        # 数量（单转子一般 2 块，前后各一）


# ======================================================================
# 6. 转轴
# ======================================================================

@dataclass
class Shaft:
    """转轴参数"""
    totalLength_: float = 0.0              # 总长 [mm]
    rotorSeatDiameter_: float = 0.0        # 转子安装段轴径 [mm]
    rotorSeatLength_: float = 0.0          # 转子安装段长度 [mm]
    frontDiameter_: float = 0.0            # 前端（输出端）轴径 [mm]
    frontLength_: float = 0.0              # 前端长度 [mm]
    rearDiameter_: float = 0.0             # 后端（非输出端）轴径 [mm]
    rearLength_: float = 0.0               # 后端长度 [mm]
    keywayWidth_: float = 0.0              # 键槽宽 [mm]
    keywayDepth_: float = 0.0              # 键槽深 [mm]
    keywayLength_: float = 0.0             # 键槽长 [mm]
    material_: str = "40Cr"                # 材料


# ======================================================================
# 7. 轴承（前后）
# ======================================================================

@dataclass
class Bearing:
    """单个轴承参数"""
    model_: str = ""                       # 轴承型号 (e.g. "6204")
    innerDiameter_: float = 0.0            # 内径 [mm]
    outerDiameter_: float = 0.0            # 外径 [mm]
    width_: float = 0.0                    # 宽度 [mm]
    dynamicLoadRating_: float = 0.0        # 额定动载荷 [kN]
    staticLoadRating_: float = 0.0         # 额定静载荷 [kN]
    maxSpeed_: float = 0.0                 # 极限转速 [rpm]


@dataclass
class BearingSet:
    """前后轴承组"""
    front_: Bearing = field(default_factory=Bearing)   # 前端（输出端）轴承
    rear_: Bearing = field(default_factory=Bearing)    # 后端轴承


# ======================================================================
# 8. 机壳
# ======================================================================

@dataclass
class Housing:
    """机壳参数"""
    innerDiameter_: float = 0.0            # 内径（与定子配合）[mm]
    outerDiameter_: float = 0.0            # 外径 [mm]
    length_: float = 0.0                   # 长度 [mm]
    frontEndCapThickness_: float = 0.0     # 前端盖厚度 [mm]
    rearEndCapThickness_: float = 0.0      # 后端盖厚度 [mm]
    frontBearingSeatDiameter_: float = 0.0 # 前端轴承室孔径 [mm]
    rearBearingSeatDiameter_: float = 0.0  # 后端轴承室孔径 [mm]
    coolingType_: str = "natural"          # 冷却方式: natural / water / fan
    mountingType_: str = "B3"              # 安装方式: B3 / B5 / B35
    material_: str = "aluminum"            # 材料: aluminum / cast_iron
    finHeight_: float = 0.0                # 散热筋高度 [mm]
    finPitch_: float = 0.0                 # 散热筋间距 [mm]


# ======================================================================
# 电机总体参数聚合
# ======================================================================

@dataclass
class PmsmMotor:
    """PMSM 电机总参数"""
    name_: str = "PMSM"                    # 电机名称
    ratedPower_: float = 0.0               # 额定功率 [kW]
    ratedSpeed_: float = 0.0               # 额定转速 [rpm]
    ratedTorque_: float = 0.0              # 额定转矩 [Nm]
    ratedVoltage_: float = 0.0             # 额定电压 [V] (DC bus)
    ratedCurrent_: float = 0.0             # 额定电流 [A]
    efficiency_: float = 0.0               # 效率 [%]
    stator_: StatorCore = field(default_factory=StatorCore)
    rotor_: RotorCore = field(default_factory=RotorCore)
    winding_: DistributedWinding = field(default_factory=DistributedWinding)
    magnet_: RotorMagnet = field(default_factory=RotorMagnet)
    magneticBarrier_: RotorMagneticBarrier = field(default_factory=RotorMagneticBarrier)
    shaft_: Shaft = field(default_factory=Shaft)
    bearings_: BearingSet = field(default_factory=BearingSet)
    housing_: Housing = field(default_factory=Housing)
