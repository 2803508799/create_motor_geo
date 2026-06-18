"""
pmsm — PMSM 电机设计与几何建模
"""
from .pmsm_data import (
    StatorCore,
    RotorCore,
    DistributedWinding,
    RotorMagnet,
    RotorMagneticBarrier,
    Shaft,
    Bearing,
    BearingSet,
    Housing,
    PmsmMotor,
)
from .create_pmsm_geo import (
    StatorCoreBuilder,
    RotorCoreBuilder,
    DistributedWindingBuilder,
    RotorMagnetBuilder,
    RotorMagneticBarrierBuilder,
    ShaftBuilder,
    BearingBuilder,
    HousingBuilder,
    buildPmsmMotor,
)
