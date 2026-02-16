from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import connection
from django.core.cache import cache


class HealthCheckView(APIView):
    """
    GET /api/health
    Health check endpoint for monitoring
    """

    def get(self, request):
        health_status = {
            'status': 'healthy',
            'database': self._check_database(),
            'cache': self._check_cache(),
        }

        # Determine overall status
        if health_status['database'] == 'down' or health_status['cache'] == 'down':
            health_status['status'] = 'unhealthy'
            return Response(health_status, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response(health_status, status=status.HTTP_200_OK)

    def _check_database(self):
        """Check database connectivity"""
        try:
            connection.ensure_connection()
            return 'up'
        except Exception:
            return 'down'

    def _check_cache(self):
        """Check Redis/cache connectivity"""
        try:
            cache.set('health_check', 'ok', 10)
            if cache.get('health_check') == 'ok':
                return 'up'
            return 'down'
        except Exception:
            return 'down'


class APIInfoView(APIView):
    """
    GET /api/
    API documentation and endpoint listing
    """

    def get(self, request):
        return Response({
            'name': 'Credit Approval System API',
            'version': '1.0.0',
            'endpoints': {
                'register': {
                    'url': '/api/register',
                    'method': 'POST',
                    'description': 'Register a new customer'
                },
                'check_eligibility': {
                    'url': '/api/check-eligibility',
                    'method': 'POST',
                    'description': 'Check loan eligibility for a customer'
                },
                'create_loan': {
                    'url': '/api/create-loan',
                    'method': 'POST',
                    'description': 'Create a new loan application'
                },
                'view_loan': {
                    'url': '/api/view-loan/<loan_id>',
                    'method': 'GET',
                    'description': 'View details of a specific loan'
                },
                'view_loans': {
                    'url': '/api/view-loans/<customer_id>',
                    'method': 'GET',
                    'description': 'View all loans for a customer'
                },
                'health': {
                    'url': '/api/health',
                    'method': 'GET',
                    'description': 'Health check endpoint'
                }
            }
        })
