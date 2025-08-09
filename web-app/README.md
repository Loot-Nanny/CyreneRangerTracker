# Cyrene Ranger Tracker - Web Application

This directory contains the deployment scripts and infrastructure for the Cyrene Ranger Tracker web application.

## 🏗️ Architecture

The web application consists of three main components:

1. **Lambda & API Gateway** (`deploy_lambda.py`)
   - DynamoDB table for storing ranger kill times
   - Lambda function for API endpoints
   - API Gateway for HTTP access

2. **Website Infrastructure** (`deploy_website.py`)
   - S3 bucket for static website hosting
   - CloudFront distribution for CDN
   - SSL certificate for custom domain
   - Custom domain: `rangers.lootnanny.com`

3. **Desktop Application Integration**
   - Desktop app connects to the web API
   - Real-time synchronization of kill times
   - Global kill tracking vs player kill tracking

## 📁 Files

### Deployment Scripts

- **`deploy_lambda.py`** - Deploy Lambda function, API Gateway, and DynamoDB
- **`deploy_website.py`** - Deploy S3 bucket, CloudFront, and SSL certificate
- **`cleanup.py`** - Clean up all resources or specific components
- **`status.py`** - Check the status of all deployed resources

### Helper Scripts

- **`monitor_deployment.py`** - Monitor deployment progress
- **`test_website.py`** - Test website accessibility
- **`upload_website.py`** - Upload website content to S3
- **`get_dns_info.py`** - Get DNS configuration information
- **`empty_bucket.py`** - Empty S3 bucket contents

### Configuration

- **`requirements.txt`** - Python dependencies for deployment scripts
- **`cloudformation_website.yml`** - CloudFormation template for website (legacy)

## 🚀 Quick Start

### 1. Deploy Lambda & API Gateway

```bash
python deploy_lambda.py
```

This will create:
- DynamoDB table: `cyrene-ranger-tracker-dev`
- Lambda function: `cyrene-ranger-tracker-dev`
- API Gateway with endpoint: `/rangers`
- IAM roles and policies

### 2. Deploy Website

```bash
python deploy_website.py
```

This will create:
- S3 bucket: `rangers.lootnanny.com`
- CloudFront distribution
- SSL certificate for custom domain
- Upload website content

### 3. Check Status

```bash
python status.py
```

This will show the status of all deployed resources.

## 🧹 Cleanup

### Clean up specific components:

```bash
# Clean up website only
python cleanup.py --component website

# Clean up Lambda only
python cleanup.py --component lambda

# Clean up everything
python cleanup.py --component all
```

### List existing resources:

```bash
python cleanup.py --list
```

## 🔧 API Endpoints

The Lambda function provides these endpoints:

- **GET** `/rangers` - Get all ranger kill times
- **POST** `/rangers` - Update a ranger's kill time

### Example API Usage:

```bash
# Get all ranger data
curl https://your-api-gateway-url/dev/rangers

# Update a ranger kill time
curl -X POST https://your-api-gateway-url/dev/rangers \
  -H "Content-Type: application/json" \
  -d '{"ranger_name": "Desert Ranger", "last_killed": 1640995200}'
```

## 🌐 Website URLs

After deployment, the website will be available at:

- **S3 Website**: `http://rangers.lootnanny.com.s3-website.eu-west-1.amazonaws.com`
- **CloudFront**: `https://[cloudfront-domain].cloudfront.net`
- **Custom Domain**: `https://rangers.lootnanny.com` (after DNS setup)

## 🔒 SSL Certificate Setup

The SSL certificate requires DNS validation. After deployment:

1. Check the CloudFormation outputs for the validation CNAME record
2. Add the CNAME record to your DNS provider
3. Wait for certificate validation (up to 24 hours)
4. Add the final CNAME record pointing to CloudFront

## 📊 Monitoring

### Check deployment progress:

```bash
python monitor_deployment.py
```

### Test website accessibility:

```bash
python test_website.py
```

### Get DNS configuration:

```bash
python get_dns_info.py
```

## 🔄 Desktop App Integration

The desktop application automatically:

1. Loads the API URL from `../web_config.json`
2. Syncs local kill times with the web API
3. Updates the web API when rangers are killed
4. Displays both global and player kill times

## 🛠️ Troubleshooting

### Common Issues:

1. **403 Forbidden on S3 website**
   - Check bucket policy is correctly applied
   - Ensure public access blocks are disabled

2. **SSL Certificate not validated**
   - Add the DNS validation CNAME record
   - Wait up to 24 hours for validation

3. **CloudFront not accessible**
   - Wait for SSL certificate validation
   - Check CloudFormation stack status

4. **API Gateway not responding**
   - Check Lambda function logs
   - Verify API Gateway deployment

### Debug Commands:

```bash
# Check CloudFormation stack events
python debug_stack.py

# Test API endpoint
curl https://your-api-gateway-url/dev/rangers

# Check S3 bucket contents
aws s3 ls s3://rangers.lootnanny.com
```

## 📝 Notes

- All resources are deployed in the `eu-west-1` region
- Stack names follow the pattern: `cyrene-ranger-tracker-dev-[component]`
- The website uses a custom domain: `rangers.lootnanny.com`
- SSL certificate includes wildcard: `*.rangers.lootnanny.com`
- CloudFront distribution is configured for HTTPS only
- S3 bucket is configured for static website hosting

## 🔗 Related Files

- `../ranger_tracker.py` - Desktop application
- `../web_config.json` - Desktop app configuration
- `../ranger_kills.json` - Local kill time storage
