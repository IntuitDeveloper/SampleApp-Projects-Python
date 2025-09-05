import requests
import json
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class QuickBooksService:
    """Service for handling QuickBooks API interactions"""

    BASE_URL = 'https://quickbooks.api.intuit.com'

    def __init__(self, auth_header: str, realm_id: str):
        self.auth_header = auth_header
        self.realm_id = realm_id

    def _get_headers(self, content_type: str = 'application/json') -> Dict[str, str]:
        """Get common headers for QuickBooks API requests, dynamically set Content-Type"""
        return {
            'Authorization': self.auth_header,
            'Accept': 'application/json',
            'Content-Type': content_type
        }

    def _make_request(self, endpoint: str, content_type: str, method: str = "POST", data: Optional[str] = None) -> Dict:
        """
        Make a request to QuickBooks API

        Args:
            endpoint: API endpoint
            content_type: Content-Type header value
            method: HTTP method
            data: Request data

        Returns:
            Dict containing API response
        """
        url = f'{self.BASE_URL}{endpoint}'
        try:
            response = requests.request(
                method,
                url,
                headers=self._get_headers(content_type),
                data=data
            )
            response.raise_for_status()
            return json.loads(response.text)
        except requests.exceptions.RequestException as e:
            logger.error(f"QuickBooks API request failed: {str(e)}")
            raise

    def get_customers(self) -> Dict[str, str]:
        """
        Fetch customers from QuickBooks

        Returns:
            Dict mapping customer IDs to their fully qualified names
        """
        try:
            endpoint = f'/v3/company/{self.realm_id}/query'
            query = "Select * from Customer where Job = false"

            data = self._make_request(endpoint, "application/text", data=query)
            customers = data['QueryResponse']['Customer']

            return {
                customer['Id']: customer['FullyQualifiedName']
                for customer in customers
                if 'Id' in customer
            }
        except Exception as e:
            logger.error(f"Error fetching customers: {str(e)}")
            raise

    def get_customer_names(self) -> List[str]:
        """
        Get list of customer names

        Returns:
            List of customer names
        """
        customers = self.get_customers()
        return list(customers.values())

    def get_projects(self) -> Dict[str, str]:
        """
        Fetch projects from QuickBooks

        Returns:
            projects
        """
        try:
            endpoint = f'https://qb.api.intuit.com/graphql'
            query = "{\"query\":\"query projectManagementProjects(\\n  $first: PositiveInt!,\\n  $after: String,\\n  $filter: ProjectManagement_ProjectFilter!,\\n  $orderBy: [ProjectManagement_OrderBy!]\\n) {\\n  projectManagementProjects(\\n    first: $first,\\n    after: $after,\\n    filter: $filter,\\n    orderBy: $orderBy\\n  ) {\\n    edges {\\n      node {\\n        id,\\n        name,\\n        description,\\n        type,\\n        status,\\n        startDate,\\n        completedDate,\\n        dueDate,\\n        assignee{\\n            id\\n        },\\n        priority,\\n        customer{\\n            id\\n        },\\n        account{\\n            id\\n        }\\n    addresses {\\n            streetAddressLine1,\\n            streetAddressLine2,\\n            streetAddressLine3\\n            state,\\n            postalCode\\n        }   \\n      }\\n    }\\n     pageInfo {\\n      hasNextPage\\n      hasPreviousPage\\n      startCursor\\n      endCursor\\n    }\\n  }\\n}\\n\",\"variables\":{\"first\":4,\"filter\":{\"status\":{\"equals\":null}},\"orderBy\":[\"DUE_DATE_DESC\"]}}"

            data = self._make_request(endpoint, data=query)
            projects = data['data']['projectManagementProjects']

            return {
                edges['node']['id']: edges['node']['name']
                for edges in projects['edges']
                if 'id' in edges['node']
            }
        except Exception as e:
            logger.error(f"Error fetching projects: {str(e)}")
            raise

    def get_project_names(self) -> List[str]:
        """
        Get list of project names

        Returns:
            List of project names
        """
        projects = self.get_projects()
        return list(projects.values())

    def create_invoice(self, customer_id: str, amount: float, description: str, project_id: str) -> Dict[str, str]:
        """
        Create an invoice in QuickBooks

        Returns:
            created invoice details
        """
        try:
            endpoint = f'/v3/company/{self.realm_id}/invoice?minorversion=75'
            invoice_data = {
                "CustomerRef": {
                    "value": customer_id
                },
                "CurrencyRef": {
                    "value": "USD"
                },
                "Line": [
                    {
                        "Id": "1",
                        "LineNum": 1,
                        "Amount": amount,
                        "Description": description,
                        "DetailType": "SalesItemLineDetail",
                        "SalesItemLineDetail": {
                            "ItemRef": {
                                "value": "1"
                            },
                            "UnitPrice": 199,
                            "Qty": 1,
                            "ItemAccountRef": {
                                "name": "Sales"
                            },
                            "TaxCodeRef": {
                                "value": "NON"
                            }
                        }
                    }
                ],
                "ProjectRef": {
                    "value": project_id
                }
            }
            invoice_data = json.dumps(invoice_data)

            data = self._make_request(
                endpoint, "application/json", "POST", data=invoice_data)
            return data
        except Exception as e:
            logger.error(f"Error creating invoice: {str(e)}")
            raise
