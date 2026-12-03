from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Address, Cart, CartItem, Category, Coupon, Order, Product

User = get_user_model()


class StoreApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='shopper@example.com', email='shopper@example.com', password='StrongPass123!')
        self.cart = Cart.objects.create(user=self.user)
        self.category = Category.objects.create(name='Fruit')
        self.product = Product.objects.create(
            category=self.category, name='Apples', price=Decimal('100.00'),
            discount_price=Decimal('80.00'), stock_quantity=8, unit='1 kg',
        )
        self.address = Address.objects.create(
            user=self.user, recipient_name='Shopper', phone='9999999999',
            address_line='1 Market Road', city='Bengaluru', state='Karnataka', pincode='560001',
        )
        self.client.force_authenticate(self.user)

    def test_registration_creates_hashed_password_and_cart(self):
        response = self.client.post('/api/auth/register/', {
            'email': 'new@example.com',
            'full_name': 'New Shopper', 'password': 'AnotherStrong123!',
        }, format='json')
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username='new@example.com')
        self.assertTrue(user.check_password('AnotherStrong123!'))
        self.assertTrue(Cart.objects.filter(user=user).exists())
        self.assertIn('token', response.data)

    def test_checkout_snapshots_prices_and_updates_inventory(self):
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)
        coupon = Coupon.objects.create(code='SAVE10', discount_type='percent', discount_value=10, minimum_order_amount=100)
        response = self.client.post('/api/checkout/', {
            'address_id': self.address.id, 'coupon_code': coupon.code, 'payment_method': 'online',
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        order = Order.objects.get(id=response.data['id'])
        self.assertEqual(order.subtotal, Decimal('160.00'))
        self.assertEqual(order.discount_amount, Decimal('16.00'))
        self.assertEqual(order.total_amount, Decimal('184.00'))
        self.assertEqual(order.payment_status, 'paid')
        self.assertEqual(order.items.get().unit_price, Decimal('80.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 6)
        self.assertFalse(self.cart.items.exists())
        coupon.refresh_from_db()
        self.assertEqual(coupon.usage_count, 1)

    def test_cart_rejects_excess_stock_without_creating_line(self):
        response = self.client.post('/api/cart/', {'product_id': self.product.id, 'quantity': 20}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.cart.items.exists())

    def test_customer_cannot_view_another_users_order(self):
        other = User.objects.create_user(username='other@example.com', password='StrongPass123!')
        other_address = Address.objects.create(
            user=other, recipient_name='Other', phone='9999999999', address_line='2 Road',
            city='Bengaluru', state='Karnataka', pincode='560002',
        )
        order = Order.objects.create(
            user=other, address=other_address, subtotal=Decimal('10.00'),
            delivery_charge=Decimal('40.00'), total_amount=Decimal('50.00'), payment_method='cod',
        )
        response = self.client.get(f'/api/orders/{order.id}/')
        self.assertEqual(response.status_code, 404)
