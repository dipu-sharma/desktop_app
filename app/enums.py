from enum import Enum

class BusinessType(Enum):
    PHARMA = "Pharma"
    GROCERY = "Grocery Store"
    CLOTHES = "Clothes"
    RESTAURANT = "Restaurant"
    BAKERY = "Bakery Store"
    RETAIL_SHOP = "Retail Shop"

class SubBusinessType(Enum):
    RETAIL = "Retail"
    WHOLESALE = "Wholesale"
    DISTRIBUTOR = "Distributor"
    MANUFACTURER = "Manufacturer"

class UserRole(Enum):
    ADMIN = "admin"
    PHARMACIST = "pharmacist"
    CASHIER = "cashier"

class PaymentMethod(Enum):
    CASH = "cash"
    UPI = "upi"
    CARD = "card"
    SPLIT = "split"
