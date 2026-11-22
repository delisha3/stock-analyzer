def format_ticker(code) -> str:
    """Normalize a TSE code ('7203', 7203, '285a', '7203.T') to its Yahoo symbol ('7203.T')."""
    code = str(code).strip().upper()
    return code if code.endswith(".T") else f"{code}.T"
