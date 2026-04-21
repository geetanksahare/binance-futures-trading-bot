import pytest
from bot.validators import (
    ValidationError, 
    validate_side, 
    validate_price, 
    validate_quantity
)

def test_validate_side_valid():
    """Test that valid sides are formatted and accepted."""
    assert validate_side("buy") == "BUY"
    assert validate_side(" SELL ") == "SELL"

def test_validate_side_invalid():
    """Test that invalid sides raise a ValidationError."""
    with pytest.raises(ValidationError):
        validate_side("HOLD")

def test_validate_price_market_order():
    """Test that market orders ignore the price field."""
    # Market orders should return None, even if a price is passed
    assert validate_price(None, "MARKET") is None
    assert validate_price(50000, "MARKET") is None

def test_validate_price_limit_order():
    """Test that limit orders enforce strict price rules."""
    # Valid limit price
    assert validate_price(72000, "LIMIT") == 72000.0
    assert validate_price("72000.50", "LIMIT") == 72000.5
    
    # Missing price
    with pytest.raises(ValidationError):
        validate_price(None, "LIMIT")
        
    # Negative or zero price
    with pytest.raises(ValidationError):
        validate_price(-100, "LIMIT")
    with pytest.raises(ValidationError):
        validate_price(0, "LIMIT")

def test_validate_quantity_invalid():
    """Test that non-numeric or zero quantities fail."""
    with pytest.raises(ValidationError):
        validate_quantity("not_a_number")
    with pytest.raises(ValidationError):
        validate_quantity(-0.5)