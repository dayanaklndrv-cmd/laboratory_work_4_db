"""Дополнительные проверки транзакций и жизненного цикла."""

from decimal import Decimal
from sqlalchemy import select, func, delete, event

from db import SessionLocal, engine
from models import User, Product, Order
from services import (
    create_order,
    InsufficientFundsError,
    OutOfStockError,
)


def reset(balance="100.00", stock=100):
    """Восстанавливаем данные без удаления таблиц."""
    with SessionLocal.begin() as s:
        s.execute(delete(Order))
        s.get(User, 1).balance = Decimal(balance)
        s.get(User, 2).balance = Decimal("1000.00")
        s.get(Product, 1).stock = stock


def snapshot():
    """Получаем актуальное состояние через отдельную сессию."""
    with SessionLocal() as s:
        return (
            s.get(User, 1).balance,
            s.get(User, 2).balance,
            s.get(Product, 1).stock,
            s.scalar(select(func.count()).select_from(Order)),
        )


def expect_error(error_type, user_id=1, product_id=1):
    before = snapshot()

    with SessionLocal() as s:
        try:
            create_order(s, user_id, product_id)
        except error_type:
            assert not s.in_transaction(), "Транзакция не завершена"
        else:
            raise AssertionError(
                f"Ожидалось исключение {error_type.__name__}"
            )

    assert snapshot() == before, "Данные изменились после ошибки"


def test_success():
    reset()

    with SessionLocal() as s:
        create_order(s, 1, 1)
        assert not s.in_transaction()

    assert snapshot() == (
        Decimal("40.00"),
        Decimal("1000.00"),
        99,
        1,
    )

    with SessionLocal() as s:
        order = s.scalar(select(Order))
        assert order.user_id == 1
        assert order.product_id == 1
        assert order.amount == Decimal("60.00")


def test_insufficient_funds():
    reset(balance="10.00")
    expect_error(InsufficientFundsError)


def test_out_of_stock():
    reset(stock=0)
    expect_error(OutOfStockError)


def test_missing_user():
    reset()
    expect_error(LookupError, user_id=-1)


def test_missing_product():
    reset()
    expect_error(LookupError, product_id=-1)


def test_stock_rollback():
    reset(balance="10.00", stock=1)
    expect_error(InsufficientFundsError)

    assert snapshot()[2] == 1


def test_artificial_failure():
    reset()
    before = snapshot()

    class ArtificialError(Exception):
        pass

    def fail_insert(mapper, connection, target):
        raise ArtificialError("Искусственный сбой создания заказа")

    event.listen(Order, "before_insert", fail_insert)

    try:
        with SessionLocal() as s:
            try:
                create_order(s, 1, 1)
            except ArtificialError:
                assert not s.in_transaction()
            else:
                raise AssertionError("Сбой не был вызван")
    finally:
        event.remove(Order, "before_insert", fail_insert)

    assert snapshot() == before


def test_session_reuse():
    reset()

    with SessionLocal() as s:
        create_order(s, 1, 1)

        try:
            create_order(s, 1, 1)
        except InsufficientFundsError:
            pass
        else:
            raise AssertionError("Ожидался отказ")

        assert not s.in_transaction()

        create_order(s, 2, 1)

    assert snapshot() == (
        Decimal("40.00"),
        Decimal("940.00"),
        98,
        2,
    )


def main():
    with engine.connect() as conn:
        database = conn.exec_driver_sql(
            "SELECT current_database()"
        ).scalar_one()

    if database != "workshop_lab4_test":
        raise RuntimeError("Запуск разрешён только в тестовой базе")

    tests = [
        test_success,
        test_insufficient_funds,
        test_out_of_stock,
        test_missing_user,
        test_missing_product,
        test_stock_rollback,
        test_artificial_failure,
        test_session_reuse,
    ]

    passed = 0

    try:
        for test in tests:
            try:
                test()
                print(f"[OK] {test.__name__}")
                passed += 1
            except Exception as e:
                print(f"[FAIL] {test.__name__}: {e!r}")
    finally:
        reset()

    print(f"\nИТОГ: {passed}/{len(tests)}")

    if passed != len(tests):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
