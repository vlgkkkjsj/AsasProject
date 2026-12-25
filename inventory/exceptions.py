class InventoryError(Exception):
    pass

class InvalidQuantityError(InventoryError):
    pass

class InsufficientStockError(InventoryError):
    pass

class InsufficientReservationError(InventoryError):
    pass

class InvalidStockAdjustmentError(InventoryError):
    pass