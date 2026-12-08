"""Дано: атомарный create_order уровня вашего ДЗ.
Одна транзакция, откат при сбое — против СБОЯ он корректен.
Против КОНКУРЕНЦИИ — нет. Это вы и исследуете. Правите только этот файл.
"""
from sqlalchemy import select, update
from models import User, Product, Order

class OutOfStockError(Exception): pass
class InsufficientFundsError(Exception): pass

def create_order(session, user_id, product_id):
    with session.begin():
        product = session.get(Product, product_id)
        if product is None:
            raise LookupError("Товар не найден")
        price = product.price
        if product.stock <= 0:
            raise OutOfStockError("Товара нет в наличии")

        result = session.execute(
            update(User)
            .where(User.id == user_id, User.balance >= price)
            .values(balance=User.balance - price)
        )
        if result.rowcount == 0:
            if session.get(User, user_id) is None:
                raise LookupError("Пользователь не найден")
            raise InsufficientFundsError("Недостаточно средств")

        product.stock -= 1
        session.add(Order(user_id=user_id, product_id=product_id, amount=price))
        