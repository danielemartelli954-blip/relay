from shop.cart import total


def test_total():
    assert total(["tea"]) == 300
