from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь системы: администратор или кладовщик."""

    ROLE_ADMIN = 'admin'
    ROLE_KEEPER = 'keeper'
    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Администратор / 管理员'),
        (ROLE_KEEPER, 'Кладовщик / 库管员'),
    ]

    real_name = models.CharField('ФИО / 姓名', max_length=50, blank=True)
    role = models.CharField(
        'Роль / 角色', max_length=20, choices=ROLE_CHOICES, default=ROLE_KEEPER
    )
    phone = models.CharField('Телефон / 电话', max_length=20, blank=True)

    class Meta:
        verbose_name = 'Пользователь / 用户'
        verbose_name_plural = 'Пользователи / 用户'

    def __str__(self):
        return self.real_name or self.username

    @property
    def is_admin(self):
        return self.is_superuser or self.role == self.ROLE_ADMIN


class Product(models.Model):
    """Товар."""

    name = models.CharField('Название товара / 商品名称', max_length=200)
    sku = models.CharField('Артикул (SKU) / 商品编码', max_length=50, unique=True)
    price = models.DecimalField('Цена / 价格', max_digits=10, decimal_places=2)
    category_name = models.CharField('Категория / 分类', max_length=100, blank=True)
    unit = models.CharField('Единица измерения / 单位', max_length=20, default='шт')

    class Meta:
        verbose_name = 'Товар / 商品'
        verbose_name_plural = 'Товары / 商品'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.sku})'


class Warehouse(models.Model):
    """Склад."""

    name = models.CharField('Название склада / 仓库名称', max_length=100)
    address = models.CharField('Адрес / 地址', max_length=255, blank=True)
    manager = models.CharField('Ответственное лицо / 负责人', max_length=50, blank=True)
    phone = models.CharField('Контактный телефон / 联系电话', max_length=20, blank=True)

    class Meta:
        verbose_name = 'Склад / 仓库'
        verbose_name_plural = 'Склады / 仓库'
        ordering = ['name']

    def __str__(self):
        return self.name


class StockMovement(models.Model):
    """Движение запасов: приход (IN) или расход (OUT)."""

    TYPE_IN = 'IN'
    TYPE_OUT = 'OUT'
    TYPE_CHOICES = [
        (TYPE_IN, 'Приход / 入库'),
        (TYPE_OUT, 'Расход / 出库'),
    ]

    date = models.DateField('Дата операции / 操作日期')
    movement_type = models.CharField(
        'Тип операции / 类型', max_length=10, choices=TYPE_CHOICES
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='movements',
        verbose_name='Товар / 商品',
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='movements',
        verbose_name='Склад / 仓库',
    )
    quantity = models.IntegerField('Количество / 数量')
    supplier_name = models.CharField('Поставщик / 供应商', max_length=150, blank=True)
    recipient = models.CharField('Получатель / 领用人', max_length=150, blank=True)
    operator = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name='movements',
        verbose_name='Оператор / 操作员',
    )
    remark = models.CharField('Примечание / 备注', max_length=255, blank=True)

    class Meta:
        verbose_name = 'Движение запасов / 库存流水'
        verbose_name_plural = 'Движения запасов / 库存流水'
        ordering = ['-date', '-id']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='movement_quantity_positive',
            ),
        ]

    def __str__(self):
        return f'{self.get_movement_type_display()} #{self.pk}: {self.product} x{self.quantity}'


class Stock(models.Model):
    """Остаток товара на складе."""

    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='stocks',
        verbose_name='Товар / 商品',
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='stocks',
        verbose_name='Склад / 仓库',
    )
    quantity = models.IntegerField('Текущее количество / 当前库存', default=0)
    updated_at = models.DateTimeField('Время обновления / 更新时间', auto_now=True)

    class Meta:
        verbose_name = 'Остаток / 库存'
        verbose_name_plural = 'Остатки / 库存'
        unique_together = ('product', 'warehouse')
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=0),
                name='stock_quantity_non_negative',
            ),
        ]

    def __str__(self):
        return f'{self.product} @ {self.warehouse}: {self.quantity}'
