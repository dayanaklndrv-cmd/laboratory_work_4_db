""" Невозможно записать отрицательный баланс и склад """
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db import SessionLocal


def snapshot():
    with SessionLocal() as s:
        balance = s.execute(text("SELECT balance FROM users WHERE id = 1")).scalar_one()
        stock = s.execute(text("SELECT stock FROM products WHERE id = 1")).scalar_one()
    return balance, stock


def try_update(label, sql):
    before = snapshot()
    print(f"\n{label}")
    print(f"до:    balance={before[0]} stock={before[1]}")
    try:
        with SessionLocal.begin() as s:
            s.execute(text(sql))
        print("ОШИБКА: база приняла запись!")
    except IntegrityError as e:
        print("база отклонила:", str(e.orig).strip().splitlines()[0])
    after = snapshot()
    print(f"после: balance={after[0]} stock={after[1]}")


try_update(
    "Списываем с баланса больше, чем есть (без проверок)",
    "UPDATE users SET balance = balance - 1000000 WHERE id = 1",
)
try_update(
    "Списываем со склада больше",
    "UPDATE products SET stock = stock - 1000 WHERE id = 1",
)