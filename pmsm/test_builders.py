"""
PMSM 几何建模测试脚本
"""
import math
import sys
import os

# 确保项目根在 sys.path（支持直接运行或模块运行）
_project_root_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root_ not in sys.path:
    sys.path.insert(0, _project_root_)

from pmsm.pmsm_data import (
    StatorCore, RotorCore, DistributedWinding, RotorMagnet,
    RotorMagneticBarrier, Shaft, Bearing, BearingSet, Housing, PmsmMotor,
)
from pmsm.create_pmsm_geo import (
    StatorCoreBuilder, RotorCoreBuilder, DistributedWindingBuilder,
    RotorMagnetBuilder, RotorMagneticBarrierBuilder, ShaftBuilder,
    BearingBuilder, HousingBuilder, buildPmsmMotor,
)


# ======================================================================
# 构建测试数据
# ======================================================================

def makeTestMotor() -> PmsmMotor:
    """创建一台 4 极 24 槽 PMSM 测试数据"""
    motor = PmsmMotor()
    motor.name_ = "TestPMSM_4P24S"
    motor.ratedPower_ = 30.0
    motor.ratedSpeed_ = 3000.0
    motor.ratedTorque_ = 95.5
    motor.ratedVoltage_ = 312.0
    motor.ratedCurrent_ = 70.0
    motor.efficiency_ = 93.5

    # --- 定子 ---
    motor.stator_ = StatorCore(
        outerDiameter_=200.0,
        innerDiameter_=130.0,
        length_=120.0,
        slotCount_=24,
        slotType_="parallel",
        slotDepth_=20.0,
        slotWidth_=8.0,
        slotTopWidth_=4.0,
        slotOpeningDepth_=1.5,
        slotShoulderAngle_=15.0,
        material_="DW310_35",
        stackingFactor_=0.95,
    )

    # --- 转子 ---
    motor.rotor_ = RotorCore(
        outerDiameter_=128.0,
        innerDiameter_=40.0,
        length_=120.0,
        poleCount_=4,
        magnetType_="interior",
        magnetSlotCount_=2,
        magnetSlotWidth_=30.0,
        magnetSlotHeight_=5.0,
        bridgeWidth_=2.0,
        ribWidth_=3.0,
        material_="DW310_35",
        stackingFactor_=0.95,
    )

    # --- 绕组 ---
    motor.winding_ = DistributedWinding(
        phaseCount_=3,
        polePairs_=2,
        slotsPerPolePerPhase_=2,
        coilPitch_=5,
        parallelBranches_=1,
        conductorsPerSlot_=20,
        wireDiameter_=0.8,
        strandsInHand_=2,
        windingLayers_=2,
        windingType_="I-pin",
        connectionType_="star",
        frontEndExtension_=25.0,
        rearEndExtension_=25.0,
        insulationThickness_=0.3,
    )

    # --- 磁钢 ---
    motor.magnet_ = RotorMagnet(
        magnetArrangement_="interior_v",
        material_="N38SH",
        remanence_=1.23,
        coercivity_=890.0,
        width_=28.0,
        thickness_=5.0,
        length_=120.0,
        poleCount_=4,
        segmentsPerPole_=1,
        magnetizationAngle_=0.0,
    )

    # --- 隔磁板 ---
    motor.magneticBarrier_ = RotorMagneticBarrier(
        innerDiameter_=40.0,
        outerDiameter_=128.0,
        thickness_=2.0,
        bridgeWidth_=2.0,
    )

    # --- 转轴 ---
    motor.shaft_ = Shaft(
        totalLength_=260.0,
        rotorSeatDiameter_=40.0,
        rotorSeatLength_=120.0,
        frontDiameter_=30.0,
        frontLength_=70.0,
        rearDiameter_=28.0,
        rearLength_=70.0,
        keywayWidth_=8.0,
        keywayDepth_=4.0,
        keywayLength_=50.0,
        material_="40Cr",
    )

    # --- 轴承 ---
    motor.bearings_ = BearingSet(
        front_=Bearing(
            model_="6206", innerDiameter_=30.0, outerDiameter_=62.0,
            width_=16.0, dynamicLoadRating_=19.5, staticLoadRating_=11.3,
            maxSpeed_=10000.0,
        ),
        rear_=Bearing(
            model_="6205", innerDiameter_=28.0, outerDiameter_=52.0,
            width_=15.0, dynamicLoadRating_=14.0, staticLoadRating_=7.9,
            maxSpeed_=12000.0,
        ),
    )

    # --- 机壳 ---
    motor.housing_ = Housing(
        innerDiameter_=200.0,
        outerDiameter_=230.0,
        length_=180.0,
        frontEndCapThickness_=15.0,
        rearEndCapThickness_=15.0,
        frontBearingSeatDiameter_=62.0,
        rearBearingSeatDiameter_=52.0,
        coolingType_="water",
        mountingType_="B3",
        material_="aluminum",
        finHeight_=12.0,
        finPitch_=18.0,
    )

    return motor


# ======================================================================
# 测试用例
# ======================================================================
def testDisplay():
    """显示电机装配（需要 VTK GUI 支持，手动关闭窗口后继续）"""
    motor = makeTestMotor()
    components = buildPmsmMotor(motor)

    from create_geometric.display import displayMulti

    shapes_color = [
        (components["statorCore"], (0.5, 0.5, 0.6)),
        # (components["rotorCore"], (0.5, 0.5, 0.5)),
        # (components["winding"], (0.8, 0.5, 0.2)),
        # (components["shaft"], (0.6, 0.6, 0.4)),
        # (components["housing"], (0.4, 0.6, 0.7)),
    ]

    print("Displaying assembly... (close VTK window to continue)")
    displayMulti(shapes_color, window_title="PMSM Assembly")


# ======================================================================
# 入口
# ======================================================================

if __name__ == "__main__":
    testDisplay()
