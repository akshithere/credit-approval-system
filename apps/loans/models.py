from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.customers.models import Customer


class Loan(models.Model):
    """Historical loan data for credit score calculation"""

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='loans'
    )

    loan_id = models.IntegerField(unique=True, db_index=True)

    loan_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    tenure = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(120)],
        help_text="Loan tenure in months"
    )

    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    monthly_repayment = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    emis_paid_on_time = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )

    start_date = models.DateField()
    end_date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'loans'
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['customer', 'start_date']),
            models.Index(fields=['loan_id']),
        ]

    def __str__(self):
        return f"Loan {self.loan_id} - {self.customer.full_name}"

    @property
    def is_active(self):
        """Check if loan is currently active"""
        from django.utils import timezone
        today = timezone.now().date()
        return self.start_date <= today <= self.end_date

    @property
    def payment_ratio(self):
        """Calculate EMIs paid on time ratio"""
        if self.tenure == 0:
            return 0
        return (self.emis_paid_on_time / self.tenure) * 100


class LoanApplication(models.Model):
    """New loan application requests"""

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='loan_applications'
    )

    loan_id = models.IntegerField(unique=True, db_index=True)

    loan_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    tenure = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(120)],
        help_text="Requested tenure in months"
    )

    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    corrected_interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    monthly_installment = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    approval_status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    credit_score = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    rejection_reason = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'loan_applications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', 'approval_status']),
            models.Index(fields=['loan_id']),
        ]

    def __str__(self):
        return f"Application {self.loan_id} - {self.customer.full_name} ({self.approval_status})"
