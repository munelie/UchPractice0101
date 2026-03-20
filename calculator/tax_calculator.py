def get_usn_6_rate():
    return 6.00

def get_usn_15_rate():
    return 15.00

def get_vat_rate():
    return 20.00

def get_profit_tax_rate():
    return 20.00

def calculate_usn_6(income):
    rate = get_usn_6_rate()
    tax = income * rate / 100
    return round(tax, 2)

def calculate_usn_15(income, expenses):
    rate = get_usn_15_rate()
    profit = income - expenses
    if profit < 0:
        profit = 0
    tax = profit * rate / 100
    min_tax = income * 1 / 100
    result = max(tax, min_tax)
    return round(result, 2)

def calculate_osn(income, expenses):
    vat_rate = get_vat_rate()
    profit_rate = get_profit_tax_rate()
    
    nds = income * vat_rate / 100
    profit = income - expenses
    if profit < 0:
        profit_tax = 0
    else:
        profit_tax = profit * profit_rate / 100
    total = nds + profit_tax
    
    return round(nds, 2), round(profit_tax, 2), round(total, 2)

def get_recommendation(usn6, usn15, osn_total):
    results = {
        'usn6': usn6,
        'usn15': usn15,
        'osn': osn_total
    }
    min_mode = min(results, key=results.get)
    return min_mode

def calculate_tax_burden(income, tax):
    if income == 0:
        return 0
    burden = tax / income * 100
    return round(burden, 2)