from django.contrib import admin
from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'full_name', 'phone_number', 'monthly_salary', 'approved_limit', 'current_debt']
    search_fields = ['customer_id', 'first_name', 'last_name', 'phone_number']
    list_filter = ['created_at']
    readonly_fields = ['created_at', 'updated_at']
