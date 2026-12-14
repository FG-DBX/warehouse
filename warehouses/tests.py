from datetime import date

from django.test import TestCase
from django.urls import reverse

from .models import Product, Stock, StockMovement, User, Warehouse


class WarehouseBaseTestCase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin',
            password='Testpass123',
            role=User.ROLE_ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.keeper = User.objects.create_user(
            username='keeper',
            password='Testpass123',
            role=User.ROLE_KEEPER,
        )
        self.product = Product.objects.create(
            name='Тестовый товар', sku='SKU-001', price='10.00', category_name='Тест'
        )
        self.warehouse = Warehouse.objects.create(name='Основной склад')

    def movement_data(self, quantity, **extra):
        data = {
            'date': date.today().isoformat(),
            'product': self.product.pk,
            'warehouse': self.warehouse.pk,
            'quantity': quantity,
        }
        data.update(extra)
        return data


class AccessTests(WarehouseBaseTestCase):
    def test_pages_require_login(self):
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)
        response = self.client.get(reverse('stock_list'))
        self.assertEqual(response.status_code, 302)

    def test_login_page_renders(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Вход в систему')

    def test_keeper_cannot_open_admin_pages(self):
        self.client.force_login(self.keeper)
        for name in ('supplier_list', 'receipt_list', 'shipment_list', 'user_list'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_keeper_can_open_common_pages(self):
        self.client.force_login(self.keeper)
        for name in (
            'index', 'product_list', 'category_list', 'warehouse_list',
            'stock_list', 'receipt_create', 'shipment_create',
        ):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_admin_can_open_admin_pages(self):
        self.client.force_login(self.admin)
        for name in ('supplier_list', 'receipt_list', 'shipment_list', 'user_list'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_logout_via_post(self):
        self.client.force_login(self.keeper)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(self.client.get(reverse('index')).status_code, 302)


class MovementTests(WarehouseBaseTestCase):
    def test_receipt_and_shipment_update_stock(self):
        self.client.force_login(self.keeper)

        response = self.client.post(
            reverse('receipt_create'),
            self.movement_data(5, supplier_name='ООО Поставщик'),
        )
        self.assertRedirects(response, reverse('stock_list'))
        stock = Stock.objects.get(product=self.product, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, 5)
        receipt = StockMovement.objects.get(movement_type=StockMovement.TYPE_IN)
        self.assertEqual(receipt.operator, self.keeper)
        self.assertEqual(receipt.supplier_name, 'ООО Поставщик')

        response = self.client.post(
            reverse('shipment_create'),
            self.movement_data(3, recipient='Иванов'),
        )
        self.assertRedirects(response, reverse('stock_list'))
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, 2)
        shipment = StockMovement.objects.get(movement_type=StockMovement.TYPE_OUT)
        self.assertEqual(shipment.operator, self.keeper)
        self.assertEqual(shipment.recipient, 'Иванов')
        self.assertEqual(shipment.supplier_name, '')

    def test_shipment_rejected_when_not_enough_stock(self):
        self.client.force_login(self.keeper)
        self.client.post(
            reverse('receipt_create'),
            self.movement_data(5, supplier_name='ООО Поставщик'),
        )

        response = self.client.post(
            reverse('shipment_create'),
            self.movement_data(10, recipient='Иванов'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Недостаточно запаса')
        stock = Stock.objects.get(product=self.product, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, 5)
        self.assertEqual(
            StockMovement.objects.filter(movement_type=StockMovement.TYPE_OUT).count(), 0
        )

    def test_anonymous_cannot_create_movement(self):
        response = self.client.post(
            reverse('receipt_create'),
            self.movement_data(5, supplier_name='ООО Поставщик'),
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_quantity_must_be_positive(self):
        self.client.force_login(self.keeper)
        response = self.client.post(
            reverse('receipt_create'),
            self.movement_data(0, supplier_name='ООО Поставщик'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(StockMovement.objects.count(), 0)


class LowStockAlertTests(WarehouseBaseTestCase):
    def setUp(self):
        super().setUp()
        Stock.objects.create(product=self.product, warehouse=self.warehouse, quantity=2)

    def test_low_stock_badge_visible_only_to_admin(self):
        self.client.force_login(self.keeper)
        response = self.client.get(reverse('stock_list'))
        self.assertNotContains(response, 'Низкий запас')

        self.client.force_login(self.admin)
        response = self.client.get(reverse('stock_list'))
        self.assertContains(response, 'Низкий запас')


class UserManagementTests(WarehouseBaseTestCase):
    def test_admin_creates_keeper(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('user_create'),
            {
                'username': 'newkeeper',
                'real_name': 'Иванов Иван',
                'role': User.ROLE_KEEPER,
                'phone': '+79990000000',
                'email': 'newkeeper@example.com',
                'password1': 'StrongPass12345',
                'password2': 'StrongPass12345',
                'is_active': 'on',
            },
        )
        self.assertRedirects(response, reverse('user_list'))
        user = User.objects.get(username='newkeeper')
        self.assertEqual(user.role, User.ROLE_KEEPER)
        self.assertTrue(user.real_name == 'Иванов Иван')
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password('StrongPass12345'))

        self.client.logout()
        self.assertTrue(self.client.login(username='newkeeper', password='StrongPass12345'))

    def test_keeper_cannot_create_user(self):
        self.client.force_login(self.keeper)
        response = self.client.post(
            reverse('user_create'),
            {
                'username': 'hacker',
                'role': User.ROLE_ADMIN,
                'password1': 'StrongPass12345',
                'password2': 'StrongPass12345',
                'is_active': 'on',
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(User.objects.filter(username='hacker').exists())

    def test_admin_cannot_demote_or_disable_self(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('user_edit', args=[self.admin.pk]),
            {'real_name': 'Администратор', 'role': User.ROLE_KEEPER, 'phone': '', 'email': ''},
        )
        self.assertRedirects(response, reverse('user_list'))
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.ROLE_ADMIN)
        self.assertTrue(self.admin.is_active)
        self.assertTrue(self.admin.is_superuser)

    def test_admin_can_demote_another_admin(self):
        other_admin = User.objects.create_user(
            username='admin2',
            password='Testpass123',
            role=User.ROLE_ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('user_edit', args=[other_admin.pk]),
            {
                'real_name': 'Второй админ',
                'role': User.ROLE_KEEPER,
                'phone': '',
                'email': '',
                'is_active': 'on',
            },
        )
        self.assertRedirects(response, reverse('user_list'))
        other_admin.refresh_from_db()
        self.assertEqual(other_admin.role, User.ROLE_KEEPER)
        self.assertFalse(other_admin.is_staff)
        self.assertFalse(other_admin.is_superuser)
