from datetime import datetime
from decimal import Decimal
from django.db.models import Sum, Count, Q
from apps.loans.models import Loan


class CreditScoreCalculator:
    """
    Calculate credit score based on historical loan data
    Score breakdown (out of 100):
    - Past loans paid on time: 40 points
    - Number of loans taken: 20 points
    - Loan activity in current year: 20 points
    - Loan approved volume: 20 points
    """

    def __init__(self, customer):
        self.customer = customer
        self.loans = Loan.objects.filter(customer=customer)

    def calculate(self):
        """Calculate total credit score"""
        # If current debt exceeds approved limit, credit score is 0
        if self.customer.current_debt > self.customer.approved_limit:
            return 0

        score = 0
        score += self._calculate_payment_history_score()  # 40 points
        score += self._calculate_loan_count_score()       # 20 points
        score += self._calculate_current_year_activity()  # 20 points
        score += self._calculate_loan_volume_score()      # 20 points

        return min(100, max(0, int(score)))

    def _calculate_payment_history_score(self):
        """
        Calculate score based on EMIs paid on time
        Maximum: 40 points
        """
        if not self.loans.exists():
            return 0

        total_emis = 0
        paid_on_time = 0

        for loan in self.loans:
            total_emis += loan.tenure
            paid_on_time += loan.emis_paid_on_time

        if total_emis == 0:
            return 0

        payment_ratio = (paid_on_time / total_emis) * 100
        score = (payment_ratio / 100) * 40

        return score

    def _calculate_loan_count_score(self):
        """
        Calculate score based on number of loans
        Maximum: 20 points
        More loans show experience but too many might be risky
        Optimal range: 2-5 loans
        """
        loan_count = self.loans.count()

        if loan_count == 0:
            return 0
        elif loan_count == 1:
            return 10
        elif 2 <= loan_count <= 5:
            return 20
        elif 6 <= loan_count <= 10:
            return 15
        else:  # More than 10 loans
            return 10

    def _calculate_current_year_activity(self):
        """
        Calculate score based on loan activity in current year
        Maximum: 20 points
        """
        current_year = datetime.now().year

        # Loans that started or are active in current year
        current_year_loans = self.loans.filter(
            Q(start_date__year=current_year) | Q(end_date__year=current_year)
        )

        loan_count = current_year_loans.count()

        if loan_count == 0:
            return 5  # Some points for being inactive (not necessarily bad)
        elif loan_count == 1:
            return 20
        elif loan_count == 2:
            return 15
        else:  # 3 or more loans in current year
            return 10  # Too many loans in one year might be risky

    def _calculate_loan_volume_score(self):
        """
        Calculate score based on total loan volume vs approved limit
        Maximum: 20 points
        Shows responsible borrowing within limits
        """
        if self.customer.approved_limit == 0:
            return 0

        # Sum of all loan amounts
        total_loan_amount = self.loans.aggregate(
            total=Sum('loan_amount')
        )['total'] or Decimal('0')

        if total_loan_amount == 0:
            return 0

        # Calculate ratio of total borrowed vs approved limit
        # Optimal: 30-70% of approved limit used
        ratio = float(total_loan_amount / self.customer.approved_limit)

        if ratio < 0.1:  # Too little usage
            return 5
        elif 0.1 <= ratio < 0.3:
            return 15
        elif 0.3 <= ratio <= 0.7:  # Optimal range
            return 20
        elif 0.7 < ratio <= 1.0:
            return 15
        else:  # Borrowed more than approved limit
            return 5

    def get_detailed_breakdown(self):
        """Get detailed breakdown of credit score components"""
        return {
            'total_score': self.calculate(),
            'payment_history_score': round(self._calculate_payment_history_score(), 2),
            'loan_count_score': round(self._calculate_loan_count_score(), 2),
            'current_year_activity_score': round(self._calculate_current_year_activity(), 2),
            'loan_volume_score': round(self._calculate_loan_volume_score(), 2),
            'total_loans': self.loans.count(),
            'current_debt': float(self.customer.current_debt),
            'approved_limit': float(self.customer.approved_limit),
        }
