import os
import pandas as pd
from celery import shared_task
from django.conf import settings
from django.db import transaction
from apps.customers.models import Customer
from apps.loans.models import Loan
from .utils import parse_date, parse_decimal, parse_int


@shared_task(bind=True, max_retries=3)
def ingest_customer_data(self):
    """
    Ingest customer data from Excel file
    Expected columns: customer_id, first_name, last_name, phone_number,
                      monthly_salary, approved_limit, current_debt
    """
    try:
        file_path = os.path.join(settings.DATA_DIR, 'customer_data.xlsx')

        if not os.path.exists(file_path):
            return {
                'status': 'error',
                'message': f'File not found: {file_path}'
            }

        # Read Excel file
        df = pd.read_excel(file_path)

        # Column mapping (handle different naming conventions)
        column_mapping = {
            'Customer ID': 'customer_id',
            'customer_id': 'customer_id',
            'First Name': 'first_name',
            'first_name': 'first_name',
            'Last Name': 'last_name',
            'last_name': 'last_name',
            'Phone Number': 'phone_number',
            'phone_number': 'phone_number',
            'Monthly Salary': 'monthly_salary',
            'monthly_salary': 'monthly_salary',
            'Approved Limit': 'approved_limit',
            'approved_limit': 'approved_limit',
            'Current Debt': 'current_debt',
            'current_debt': 'current_debt',
        }

        df = df.rename(columns=column_mapping)

        customers_created = 0
        customers_updated = 0
        errors = []

        for index, row in df.iterrows():
            try:
                with transaction.atomic():
                    customer_id = parse_int(row.get('customer_id'))

                    if not customer_id:
                        errors.append(f"Row {index}: Invalid customer_id")
                        continue

                    customer_data = {
                        'first_name': str(row.get('first_name', '')),
                        'last_name': str(row.get('last_name', '')),
                        'phone_number': str(row.get('phone_number', '')),
                        'monthly_salary': parse_decimal(row.get('monthly_salary')),
                        'approved_limit': parse_decimal(row.get('approved_limit')),
                        'current_debt': parse_decimal(row.get('current_debt', 0)),
                    }

                    customer, created = Customer.objects.update_or_create(
                        customer_id=customer_id,
                        defaults=customer_data
                    )

                    if created:
                        customers_created += 1
                    else:
                        customers_updated += 1

            except Exception as e:
                errors.append(f"Row {index}: {str(e)}")

        return {
            'status': 'success',
            'customers_created': customers_created,
            'customers_updated': customers_updated,
            'total_rows': len(df),
            'errors': errors[:10] if errors else []
        }

    except Exception as e:
        # Retry on failure
        raise self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3)
def ingest_loan_data(self):
    """
    Ingest loan data from Excel file
    Expected columns: customer_id, loan_id, loan_amount, tenure, interest_rate,
                      monthly_repayment, EMIs_paid_on_time, start_date, end_date
    """
    try:
        file_path = os.path.join(settings.DATA_DIR, 'loan_data.xlsx')

        if not os.path.exists(file_path):
            return {
                'status': 'error',
                'message': f'File not found: {file_path}'
            }

        # Read Excel file
        df = pd.read_excel(file_path)

        # Column mapping
        column_mapping = {
            'Customer ID': 'customer_id',
            'customer_id': 'customer_id',
            'Loan ID': 'loan_id',
            'loan_id': 'loan_id',
            'Loan Amount': 'loan_amount',
            'loan_amount': 'loan_amount',
            'Tenure': 'tenure',
            'tenure': 'tenure',
            'Interest Rate': 'interest_rate',
            'interest_rate': 'interest_rate',
            'Monthly payment': 'monthly_repayment',
            'Monthly Repayment': 'monthly_repayment',
            'monthly_repayment': 'monthly_repayment',
            'EMIs paid on Time': 'emis_paid_on_time',
            'EMIs_paid_on_time': 'emis_paid_on_time',
            'emis_paid_on_time': 'emis_paid_on_time',
            'Date of Approval': 'start_date',
            'Start Date': 'start_date',
            'start_date': 'start_date',
            'End Date': 'end_date',
            'end_date': 'end_date',
        }

        df = df.rename(columns=column_mapping)

        loans_created = 0
        loans_updated = 0
        errors = []

        for index, row in df.iterrows():
            try:
                with transaction.atomic():
                    customer_id = parse_int(row.get('customer_id'))
                    loan_id = parse_int(row.get('loan_id'))

                    if not customer_id or not loan_id:
                        errors.append(f"Row {index}: Invalid customer_id or loan_id")
                        continue

                    # Get customer
                    try:
                        customer = Customer.objects.get(customer_id=customer_id)
                    except Customer.DoesNotExist:
                        errors.append(f"Row {index}: Customer {customer_id} not found")
                        continue

                    loan_data = {
                        'customer': customer,
                        'loan_amount': parse_decimal(row.get('loan_amount')),
                        'tenure': parse_int(row.get('tenure')),
                        'interest_rate': parse_decimal(row.get('interest_rate')),
                        'monthly_repayment': parse_decimal(row.get('monthly_repayment')),
                        'emis_paid_on_time': parse_int(row.get('emis_paid_on_time', 0)),
                        'start_date': parse_date(row.get('start_date')),
                        'end_date': parse_date(row.get('end_date')),
                    }

                    # Validate dates
                    if not loan_data['start_date'] or not loan_data['end_date']:
                        errors.append(f"Row {index}: Invalid dates")
                        continue

                    loan, created = Loan.objects.update_or_create(
                        loan_id=loan_id,
                        defaults=loan_data
                    )

                    if created:
                        loans_created += 1
                    else:
                        loans_updated += 1

            except Exception as e:
                errors.append(f"Row {index}: {str(e)}")

        # Update current_debt for all customers
        update_customer_debts()

        return {
            'status': 'success',
            'loans_created': loans_created,
            'loans_updated': loans_updated,
            'total_rows': len(df),
            'errors': errors[:10] if errors else []
        }

    except Exception as e:
        # Retry on failure
        raise self.retry(exc=e, countdown=60)


def update_customer_debts():
    """Update current_debt for all customers based on active loans"""
    from django.utils import timezone
    from django.db.models import Sum

    today = timezone.now().date()

    for customer in Customer.objects.all():
        # Get active loans
        active_loans = Loan.objects.filter(
            customer=customer,
            end_date__gte=today
        )

        # Calculate remaining debt (sum of remaining EMIs)
        total_debt = 0
        for loan in active_loans:
            # Calculate months remaining
            months_remaining = loan.tenure - loan.emis_paid_on_time
            if months_remaining > 0:
                total_debt += loan.monthly_repayment * months_remaining

        customer.current_debt = total_debt
        customer.save(update_fields=['current_debt'])


@shared_task
def ingest_all_data():
    """
    Master task to ingest all data in sequence
    """
    # First ingest customers, then loans
    customer_result = ingest_customer_data()
    loan_result = ingest_loan_data()

    return {
        'customer_ingestion': customer_result,
        'loan_ingestion': loan_result
    }
