from rest_framework import serializers
from django.db import transaction
from decimal import Decimal
from .models import Product, Order, OrderItem, User


# -------------------------
# REGISTER
# -------------------------
class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['username', 'password']

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
            role='customer'
        )


# -------------------------
# PRODUCT
# -------------------------
class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'


# -------------------------
# ORDER ITEM (READ)
# -------------------------
class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity', 'price']


# -------------------------
# ORDER (READ)
# -------------------------
class OrderSerializer(serializers.ModelSerializer):
    # ✅ FIX: Use 'items' (the related_name from models.py).
    # DRF handles the .all() query internally.
    items = OrderItemSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'items', 'total', 'created_at']


# -------------------------
# ORDER CREATE
# -------------------------
class OrderCreateSerializer(serializers.Serializer):
    items = serializers.ListField()

    def create(self, validated_data):
        request = self.context['request']
        items_data = validated_data['items']

        with transaction.atomic():
            # 1. Initialize Order
            order = Order.objects.create(user=request.user, total=0)
            running_total = Decimal("0.00")

            for item in items_data:
                p_id = item.get("product")
                qty = item.get("quantity")

                if not p_id or qty is None:
                    raise serializers.ValidationError("Each item needs a product ID and quantity.")

                # 2. Lock the product row for update to prevent race conditions
                try:
                    product = Product.objects.select_for_update().get(id=p_id)
                except Product.DoesNotExist:
                    raise serializers.ValidationError(f"Product {p_id} not found.")

                # 3. Stock Check
                if product.stock < qty:
                    raise serializers.ValidationError(f"Not enough stock for {product.name}.")

                # 4. Deduct Stock
                product.stock -= qty
                product.save()

                # 5. Create Item and update running total
                item_price = product.price
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    price=item_price
                )
                running_total += Decimal(item_price) * Decimal(qty)

            # 6. Finalize Order
            order.total = running_total
            order.save()

            return order

    def to_representation(self, instance):
        """Switch to OrderSerializer for the response output after creation"""
        return OrderSerializer(instance).data