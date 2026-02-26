# SmartBiz API Documentation

## Overview

SmartBiz v2 provides a comprehensive REST API for integrating with the platform. This document covers all available endpoints, request/response formats, and best practices.

## Base URL

```
Production: https://api.smartbiz.com/api/v1
Staging:    https://api.staging.smartbiz.com/api/v1
Local:      http://localhost:8000/api/v1
```

## Authentication

### JWT Authentication

All API requests require a valid JWT token in the Authorization header:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Obtaining a Token

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your-password"
}
```

Response:
```json
{
  "access_token": "eyJhbGci...",
  "refresh_token": "eyJhbGci...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

## API Endpoints

### Authentication

#### Login
```
POST /auth/login
```

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| email | string | Yes | User email |
| password | string | Yes | User password |
| tenant_id | string | No | Tenant ID for multi-tenant |

**Response:** `200 OK`

#### Logout
```
POST /auth/logout
```

**Headers:** Requires authentication

**Response:** `200 OK`

#### Refresh Token
```
POST /auth/refresh
```

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| refresh_token | string | Yes | Refresh token |

**Response:** `200 OK`

### Users

#### List Users
```
GET /users
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| page | integer | 1 | Page number |
| page_size | integer | 20 | Items per page (max 100) |
| search | string | - | Search by name or email |

**Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "uuid",
      "email": "user@example.com",
      "first_name": "John",
      "last_name": "Doe",
      "role": "admin",
      "is_active": true,
      "created_at": "2024-01-15T10:00:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5
}
```

#### Create User
```
POST /users
```

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| email | string | Yes | User email |
| password | string | Yes | Password (min 12 chars) |
| first_name | string | Yes | First name |
| last_name | string | Yes | Last name |
| role | string | No | Role (admin, manager, cashier, viewer) |

**Response:** `201 Created`

#### Get User
```
GET /users/{user_id}
```

**Response:** `200 OK`

#### Update User
```
PUT /users/{user_id}
```

**Request Body:** (partial update supported)
| Field | Type | Description |
|-------|------|-------------|
| first_name | string | First name |
| last_name | string | Last name |
| role | string | Role |
| is_active | boolean | Active status |

**Response:** `200 OK`

#### Delete User
```
DELETE /users/{user_id}
```

**Response:** `204 No Content`

### Products/Inventory

#### List Products
```
GET /inventory/products
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| page | integer | 1 | Page number |
| page_size | integer | 20 | Items per page |
| category | string | - | Filter by category |
| low_stock | boolean | - | Filter low stock items |
| search | string | - | Search by name or SKU |

**Response:** `200 OK`

#### Create Product
```
POST /inventory/products
```

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | Yes | Product name |
| sku | string | Yes | Stock keeping unit |
| description | string | No | Description |
| category | string | No | Category |
| price | number | Yes | Selling price |
| cost | number | No | Cost price |
| stock_quantity | integer | No | Current stock |
| reorder_level | integer | No | Reorder threshold |

**Response:** `201 Created`

#### Get Product
```
GET /inventory/products/{product_id}
```

**Response:** `200 OK`

#### Update Product
```
PUT /inventory/products/{product_id}
```

**Response:** `200 OK`

#### Adjust Stock
```
POST /inventory/products/{product_id}/adjust-stock
```

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| quantity | integer | Yes | Adjustment (negative for reduction) |
| reason | string | Yes | Reason for adjustment |

**Response:** `200 OK`

### Sales

#### List Sales
```
GET /sales
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| page | integer | 1 | Page number |
| page_size | integer | 20 | Items per page |
| start_date | date | - | Filter from date |
| end_date | date | - | Filter to date |
| status | string | - | Filter by status |

**Response:** `200 OK`

#### Create Sale
```
POST /sales
```

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| items | array | Yes | Sale items |
| items[].product_id | string | Yes | Product ID |
| items[].quantity | integer | Yes | Quantity |
| items[].discount | number | No | Line discount |
| payment_method | string | Yes | cash, card, mobile_money, credit |
| customer_id | string | No | Customer ID |
| notes | string | No | Additional notes |

**Response:** `201 Created`

#### Get Sale
```
GET /sales/{sale_id}
```

**Response:** `200 OK`

#### Void Sale
```
POST /sales/{sale_id}/void
```

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| reason | string | Yes | Reason for voiding |

**Response:** `200 OK`

### Analytics

#### Dashboard Metrics
```
GET /analytics/dashboard
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| period | string | week | today, week, month, quarter, year |

**Response:** `200 OK`
```json
{
  "total_sales": 15000.00,
  "sales_count": 150,
  "average_sale": 100.00,
  "top_products": [...],
  "sales_by_payment_method": {...},
  "low_stock_products": 5
}
```

#### Sales Trend
```
GET /analytics/sales/trend
```

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| start_date | date | Yes | Start date |
| end_date | date | Yes | End date |
| granularity | string | No | hour, day, week, month |

**Response:** `200 OK`

### Financial

#### Daily Summary
```
GET /financial/summary/daily
```

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| date | date | No | Date (default: today) |

**Response:** `200 OK`

#### Revenue Report
```
GET /financial/reports/revenue
```

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| start_date | date | Yes | Start date |
| end_date | date | Yes | End date |
| format | string | No | json, csv (default: json) |

**Response:** `200 OK`

### Health

#### Basic Health Check
```
GET /health
```

**Response:** `200 OK`
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "environment": "production"
}
```

#### Readiness Probe
```
GET /health/ready
```

**Response:** `200 OK` or `503 Service Unavailable`

#### Liveness Probe
```
GET /health/live
```

**Response:** `200 OK`

#### Deep Health Check
```
GET /health/deep
```

**Response:** `200 OK`
```json
{
  "status": "healthy",
  "checks": [
    {"name": "database", "status": "healthy"},
    {"name": "redis", "status": "healthy"},
    {"name": "clickhouse", "status": "degraded"}
  ]
}
```

## Error Responses

All errors follow a consistent format:

```json
{
  "error": "ValidationError",
  "message": "Invalid input data",
  "details": {
    "email": ["Invalid email format"]
  }
}
```

### Common Error Codes

| Code | Error | Description |
|------|-------|-------------|
| 400 | BadRequest | Invalid request format |
| 401 | Unauthorized | Authentication required |
| 403 | Forbidden | Insufficient permissions |
| 404 | NotFound | Resource not found |
| 409 | Conflict | Resource already exists |
| 422 | ValidationError | Validation failed |
| 429 | RateLimited | Rate limit exceeded |
| 500 | InternalError | Server error |
| 503 | ServiceUnavailable | Service unavailable |

## Rate Limiting

Rate limits are applied per IP/API key:

| Limit | Value |
|-------|-------|
| Requests per minute | 100 |
| Requests per hour | 1,000 |
| Burst limit | 20/sec |

Rate limit headers are included in every response:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1704067200
```

## Pagination

List endpoints support cursor-based pagination:

**Request:**
```
GET /users?page=2&page_size=50
```

**Response:**
```json
{
  "items": [...],
  "total": 200,
  "page": 2,
  "page_size": 50,
  "total_pages": 4
}
```

## Filtering and Sorting

### Filtering
```
GET /products?category=electronics&low_stock=true
```

### Sorting
```
GET /products?sort=name&order=asc
```

### Search
```
GET /products?search=laptop
```

## Webhooks

Configure webhooks to receive real-time notifications:

### Events

| Event | Description |
|-------|-------------|
| sale.created | New sale recorded |
| sale.voided | Sale voided |
| product.low_stock | Product below reorder level |
| user.created | New user created |

### Webhook Payload
```json
{
  "event": "sale.created",
  "timestamp": "2024-01-15T10:30:00Z",
  "tenant_id": "uuid",
  "data": {
    "id": "uuid",
    "total_amount": 150.00
  },
  "signature": "sha256=..."
}
```

## SDK Examples

### JavaScript/TypeScript
```typescript
import { SmartBizClient } from '@smartbiz/api-client';

const client = new SmartBizClient({
  baseUrl: 'https://api.smartbiz.com/api/v1',
  accessToken: 'your-token',
});

// List products
const products = await client.products.list({ page: 1 });

// Create sale
const sale = await client.sales.create({
  items: [{ product_id: 'uuid', quantity: 2 }],
  payment_method: 'cash',
});
```

### Python
```python
from smartbiz import Client

client = Client(
    base_url='https://api.smartbiz.com/api/v1',
    access_token='your-token'
)

# List products
products = client.products.list(page=1)

# Create sale
sale = client.sales.create(
    items=[{'product_id': 'uuid', 'quantity': 2}],
    payment_method='cash'
)
```

## Support

- **Documentation**: https://docs.smartbiz.com
- **API Status**: https://status.smartbiz.com
- **Support**: api-support@smartbiz.com
