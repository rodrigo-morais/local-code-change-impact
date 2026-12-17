from shop.dashboard import displayed_total


def test_displayed_total():
    assert displayed_total("2.005") == 201
