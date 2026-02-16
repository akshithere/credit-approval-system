# Credit Approval System

A backend system for credit approval and loan management built with Django 4+, Django Rest Framework, PostgreSQL, Celery, and Redis.

## Features

- Customer registration and management
- Automated data ingestion from Excel files using Celery background workers
- Credit score calculation based on historical loan data
- Loan eligibility checking
- Loan application processing with intelligent approval rules
- RESTful API endpoints for all operations
- Fully containerized with Docker

## Tech Stack

- **Backend Framework**: Django 4.2+
- **API Framework**: Django Rest Framework
- **Database**: PostgreSQL 15
- **Task Queue**: Celery with Redis broker
- **Containerization**: Docker & Docker Compose
- **Data Processing**: Pandas

## Database Schema

### Customer Model
- `customer_id`: Unique identifier
- `first_name`, `last_name`: Customer name
- `phone_number`: Contact number
- `monthly_salary`: Monthly income
- `approved_limit`: Credit limit (36x monthly salary)
- `current_debt`: Current outstanding debt

### Loan Model (Historical Data)
- `loan_id`: Unique loan identifier
- `customer`: Foreign key to Customer
- `loan_amount`: Principal amount
- `tenure`: Loan duration in months
- `interest_rate`: Annual interest rate
- `monthly_repayment`: EMI amount
- `emis_paid_on_time`: Number of on-time payments
- `start_date`, `end_date`: Loan period

### LoanApplication Model (New Applications)
- `loan_id`: Unique application identifier
- `customer`: Foreign key to Customer
- `loan_amount`, `tenure`, `interest_rate`: Loan terms
- `monthly_installment`: Calculated EMI
- `approval_status`: PENDING/APPROVED/REJECTED
- `credit_score`: Calculated credit score (0-100)
- `corrected_interest_rate`: Adjusted rate if needed

## Credit Score Algorithm

Credit score is calculated out of 100 based on:

1. **Payment History (40 points)**: Percentage of EMIs paid on time
2. **Loan Count (20 points)**: Number of loans taken (optimal: 2-5)
3. **Current Year Activity (20 points)**: Loan activity in current year
4. **Loan Volume (20 points)**: Total borrowed vs approved limit ratio

**Special Rules**:
- If `current_debt > approved_limit`: Score = 0
- Optimal loan volume: 30-70% of approved limit

## Loan Approval Rules

| Credit Score | Approval Rule |
|--------------|---------------|
| > 50 | Approve at requested rate |
| 31-50 | Approve if rate > 12%, else correct to 12% |
| 11-30 | Approve if rate > 16%, else correct to 16% |
| ≤ 10 | Reject |

**Additional Rules**:
- Reject if total EMIs > 50% of monthly salary
- Reject if current debt exceeds approved limit

## EMI Calculation

Uses compound interest formula:

```
EMI = P × r × (1 + r)^n / ((1 + r)^n - 1)

Where:
- P = Principal loan amount
- r = Monthly interest rate (annual_rate / 12 / 100)
- n = Tenure in months
```

## Setup and Installation

### Prerequisites
- Docker
- Docker Compose

### Quick Start

1. **Clone the repository**
```bash
cd /path/to/credit_approval_system
```

2. **Build and start containers**
```bash
docker-compose up --build
```

This will:
- Start PostgreSQL database
- Start Redis server
- Start Django web server (port 8000)
- Start Celery worker for background tasks
- Start Celery beat for scheduled tasks
- Run migrations automatically

3. **Access the application**
- API: http://localhost:8000/api/
- Admin: http://localhost:8000/admin/

### Initial Data Ingestion

To ingest the Excel files:

```bash
# Access Django shell in container
docker-compose exec web python manage.py shell

# Run ingestion task
from apps.ingestion.tasks import ingest_all_data
result = ingest_all_data.delay()
```

Or using Celery directly:

```bash
docker-compose exec celery_worker celery -A config call apps.ingestion.tasks.ingest_all_data
```

## API Endpoints

### 1. Register Customer
**POST** `/api/register`

```json
{
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "monthly_income": 50000,
  "phone_number": "9876543210"
}
```

**Response**:
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 30,
  "monthly_income": 50000.0,
  "approved_limit": 1800000.0,
  "phone_number": "9876543210"
}
```

### 2. Check Eligibility
**POST** `/api/check-eligibility`

```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "tenure": 12
}
```

**Response**:
```json
{
  "customer_id": 1,
  "approved": true,
  "credit_score": 75,
  "interest_rate": 10.0,
  "monthly_installment": 43957.12,
  "message": "Approved"
}
```

### 3. Create Loan
**POST** `/api/create-loan`

```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "tenure": 12,
  "interest_rate": 10.5
}
```

**Response**:
```json
{
  "loan_id": 100,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Loan approved successfully",
  "monthly_installment": 44028.75,
  "corrected_interest_rate": null
}
```

### 4. View Loan Details
**GET** `/api/view-loan/<loan_id>`

**Response**:
```json
{
  "loan_id": 100,
  "customer": {
    "customer_id": 1,
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "9876543210"
  },
  "loan_amount": 500000.0,
  "interest_rate": 10.5,
  "monthly_installment": 44028.75,
  "tenure": 12
}
```

### 5. View Customer Loans
**GET** `/api/view-loans/<customer_id>`

**Response**:
```json
[
  {
    "loan_id": 100,
    "loan_amount": 500000.0,
    "interest_rate": 10.5,
    "monthly_installment": 44028.75,
    "repayments_left": 12
  }
]
```

## Development

### Project Structure

1. **Separation of Concerns**
   - Models: Data structure only
   - Serializers: Data validation and transformation
   - Services: Business logic
   - Views: HTTP request/response handling

2. **Service Layer Pattern**
   - `CreditScoreCalculator`: Encapsulates credit scoring logic
   - `LoanApprovalService`: Handles loan approval business rules

3. **Background Tasks**
   - Data ingestion runs asynchronously
   - Celery tasks are idempotent and retriable

### Running Tests

```bash
docker-compose exec web python manage.py test
```

### Creating Superuser

```bash
docker-compose exec web python manage.py createsuperuser
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f web
docker-compose logs -f celery_worker
```

### Database Migrations

```bash
# Create migrations
docker-compose exec web python manage.py makemigrations

# Apply migrations
docker-compose exec web python manage.py migrate
```

## Stopping the Application

```bash
docker-compose down

# Remove volumes
docker-compose down -v
```

## Troubleshooting

### Port Already in Use
If port 8000 is already in use:
```bash
# Change port in docker-compose.yml
ports:
  - "8001:8000"  # Use 8001 instead
```

### Database Connection Issues
```bash
# Check if PostgreSQL is running
docker-compose ps

# Restart database
docker-compose restart db
```

### Celery Tasks Not Running
```bash
# Check Celery worker logs
docker-compose logs celery_worker

# Restart Celery
docker-compose restart celery_worker
```

## License

MIT License
