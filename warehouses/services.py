from django.db import transaction

from .models import Stock, StockMovement

# Порог для оповещения о низком уровне запаса
LOW_STOCK_THRESHOLD = 10


class InsufficientStock(Exception):
    """Недостаточно запаса на складе для оформления расхода."""

    def __init__(self, available, requested):
        self.available = available
        self.requested = requested
        super().__init__(
            f'Недостаточно запаса: доступно {available}, запрошено {requested}. '
            f'/ 库存不足：现有 {available}，请求 {requested}'
        )


@transaction.atomic
def register_movement(
    *,
    movement_type,
    operator,
    date,
    product,
    warehouse,
    quantity,
    supplier_name='',
    recipient='',
    remark='',
):
    """Создать приход/расход и пересчитать остаток в одной транзакции.

    При расходе остаток проверяется под блокировкой строки (select_for_update),
    чтобы два одновременных расхода не увели остаток в минус.
    """
    if quantity <= 0:
        raise ValueError('Количество должно быть больше нуля')

    stock, _created = Stock.objects.select_for_update().get_or_create(
        product=product, warehouse=warehouse, defaults={'quantity': 0}
    )

    if movement_type == StockMovement.TYPE_IN:
        stock.quantity += quantity
        supplier_name = supplier_name.strip()
        recipient = ''
    elif movement_type == StockMovement.TYPE_OUT:
        if stock.quantity < quantity:
            raise InsufficientStock(stock.quantity, quantity)
        stock.quantity -= quantity
        recipient = recipient.strip()
        supplier_name = ''
    else:
        raise ValueError('Неизвестный тип движения')

    movement = StockMovement.objects.create(
        date=date,
        movement_type=movement_type,
        product=product,
        warehouse=warehouse,
        quantity=quantity,
        supplier_name=supplier_name,
        recipient=recipient,
        operator=operator,
        remark=remark,
    )
    stock.save()
    return movement
