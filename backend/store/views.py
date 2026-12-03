import secrets
from decimal import Decimal

from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.db.models import F, Q
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Address, Cart, CartItem, Category, Coupon, Order, OrderItem, Payment, Product
from .serializers import AddressSerializer, CartSerializer, CategorySerializer, OrderSerializer, ProductSerializer, RegisterSerializer, UserSerializer

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'user': UserSerializer(user).data, 'token': token.key}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        identity = request.data.get('email') or request.data.get('username')
        password = request.data.get('password')
        if not identity or not password:
            return Response({'detail': 'Email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(email__iexact=identity).first() or User.objects.filter(username=identity).first()
        authenticated = authenticate(request, username=user.get_username(), password=password) if user else None
        if authenticated is None or not authenticated.is_active:
            return Response({'detail': 'Invalid credentials.'}, status=status.HTTP_400_BAD_REQUEST)
        token, _ = Token.objects.get_or_create(user=authenticated)
        return Response({'user': UserSerializer(authenticated).data, 'token': token.key})


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class AddressListCreateView(generics.ListCreateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)


class CategoryListView(generics.ListAPIView):
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    queryset = Category.objects.filter(is_active=True)


class ProductListView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = Product.objects.filter(is_active=True, category__is_active=True).select_related('category').annotate(effective_price=Coalesce('discount_price', 'price'))
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        category = self.request.query_params.get('category')
        minimum = self.request.query_params.get('min_price')
        maximum = self.request.query_params.get('max_price')
        ordering = self.request.query_params.get('ordering')
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(description__icontains=search))
        if category:
            queryset = queryset.filter(Q(category__slug=category) | Q(category_id=category))
        if minimum:
            queryset = queryset.filter(effective_price__gte=minimum)
        if maximum:
            queryset = queryset.filter(effective_price__lte=maximum)
        if ordering in ('name', '-name'):
            queryset = queryset.order_by(ordering)
        elif ordering in ('price', '-price'):
            queryset = queryset.order_by(('' if ordering == 'price' else '-') + 'effective_price')
        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]
    queryset = Product.objects.filter(is_active=True, category__is_active=True).select_related('category')
    lookup_field = 'slug'


class CartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return Response(CartSerializer(cart).data)

    def post(self, request):
        product_id = request.data.get('product_id')
        try:
            quantity = int(request.data.get('quantity', 1))
        except (TypeError, ValueError):
            return Response({'detail': 'Quantity must be a positive integer.'}, status=400)
        if quantity < 1:
            return Response({'detail': 'Quantity must be a positive integer.'}, status=400)
        product = get_object_or_404(Product, pk=product_id, is_active=True, category__is_active=True)
        cart, _ = Cart.objects.get_or_create(user=request.user)
        item = CartItem.objects.filter(cart=cart, product=product).first()
        new_quantity = (item.quantity if item else 0) + quantity
        if new_quantity > product.stock_quantity:
            return Response({'detail': f'Only {product.stock_quantity} units are available.'}, status=400)
        created = item is None
        if created:
            item = CartItem(cart=cart, product=product)
        item.quantity = new_quantity
        item.save()
        cart.save()
        return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class CartItemDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, item_id):
        item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
        try:
            quantity = int(request.data.get('quantity'))
        except (TypeError, ValueError):
            return Response({'detail': 'Quantity must be a positive integer.'}, status=400)
        if quantity < 1:
            return Response({'detail': 'Quantity must be a positive integer.'}, status=400)
        if quantity > item.product.stock_quantity:
            return Response({'detail': f'Only {item.product.stock_quantity} units are available.'}, status=400)
        item.quantity = quantity
        item.save(update_fields=['quantity'])
        return Response(CartSerializer(item.cart).data)

    def delete(self, request, item_id):
        item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
        cart = item.cart
        item.delete()
        return Response(CartSerializer(cart).data)


class CheckoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        cart = get_object_or_404(Cart.objects.select_for_update(), user=request.user)
        cart_items = list(cart.items.select_related('product', 'product__category').select_for_update())
        if not cart_items:
            return Response({'detail': 'Your cart is empty.'}, status=400)

        address = get_object_or_404(Address, pk=request.data.get('address_id'), user=request.user)
        payment_method = request.data.get('payment_method', 'cod')
        if payment_method not in ('cod', 'online'):
            return Response({'detail': 'Payment method must be cod or online.'}, status=400)

        subtotal = Decimal('0.00')
        for item in cart_items:
            product = Product.objects.select_for_update().get(pk=item.product_id)
            if not product.is_active or not product.category.is_active:
                return Response({'detail': f'{product.name} is no longer available.'}, status=400)
            if item.quantity > product.stock_quantity:
                return Response({'detail': f'Only {product.stock_quantity} units of {product.name} are available.'}, status=400)
            item.product = product
            item._checkout_unit_price = product.current_price
            subtotal += product.current_price * item.quantity

        coupon = None
        discount = Decimal('0.00')
        coupon_code = request.data.get('coupon_code', '').strip().upper()
        if coupon_code:
            coupon = Coupon.objects.select_for_update().filter(code__iexact=coupon_code).first()
            if coupon is None or not coupon.is_valid_for(subtotal):
                return Response({'detail': 'This coupon is invalid or does not meet its requirements.'}, status=400)
            discount = coupon.discount_for(subtotal)

        delivery = Decimal('0.00') if subtotal - discount >= Decimal('500.00') else Decimal('40.00')
        total = subtotal - discount + delivery
        paid = payment_method == 'online'
        order = Order.objects.create(
            user=request.user, address=address, coupon=coupon, subtotal=subtotal,
            discount_amount=discount, delivery_charge=delivery, total_amount=total,
            payment_method=payment_method, payment_status='paid' if paid else 'pending',
        )
        for item in cart_items:
            product = item.product
            OrderItem.objects.create(
                order=order, product=product, product_name_snapshot=product.name,
                unit_price=item._checkout_unit_price, quantity=item.quantity,
                line_total=item._checkout_unit_price * item.quantity,
            )
            Product.objects.filter(pk=product.pk).update(stock_quantity=F('stock_quantity') - item.quantity)
        if coupon:
            Coupon.objects.filter(pk=coupon.pk).update(usage_count=F('usage_count') + 1)
        Payment.objects.create(
            order=order, payment_method=payment_method,
            transaction_reference=f'SIM-{secrets.token_hex(6).upper()}' if paid else '',
            amount=total, payment_status='success' if paid else 'pending',
        )
        cart.items.all().delete()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderListView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).select_related('address', 'coupon', 'payment').prefetch_related('items')


class OrderDetailView(generics.RetrieveAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).select_related('address', 'coupon', 'payment').prefetch_related('items')


class CancelOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, order_id):
        order = get_object_or_404(Order.objects.select_for_update(), pk=order_id, user=request.user)
        if order.order_status != 'placed':
            return Response({'detail': 'This order can no longer be cancelled.'}, status=400)
        for item in order.items.select_related('product'):
            if item.product_id:
                Product.objects.filter(pk=item.product_id).update(stock_quantity=F('stock_quantity') + item.quantity)
        order.order_status = 'cancelled'
        if order.payment_status == 'paid':
            order.payment_status = 'refunded'
            order.payment.payment_status = 'success'
            order.payment.save(update_fields=['payment_status'])
        order.save(update_fields=['order_status', 'payment_status'])
        return Response(OrderSerializer(order).data)


class ReorderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, order_id):
        order = get_object_or_404(Order, pk=order_id, user=request.user)
        cart, _ = Cart.objects.get_or_create(user=request.user)
        for old_item in order.items.select_related('product'):
            product = old_item.product
            if product is None or not product.is_active or product.stock_quantity < 1:
                continue
            item, created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={'quantity': 0})
            item.quantity = min(item.quantity + old_item.quantity, product.stock_quantity)
            if item.quantity > 0:
                item.save()
        return Response(CartSerializer(cart).data)
