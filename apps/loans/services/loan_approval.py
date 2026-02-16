from decimal import Decimal
from .credit_score import CreditScoreCalculator
from apps.loans.models import Loan


class LoanApprovalService:
    """
    Business logic for loan approval
    Rules:
    - Score > 50: Approve
    - 30 < Score <= 50: Approve only if interest_rate > 12%
    - 10 < Score <= 30: Approve only if interest_rate > 16%
    - Score <= 10: Reject
    - If sum of all current EMIs > 50% of monthly salary: Reject
    """

    def __init__(self, customer):
        self.customer = customer
        self.calculator = CreditScoreCalculator(customer)

    def evaluate_loan(self, loan_amount, tenure, interest_rate):
        """
        Evaluate loan application and return approval decision
        Returns dict with:
        - approved: bool
        - credit_score: int
        - corrected_interest_rate: float (if rate needs correction)
        - monthly_installment: float
        - rejection_reason: str (if rejected)
        """
        credit_score = self.calculator.calculate()

        # Calculate monthly installment using compound interest
        monthly_installment = self._calculate_emi(
            loan_amount, interest_rate, tenure
        )

        # Check if total EMIs exceed 50% of salary
        total_monthly_emi = self._calculate_total_monthly_emi()
        total_monthly_emi += monthly_installment

        if total_monthly_emi > (self.customer.monthly_salary * Decimal('0.5')):
            return {
                'approved': False,
                'credit_score': credit_score,
                'corrected_interest_rate': None,
                'monthly_installment': float(monthly_installment),
                'rejection_reason': 'Total EMIs exceed 50% of monthly salary'
            }

        # Determine approval based on credit score
        approval_result = self._check_approval_rules(
            credit_score, interest_rate
        )

        return {
            'approved': approval_result['approved'],
            'credit_score': credit_score,
            'corrected_interest_rate': approval_result.get('corrected_interest_rate'),
            'monthly_installment': float(monthly_installment),
            'rejection_reason': approval_result.get('rejection_reason'),
        }

    def _check_approval_rules(self, credit_score, interest_rate):
        """Apply business rules based on credit score"""

        if credit_score > 50:
            return {'approved': True}

        elif 30 < credit_score <= 50:
            if interest_rate > 12:
                return {'approved': True}
            else:
                return {
                    'approved': True,
                    'corrected_interest_rate': 12.0,
                }

        elif 10 < credit_score <= 30:
            if interest_rate > 16:
                return {'approved': True}
            else:
                return {
                    'approved': True,
                    'corrected_interest_rate': 16.0,
                }

        else:  # credit_score <= 10
            return {
                'approved': False,
                'rejection_reason': 'Credit score too low (score <= 10)'
            }

    def _calculate_emi(self, principal, annual_interest_rate, tenure_months):
        """
        Calculate EMI using compound interest formula
        EMI = P × r × (1 + r)^n / ((1 + r)^n - 1)
        Where:
        - P = Principal loan amount
        - r = Monthly interest rate (annual rate / 12 / 100)
        - n = Tenure in months
        """
        principal = Decimal(str(principal))
        annual_interest_rate = Decimal(str(annual_interest_rate))
        tenure_months = int(tenure_months)

        if annual_interest_rate == 0:
            return principal / tenure_months

        # Convert annual interest rate to monthly rate
        monthly_rate = annual_interest_rate / Decimal('12') / Decimal('100')

        # Calculate EMI using compound interest formula
        numerator = principal * monthly_rate * ((1 + monthly_rate) ** tenure_months)
        denominator = ((1 + monthly_rate) ** tenure_months) - 1

        emi = numerator / denominator

        return round(emi, 2)

    def _calculate_total_monthly_emi(self):
        """Calculate sum of all current monthly EMIs"""
        # Get all active loans (where end_date >= today)
        from django.utils import timezone
        today = timezone.now().date()

        active_loans = Loan.objects.filter(
            customer=self.customer,
            end_date__gte=today
        )

        total_emi = sum(
            loan.monthly_repayment for loan in active_loans
        )

        return Decimal(str(total_emi))

    def check_eligibility(self, loan_amount, tenure):
        """
        Check eligibility and return suggested interest rates
        Used by the /check-eligibility endpoint
        """
        credit_score = self.calculator.calculate()

        # Determine base interest rate based on credit score
        if credit_score > 50:
            base_interest_rate = 10.0
        elif 30 < credit_score <= 50:
            base_interest_rate = 12.0
        elif 10 < credit_score <= 30:
            base_interest_rate = 16.0
        else:
            base_interest_rate = None

        if base_interest_rate is None:
            return {
                'customer_id': self.customer.customer_id,
                'approved': False,
                'credit_score': credit_score,
                'interest_rate': None,
                'monthly_installment': None,
                'message': 'Credit score too low for loan approval'
            }

        # Calculate EMI with base interest rate
        monthly_installment = self._calculate_emi(
            loan_amount, base_interest_rate, tenure
        )

        # Check if total EMIs would exceed 50% of salary
        total_monthly_emi = self._calculate_total_monthly_emi()
        total_monthly_emi += monthly_installment

        approved = total_monthly_emi <= (self.customer.monthly_salary * Decimal('0.5'))

        return {
            'customer_id': self.customer.customer_id,
            'approved': approved,
            'credit_score': credit_score,
            'interest_rate': base_interest_rate,
            'monthly_installment': float(monthly_installment),
            'message': 'Approved' if approved else 'Total EMIs exceed 50% of monthly salary'
        }
