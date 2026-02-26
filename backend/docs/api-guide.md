# SmartBiz API Developer Guide

## Introduction

Welcome to the SmartBiz API Developer Guide. This document provides comprehensive information for developers integrating with the SmartBiz v2 API.

## Getting Started

### Base URL

| Environment | Base URL |
|-------------|----------|
| Production | `https://api.smartbiz.com/api/v1` |
| Staging | `https://api.staging.smartbiz.com/api/v1` |
| Development | `http://localhost:8000/api/v1` |

### Authentication

All API requests require authentication using JWT (JSON Web Tokens).

#### Obtaining Tokens

```bash
curl -X POST https://api.smartbiz.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "your-password"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

#### Using Tokens

Include the access token in the Authorization header:

```bash
curl -X GET https://api.smartbiz.com/api/v1/users \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

#### Refreshing Tokens

```bash
curl -X POST https://api.smartbiz.com/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
  }'
```

## Rate Limiting

API requests are rate-limited to ensure fair usage:

| Limit Type | Value |
|------------|-------|
| Requests per minute | 100 |
| Requests per hour | 1,000 |
| Burst limit | 20 per second |

### Rate Limit Headers

Every response includes rate limit information:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1704067200
```

### Handling Rate Limits

When rate limited, the API returns a 429 status code:

```json
{
  "error": "Rate limit exceeded",
  "message": "Too many requests. Please try again later.",
  "retry_after": 60
}
```

## Pagination

List endpoints support pagination with the following parameters:

| Parameter | Default | Max | Description |
|-----------|---------|-----|-------------|
| `page` | 1 | - | Page number |
| `page_size` | 20 | 100 | Items per page |

### Example

```bash
GET /api/v1/products?page=2&page_size=50
```

### Response Format

```json
{
  "items": [...],
  "total": 150,
  "page": 2,
  "page_size": 50,
  "total_pages": 3
}
```

## Error Handling

### Error Response Format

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

### HTTP Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 204 | No Content (successful deletion) |
| 400 | Bad Request - Invalid input |
| 401 | Unauthorized - Authentication required |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found |
| 409 | Conflict - Resource already exists |
| 422 | Unprocessable Entity - Validation error |
| 429 | Too Many Requests - Rate limited |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

## Common Endpoints

### Authentication

#### Login
```
POST /auth/login
```

Request body:
```json
{
  "email": "string",
  "password": "string",
  "tenant_id": "string (optional)"
}
```

#### Logout
```
POST /auth/logout
```

#### Refresh Token
```
POST /auth/refresh
```

### Users

#### List Users
```
GET /users
```

#### Create User
```
POST /users
```

#### Get User
```
GET /users/{user_id}
```

#### Update User
```
PUT /users/{user_id}
```

#### Delete User
```
DELETE /users/{user_id}
```

### Products

#### List Products
```
GET /inventory/products
```

Query parameters:
- `category` - Filter by category
- `low_stock` - Filter low stock items (boolean)
- `search` - Search by name or SKU

#### Create Product
```
POST /inventory/products
```

Request body:
```json
{
  "name": "string",
  "sku": "string",
  "description": "string",
  "category": "string",
  "price": 99.99,
  "cost": 50.00,
  "stock_quantity": 100,
  "reorder_level": 10
}
```

#### Get Product
```
GET /inventory/products/{product_id}
```

#### Update Product
```
PUT /inventory/products/{product_id}
```

### Sales

#### List Sales
```
GET /sales
```

Query parameters:
- `start_date` - Filter from date
- `end_date` - Filter to date
- `status` - Filter by status (pending, completed, voided, refunded)

#### Create Sale
```
POST /sales
```

Request body:
```json
{
  "items": [
    {
      "product_id": "uuid",
      "quantity": 2,
      "discount": 0
    }
  ],
  "payment_method": "cash",
  "customer_id": "uuid (optional)",
  "notes": "string (optional)"
}
```

#### Get Sale
```
GET /sales/{sale_id}
```

#### Void Sale
```
POST /sales/{sale_id}/void
```

### Analytics

#### Dashboard Metrics
```
GET /analytics/dashboard
```

Query parameters:
- `period` - today, week, month, quarter, year

#### Sales Trend
```
GET /analytics/sales/trend
```

Query parameters:
- `start_date` - Required
- `end_date` - Required
- `granularity` - hour, day, week, month

## Multi-Tenancy

SmartBiz supports multi-tenancy. Each tenant's data is isolated.

### Tenant Context

Include tenant context in requests:

```bash
curl -X GET https://api.smartbiz.com/api/v1/products \
  -H "Authorization: Bearer {token}" \
  -H "X-Tenant-ID: {tenant_id}"
```

### Tenant-Specific Operations

Users can only access resources within their tenant. Cross-tenant access is prevented at the API level.

## Webhooks

### Available Events

| Event | Description |
|-------|-------------|
| `sale.created` | New sale recorded |
| `sale.voided` | Sale voided |
| `product.low_stock` | Product below reorder level |
| `user.created` | New user created |
| `report.generated` | Report ready for download |

### Webhook Payload

```json
{
  "event": "sale.created",
  "timestamp": "2024-01-15T10:30:00Z",
  "tenant_id": "uuid",
  "data": {
    "id": "uuid",
    "receipt_number": "RCP-001",
    "total_amount": 150.00
  }
}
```

### Configuring Webhooks

Configure webhooks in your tenant settings or via API:

```bash
POST /api/v1/webhooks
{
  "url": "https://your-app.com/webhooks",
  "events": ["sale.created", "product.low_stock"],
  "secret": "your-webhook-secret"
}
```

## SDK and Client Libraries

### JavaScript/TypeScript

```bash
npm install @smartbiz/api-client
```

```typescript
import { SmartBizClient } from '@smartbiz/api-client';

const client = new SmartBizClient({
  baseUrl: 'https://api.smartbiz.com/api/v1',
  accessToken: 'your-token',
});

const products = await client.products.list();
```

### Python

```bash
pip install smartbiz-api
```

```python
from smartbiz import Client

client = Client(
    base_url='https://api.smartbiz.com/api/v1',
    access_token='your-token'
)

products = client.products.list()
```

## Best Practices

### 1. Token Management

- Store refresh tokens securely
- Implement token refresh logic before expiration
- Clear tokens on logout

### 2. Error Handling

- Always check HTTP status codes
- Parse error responses for detailed messages
- Implement retry logic with exponential backoff

### 3. Rate Limiting

- Respect rate limit headers
- Implement client-side throttling
- Cache responses when appropriate

### 4. Data Validation

- Validate input on client side before API calls
- Handle validation errors gracefully
- Display meaningful error messages to users

### 5. Security

- Never expose API tokens in client-side code
- Use HTTPS for all API calls
- Implement proper CORS configuration

## Support

- Documentation: https://docs.smartbiz.com
- API Status: https://status.smartbiz.com
- Support Email: api-support@smartbiz.com
- Developer Forum: https://developers.smartbiz.com/forum

## Changelog

### v2.0.0 (Current)
- Complete API rewrite with improved performance
- Multi-tenancy support
- Enhanced security with rate limiting
- Comprehensive analytics endpoints

### v1.5.0
- Added webhook support
- Improved error responses

### v1.0.0
- Initial API release
