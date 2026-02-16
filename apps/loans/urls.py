from django.urls import path
from .views import (
    RegisterCustomerView,
    CheckEligibilityView,
    CreateLoanView,
    ViewLoanView,
    ViewLoansView
)
from .health_views import HealthCheckView, APIInfoView

urlpatterns = [
    path('', APIInfoView.as_view(), name='api-info'),
    path('health', HealthCheckView.as_view(), name='health-check'),
    path('register', RegisterCustomerView.as_view(), name='register'),
    path('check-eligibility', CheckEligibilityView.as_view(), name='check-eligibility'),
    path('create-loan', CreateLoanView.as_view(), name='create-loan'),
    path('view-loan/<int:loan_id>', ViewLoanView.as_view(), name='view-loan'),
    path('view-loans/<int:customer_id>', ViewLoansView.as_view(), name='view-loans'),
]
