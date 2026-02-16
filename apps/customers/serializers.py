from rest_framework import serializers
from .models import Customer


class CustomerSerializer(serializers.ModelSerializer):
    """Serializer for Customer model"""

    class Meta:
        model = Customer
        fields = [
            'id',
            'customer_id',
            'first_name',
            'last_name',
            'phone_number',
            'monthly_salary',
            'approved_limit',
            'current_debt',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class CustomerRegistrationSerializer(serializers.Serializer):
    """Serializer for customer registration"""

    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    age = serializers.IntegerField(min_value=18, max_value=120)
    monthly_income = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    phone_number = serializers.CharField(max_length=15)

    def create(self, validated_data):
        """Create new customer with auto-generated customer_id and approved_limit"""
        from decimal import Decimal

        # Generate customer_id (simple auto-increment)
        last_customer = Customer.objects.order_by('-customer_id').first()
        customer_id = (last_customer.customer_id + 1) if last_customer else 1

        # Calculate approved_limit (36 times monthly salary)
        approved_limit = validated_data['monthly_income'] * Decimal('36')

        customer = Customer.objects.create(
            customer_id=customer_id,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            phone_number=validated_data['phone_number'],
            monthly_salary=validated_data['monthly_income'],
            approved_limit=approved_limit,
            current_debt=Decimal('0')
        )

        return customer
