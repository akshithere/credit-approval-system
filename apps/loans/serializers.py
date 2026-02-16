from rest_framework import serializers
from .models import Loan, LoanApplication
from apps.customers.models import Customer


class LoanSerializer(serializers.ModelSerializer):
    """Serializer for Loan model"""

    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    customer_id = serializers.IntegerField(source='customer.customer_id', read_only=True)

    class Meta:
        model = Loan
        fields = [
            'id',
            'loan_id',
            'customer_id',
            'customer_name',
            'loan_amount',
            'tenure',
            'interest_rate',
            'monthly_repayment',
            'emis_paid_on_time',
            'start_date',
            'end_date',
            'is_active'
        ]
        read_only_fields = ['id', 'is_active']


class LoanApplicationSerializer(serializers.ModelSerializer):
    """Serializer for LoanApplication model"""

    customer_id = serializers.IntegerField(source='customer.customer_id', read_only=True)

    class Meta:
        model = LoanApplication
        fields = [
            'id',
            'loan_id',
            'customer_id',
            'loan_amount',
            'tenure',
            'interest_rate',
            'corrected_interest_rate',
            'monthly_installment',
            'approval_status',
            'credit_score',
            'rejection_reason',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class CheckEligibilitySerializer(serializers.Serializer):
    """Serializer for check eligibility request"""

    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    tenure = serializers.IntegerField(min_value=1, max_value=120)

    def validate_customer_id(self, value):
        """Validate that customer exists"""
        try:
            Customer.objects.get(customer_id=value)
        except Customer.DoesNotExist:
            raise serializers.ValidationError("Customer does not exist")
        return value


class CheckEligibilityResponseSerializer(serializers.Serializer):
    """Serializer for check eligibility response"""

    customer_id = serializers.IntegerField()
    approved = serializers.BooleanField()
    credit_score = serializers.IntegerField()
    interest_rate = serializers.FloatField(allow_null=True)
    monthly_installment = serializers.FloatField(allow_null=True)
    message = serializers.CharField()


class CreateLoanSerializer(serializers.Serializer):
    """Serializer for create loan request"""

    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    tenure = serializers.IntegerField(min_value=1, max_value=120)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)

    def validate_customer_id(self, value):
        """Validate that customer exists"""
        try:
            Customer.objects.get(customer_id=value)
        except Customer.DoesNotExist:
            raise serializers.ValidationError("Customer does not exist")
        return value


class CreateLoanResponseSerializer(serializers.Serializer):
    """Serializer for create loan response"""

    loan_id = serializers.IntegerField(allow_null=True)
    customer_id = serializers.IntegerField()
    loan_approved = serializers.BooleanField()
    message = serializers.CharField()
    monthly_installment = serializers.FloatField()
    corrected_interest_rate = serializers.FloatField(allow_null=True)


class ViewLoanSerializer(serializers.Serializer):
    """Serializer for view loan response"""

    loan_id = serializers.IntegerField()
    customer = serializers.SerializerMethodField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    monthly_installment = serializers.DecimalField(max_digits=12, decimal_places=2)
    tenure = serializers.IntegerField()

    def get_customer(self, obj):
        """Get customer details"""
        if isinstance(obj, LoanApplication):
            customer = obj.customer
        else:
            customer = obj.customer

        return {
            'customer_id': customer.customer_id,
            'first_name': customer.first_name,
            'last_name': customer.last_name,
            'phone_number': customer.phone_number,
        }


class ViewLoansSerializer(serializers.Serializer):
    """Serializer for view multiple loans"""

    loan_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    monthly_installment = serializers.DecimalField(max_digits=12, decimal_places=2)
    repayments_left = serializers.IntegerField()
