class ProductionError(Exception):
    pass


class InvalidMaterialQuantityError(ProductionError):
    pass


class InsufficientMaterialError(ProductionError):
    pass


class InvalidMaterialCostError(ProductionError):
    pass


class InvalidBillOfMaterialsError(ProductionError):
    pass


class InvalidProductionQuantityError(ProductionError):
    pass


class InvalidProductionStatusError(ProductionError):
    pass


class ProductionAlreadyCompletedError(ProductionError):
    pass


class InactiveMaterialError(ProductionError):
    pass