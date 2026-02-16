from django.contrib import admin
from .models import Loan, LoanApplication


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ['loan_id', 'customer', 'loan_amount', 'tenure', 'interest_rate', 'start_date', 'end_date', 'is_active']
    search_fields = ['loan_id', 'customer__first_name', 'customer__last_name']
    list_filter = ['start_date', 'end_date']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(LoanApplication)
class LoanApplicationAdmin(admin.ModelAdmin):
    list_display = ['loan_id', 'customer', 'loan_amount', 'tenure', 'interest_rate', 'approval_status', 'credit_score', 'created_at']
    search_fields = ['loan_id', 'customer__first_name', 'customer__last_name']
    list_filter = ['approval_status', 'created_at']
    readonly_fields = ['created_at', 'updated_at']
