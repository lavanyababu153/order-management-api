# # from rest_framework.views import APIView
# # from rest_framework.response import Response
# # from rest_framework.viewsets import ModelViewSet
# # from .models import Product
# # from .serializers import ProductSerializer
# # from .permissions import IsAdmin
# # from .serializers import OrderSerializer
# # from .serializers import RegisterSerializer
# # from .models import Order
# # from django.db import transaction
# # from rest_framework.exceptions import ValidationError
# # from .models import Product, Order
# #
# #
# # class RegisterView(APIView):
# #     def post(self, request):
# #         serializer = RegisterSerializer(data=request.data)
# #         serializer.is_valid(raise_exception=True)
# #         serializer.save()
# #         return Response(serializer.data)
# #
# #
# #
# #
# # class ProductViewSet(ModelViewSet):
# #     queryset = Product.objects.all()
# #     serializer_class = ProductSerializer
# #
# #     def get_permissions(self):
# #         if self.action in ['create', 'update', 'destroy']:
# #             return [IsAdmin()]
# #         return []
# #
# # from rest_framework.viewsets import ModelViewSet
# #
# # class ProductViewSet(ModelViewSet):
# #     queryset = Product.objects.all()
# #     serializer_class = ProductSerializer
# #
# #     def get_permissions(self):
# #         if self.action in ['create', 'update', 'destroy']:
# #             return [IsAdmin()]
# #         return []
# #
# #
# #
# # class OrderViewSet(ModelViewSet):
# #     serializer_class = OrderSerializer
# #
# #     def get_queryset(self):
# #         user = self.request.user
# #         if user.role == 'admin':
# #             return Order.objects.all()
# #         return Order.objects.filter(user=user)
# #
# #     def perform_create(self, serializer):
# #         items = self.request.data.get("items")
# #
# #         if not items:
# #             raise ValidationError({"items": "This field is required."})
# #
# #         with transaction.atomic():
# #
# #             # 1. validate stock first
# #             for item in items:
# #                 try:
# #                     product = Product.objects.get(id=item["product"])
# #                 except Product.DoesNotExist:
# #                     raise ValidationError(f"Product {item['product']} not found")
# #
# #                 quantity = item["quantity"]
# #
# #                 if product.stock < quantity:
# #                     raise ValidationError(f"Not enough stock for {product.name}")
# #
# #             # 2. create order
# #             order = serializer.save(user=self.request.user)
# #
# #             # 3. reduce stock
# #             for item in items:
# #                 product = Product.objects.get(id=item["product"])
# #                 quantity = item["quantity"]
# #
# #                 product.stock -= quantity
# #                 product.save()
#
# from django.db import transaction
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework.viewsets import ModelViewSet
# from rest_framework.exceptions import ValidationError
#
# from .models import Product, Order
# from .serializers import (
#     ProductSerializer,
#     OrderSerializer,
#     OrderCreateSerializer,
#     RegisterSerializer
# )
# from .permissions import IsAdmin
#
#
# # -------------------------
# # REGISTER VIEW
# # -------------------------
# class RegisterView(APIView):
#     def post(self, request):
#         serializer = RegisterSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         serializer.save()
#         return Response(serializer.data)
#
#
# # -------------------------
# # PRODUCT VIEWSET
# # -------------------------
# class ProductViewSet(ModelViewSet):
#     queryset = Product.objects.all()
#     serializer_class = ProductSerializer
#
#     def get_permissions(self):
#         if self.action in ['create', 'update', 'partial_update', 'destroy']:
#             return [IsAdmin()]
#         return []
#
#
# # -------------------------
# # ORDER VIEWSET (FIXED)
# # -------------------------
# class OrderViewSet(ModelViewSet):
#
#     def get_serializer_class(self):
#         if self.action == 'create':
#             return OrderCreateSerializer   # ✅ use correct serializer
#         return OrderSerializer
#
#     def get_queryset(self):
#         user = self.request.user
#         if user.role == 'admin':
#             return Order.objects.all()
#         return Order.objects.filter(user=user)
#
#     def perform_create(self, serializer):
#         items = self.request.data.get("items")
#
#         # -------------------------
#         # 1. Validate request
#         # -------------------------
#         if not items:
#             raise ValidationError({"items": "This field is required."})
#
#         if not isinstance(items, list):
#             raise ValidationError({"items": "Items must be a list."})
#
#         with transaction.atomic():
#
#             product_cache = {}
#
#             # -------------------------
#             # 2. Validate + lock stock
#             # -------------------------
#             for item in items:
#                 product_id = item.get("product")
#                 quantity = item.get("quantity")
#
#                 if product_id is None or quantity is None:
#                     raise ValidationError("Each item must have product and quantity.")
#
#                 if quantity <= 0:
#                     raise ValidationError("Quantity must be greater than 0.")
#
#                 try:
#                     product = Product.objects.select_for_update().get(id=product_id)
#                 except Product.DoesNotExist:
#                     raise ValidationError(f"Product {product_id} not found.")
#
#                 if product.stock < quantity:
#                     raise ValidationError(
#                         f"Not enough stock for {product.name}. Available: {product.stock}"
#                     )
#
#                 product_cache[product_id] = product
#
#             # -------------------------
#             # 3. Create order
#             # -------------------------
#             order = serializer.save(user=self.request.user)
#
#             # -------------------------
#             # 4. Deduct stock
#             # -------------------------
#             for item in items:
#                 product = product_cache[item["product"]]
#                 quantity = item["quantity"]
#
#                 product.stock -= quantity
#                 product.save()
#
#             return order
#
#
#
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from .models import Product, Order
from .serializers import (
    ProductSerializer,
    OrderSerializer,
    OrderCreateSerializer,
    RegisterSerializer
)
from .permissions import IsAdmin

class RegisterView(APIView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdmin()]
        return []

class OrderViewSet(ModelViewSet):
    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        return OrderSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Order.objects.all()
        return Order.objects.filter(user=user)

    def perform_create(self, serializer):
        # Simply calling save() triggers the complex logic
        # we defined in OrderCreateSerializer.create()
        serializer.save()
