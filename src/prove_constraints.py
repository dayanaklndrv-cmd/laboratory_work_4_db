
"""Доказательство работы ограничений CHECK в PostgreSQL."""

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db import SessionLocal


def snapshot():
    with SessionLocal() as s:
        balance = s.execute(
            text("SELECT balance FROM users WHERE id = 1")
        ).scalar_one()

        stock = s.execute(
            text("SELECT stock FROM products WHERE id = 1")
        ).scalar_one()

    return balance, stock


def try_update(label, sql, constraint_name):
    before = snapshot()

    print(f"\n{label}")
    print(f"До:    balance={before[0]} stock={before[1]}")

    rejected = False

    with SessionLocal() as s:
        try:
            s.execute(text(sql))

        except IntegrityError as e:
            error_code = e.orig.pgcode
            actual_constraint = e.orig.diag.constraint_name

            print(f"База отклонила: {str(e.orig).strip().splitlines()[0]}")
            print(f"Код ошибки PostgreSQL: {error_code}")
            print(f"Ограничение: {actual_constraint}")

            rejected = (
                error_code == "23514"
                and actual_constraint == constraint_name
            )

        finally:
            s.rollback()

    after = snapshot()

    print(f"После: balance={after[0]} stock={after[1]}")

    unchanged = before == after

    if rejected and unchanged:
        print("Результат: УСПЕХ")
        return True

    print("Результат: ОШИБКА")
    return False


def main():
    balance_ok = try_update(
        "Проверка отрицательного баланса",
        "UPDATE users SET balance = -1 WHERE id = 1",
        "ck_users_balance_non_negative",
    )

    stock_ok = try_update(
        "Проверка отрицательного остатка товара",
        "UPDATE products SET stock = -1 WHERE id = 1",
        "ck_products_stock_non_negative",
    )

    if balance_ok and stock_ok:
        print("\nИТОГ: ЗЕЛЁНЫЙ — оба ограничения работают")
    else:
        print("\nИТОГ: КРАСНЫЙ — проверка не пройдена")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
