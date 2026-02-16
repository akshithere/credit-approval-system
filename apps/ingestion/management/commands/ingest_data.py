from django.core.management.base import BaseCommand
from apps.ingestion.tasks import ingest_all_data, ingest_customer_data, ingest_loan_data


class Command(BaseCommand):
    help = 'Ingest data from Excel files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            choices=['all', 'customers', 'loans'],
            default='all',
            help='Type of data to ingest'
        )
        parser.add_argument(
            '--async',
            action='store_true',
            help='Run ingestion as async Celery task'
        )

    def handle(self, *args, **options):
        data_type = options['type']
        is_async = options['async']

        self.stdout.write(self.style.SUCCESS(f'Starting data ingestion: {data_type}'))

        if is_async:
            # Run as Celery task
            if data_type == 'all':
                task = ingest_all_data.delay()
            elif data_type == 'customers':
                task = ingest_customer_data.delay()
            else:
                task = ingest_loan_data.delay()

            self.stdout.write(
                self.style.SUCCESS(f'Task queued with ID: {task.id}')
            )
        else:
            # Run synchronously
            if data_type == 'all':
                result = ingest_all_data()
            elif data_type == 'customers':
                result = ingest_customer_data()
            else:
                result = ingest_loan_data()

            self.stdout.write(
                self.style.SUCCESS(f'Ingestion completed: {result}')
            )
