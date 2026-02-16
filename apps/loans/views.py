from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from decimal import Decimal

from apps.customers.models import Customer
from apps.customers.serializers import CustomerRegistrationSerializer
from .models import LoanApplication, Loan
from .serializers import (
    CheckEligibilitySerializer,
    CheckEligibilityResponseSerializer,
    CreateLoanSerializer,
    CreateLoanResponseSerializer,
    ViewLoanSerializer,
    ViewLoansSerializer
)
from .services.loan_approval import LoanApprovalService


class RegisterCustomerView(APIView):
    """
    POST /api/register
    Register a new customer
    """

    def post(self, request):
        serializer = CustomerRegistrationSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        customer = serializer.save()

        return Response({
            'customer_id': customer.customer_id,
            'name': customer.full_name,
            'age': request.data.get('age'),
            'monthly_income': float(customer.monthly_salary),
            'approved_limit': float(customer.approved_limit),
            'phone_number': customer.phone_number
        }, status=status.HTTP_201_CREATED)


class CheckEligibilityView(APIView):
    """
    POST /api/check-eligibility
    Check loan eligibility for a customer
    """

    def post(self, request):
        serializer = CheckEligibilitySerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        customer_id = serializer.validated_data['customer_id']
        loan_amount = serializer.validated_data['loan_amount']
        tenure = serializer.validated_data['tenure']

        customer = Customer.objects.get(customer_id=customer_id)
        approval_service = LoanApprovalService(customer)

        result = approval_service.check_eligibility(loan_amount, tenure)

        response_serializer = CheckEligibilityResponseSerializer(data=result)
        response_serializer.is_valid(raise_exception=True)

        return Response(response_serializer.data, status=status.HTTP_200_OK)


class CreateLoanView(APIView):
    """
    POST /api/create-loan
    Create a new loan application
    """

    def post(self, request):
        serializer = CreateLoanSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        customer_id = serializer.validated_data['customer_id']
        loan_amount = serializer.validated_data['loan_amount']
        tenure = serializer.validated_data['tenure']
        interest_rate = serializer.validated_data['interest_rate']

        customer = Customer.objects.get(customer_id=customer_id)
        approval_service = LoanApprovalService(customer)

        # Evaluate loan
        evaluation = approval_service.evaluate_loan(
            loan_amount, tenure, interest_rate
        )

        loan_id = None
        message = ""

        if evaluation['approved']:
            # Generate loan_id
            last_application = LoanApplication.objects.order_by('-loan_id').first()
            loan_id = (last_application.loan_id + 1) if last_application else 1

            # Use corrected interest rate if provided
            final_interest_rate = (
                evaluation['corrected_interest_rate']
                if evaluation['corrected_interest_rate'] is not None
                else float(interest_rate)
            )

            # Create loan application
            LoanApplication.objects.create(
                customer=customer,
                loan_id=loan_id,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=Decimal(str(final_interest_rate)),
                corrected_interest_rate=(
                    Decimal(str(evaluation['corrected_interest_rate']))
                    if evaluation['corrected_interest_rate'] is not None
                    else None
                ),
                monthly_installment=Decimal(str(evaluation['monthly_installment'])),
                approval_status='APPROVED',
                credit_score=evaluation['credit_score']
            )

            message = "Loan approved successfully"
        else:
            # Create rejected loan application
            last_application = LoanApplication.objects.order_by('-loan_id').first()
            loan_id = (last_application.loan_id + 1) if last_application else 1

            LoanApplication.objects.create(
                customer=customer,
                loan_id=loan_id,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=interest_rate,
                monthly_installment=Decimal(str(evaluation['monthly_installment'])),
                approval_status='REJECTED',
                credit_score=evaluation['credit_score'],
                rejection_reason=evaluation.get('rejection_reason', 'Loan rejected')
            )

            loan_id = None  # Don't return loan_id for rejected loans
            message = evaluation.get('rejection_reason', 'Loan rejected')

        response_data = {
            'loan_id': loan_id,
            'customer_id': customer_id,
            'loan_approved': evaluation['approved'],
            'message': message,
            'monthly_installment': evaluation['monthly_installment'],
            'corrected_interest_rate': evaluation.get('corrected_interest_rate')
        }

        response_serializer = CreateLoanResponseSerializer(data=response_data)
        response_serializer.is_valid(raise_exception=True)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED if evaluation['approved'] else status.HTTP_200_OK
        )


class ViewLoanView(APIView):
    """
    GET /api/view-loan/<loan_id>
    View details of a specific loan
    """

    def get(self, request, loan_id):
        # Try to find in LoanApplication first (newer applications)
        try:
            loan = LoanApplication.objects.select_related('customer').get(
                loan_id=loan_id,
                approval_status='APPROVED'
            )
            loan_data = {
                'loan_id': loan.loan_id,
                'loan_amount': loan.loan_amount,
                'interest_rate': loan.interest_rate,
                'monthly_installment': loan.monthly_installment,
                'tenure': loan.tenure,
                'customer': loan.customer
            }
        except LoanApplication.DoesNotExist:
            # Try historical loans
            try:
                loan = Loan.objects.select_related('customer').get(loan_id=loan_id)
                loan_data = {
                    'loan_id': loan.loan_id,
                    'loan_amount': loan.loan_amount,
                    'interest_rate': loan.interest_rate,
                    'monthly_installment': loan.monthly_repayment,
                    'tenure': loan.tenure,
                    'customer': loan.customer
                }
            except Loan.DoesNotExist:
                return Response(
                    {'error': 'Loan not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

        serializer = ViewLoanSerializer(loan_data)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ViewLoansView(APIView):
    """
    GET /api/view-loans/<customer_id>
    View all loans for a customer
    """

    def get(self, request, customer_id):
        customer = get_object_or_404(Customer, customer_id=customer_id)

        # Get historical loans
        historical_loans = Loan.objects.filter(customer=customer)

        # Get new loan applications (approved)
        new_loans = LoanApplication.objects.filter(
            customer=customer,
            approval_status='APPROVED'
        )

        loans_data = []

        # Add historical loans
        for loan in historical_loans:
            repayments_left = max(0, loan.tenure - loan.emis_paid_on_time)
            loans_data.append({
                'loan_id': loan.loan_id,
                'loan_amount': loan.loan_amount,
                'interest_rate': loan.interest_rate,
                'monthly_installment': loan.monthly_repayment,
                'repayments_left': repayments_left
            })

        # Add new approved loans
        for loan in new_loans:
            loans_data.append({
                'loan_id': loan.loan_id,
                'loan_amount': loan.loan_amount,
                'interest_rate': loan.interest_rate,
                'monthly_installment': loan.monthly_installment,
                'repayments_left': loan.tenure  # All payments pending for new loans
            })

        serializer = ViewLoansSerializer(loans_data, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
