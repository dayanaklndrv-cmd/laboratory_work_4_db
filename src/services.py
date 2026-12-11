"""Атомарное создание заказа с защитой от конкурентного доступа.

Защита баланса пользователя и остатка товара за счет
условных атомарных UPDATE с проверкой rowcount.

Все операции выполняются в одной транзакции.
При возникновении исключения изменения автоматически
откатываются, предотвращая частичное выполнение заказа.

Ограничения CHECK в PostgreSQL обеспечивают дополнительную
защиту от отрицательных значений баланса и остатка товара.
"""

from sqlalchemy import select, update
from models import User, Product, Order

class OutOfStockError(Exception): pass
class InsufficientFundsError(Exception): pass

def create_order(session, user_id, product_id):
    with session.begin():
        price = session.scalar(select(Product.price).where(Product.id == product_id))
        if price is None:
            raise LookupError("Товар не найден")

        stock_result = session.execute(
            update(Product)
            .where(Product.id == product_id, Product.stock > 0)
            .values(stock=Product.stock - 1)
        )
        if stock_result.rowcount == 0:
            raise OutOfStockError("Товара нет в наличии")

        balance_result = session.execute(
            update(User)
            .where(User.id == user_id, User.balance >= price)
            .values(balance=User.balance - price)
        )
        if balance_result.rowcount == 0:
            if session.get(User, user_id) is None:
                raise LookupError("Пользователь не найден")
            raise InsufficientFundsError("Недостаточно средств")

        session.add(Order(user_id=user_id, product_id=product_id, amount=price))
