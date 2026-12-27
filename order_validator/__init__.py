"""Order Validator — validate e-commerce orders before fulfilment."""

from .validator import Issue, ValidationResult, validate_order, validate_orders

__all__ = ["Issue", "ValidationResult", "validate_order", "validate_orders"]
__version__ = "0.1.0"
