import pandas as pd
from datetime import datetime
from decimal import Decimal


def parse_date(date_value):
    """Parse date from various formats"""
    if pd.isna(date_value):
        return None

    if isinstance(date_value, datetime):
        return date_value.date()

    if isinstance(date_value, str):
        try:
            return datetime.strptime(date_value, '%Y-%m-%d').date()
        except ValueError:
            try:
                return datetime.strptime(date_value, '%d-%m-%Y').date()
            except ValueError:
                return None

    return None


def parse_decimal(value, default=0):
    """Parse decimal value safely"""
    if pd.isna(value):
        return Decimal(str(default))

    try:
        return Decimal(str(value))
    except:
        return Decimal(str(default))


def parse_int(value, default=0):
    """Parse integer value safely"""
    if pd.isna(value):
        return default

    try:
        return int(value)
    except:
        return default
