from shop.invoice import invoice_total


def test_invoice_total():
    assert invoice_total("1.005") == 101
