from django.core.exceptions import ValidationError


class CommerceError(ValidationError):
    pass


class InvalidQuantityError(CommerceError):
    pass


class InvalidPriceError(CommerceError):
    pass


class InvalidDiscountError(CommerceError):
    pass


class InvalidSaleStatusError(CommerceError):
    pass


class InvalidPaymentError(CommerceError):
    pass


class InvalidReservationError(CommerceError):
    pass


class InvalidOrderStatusError(CommerceError):
    pass


class InvalidRefundError(CommerceError):
    pass


def require(condition, message):

    if not condition:

        raise CommerceError(message)