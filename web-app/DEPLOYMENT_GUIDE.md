# Deployment Guide

This guide provides step-by-step instructions for deploying the Cyrene Ranger Tracker web application.

## Prerequisites

1. **AWS CLI configured** with appropriate permissions
2. **Python 3.8+** installed
3. **AWS credentials** with permissions for:
   - CloudFormation
   - Lambda
   - API Gateway
   - DynamoDB
   - S3
   - CloudFront
   - IAM
   - ACM (Certificate Manager)

## Step 1: Deploy Lambda & API Gateway

```bash
python deploy_lambda.py
```

This will create:
- DynamoDB table for storing ranger data
- Lambda function for API endpoints
- API Gateway for HTTP access
- IAM roles and policies

**Expected output:**
```
🚀 Deploying Lambda function and API Gateway...
📦 Creating new stack: cyrene-ranger-tracker-dev-lambda
⏳ Waiting for stack deployment to complete...
✅ Lambda and API Gateway deployed successfully!
🌐 API Gateway URL: https://[api-id].execute-api.eu-west-1.amazonaws.com/dev/rangers
🗄️  DynamoDB Table: cyrene-ranger-tracker-dev
✅ Updated ../web_config.json with new API URL
```

## Step 2: Deploy Website

```bash
python deploy_website.py
```

This will create:
- S3 bucket for static website hosting
- CloudFront distribution for CDN
- SSL certificate for custom domain
- Upload website content

**Expected output:**
```
🌐 Deploying Cyrene Ranger Tracker Website
==================================================
🚀 Deploying website infrastructure...
📦 Creating new stack: cyrene-ranger-tracker-dev-website
⏳ Waiting for stack deployment to complete...
📦 Uploading website content to S3 bucket: rangers.lootnanny.com
✅ Website content uploaded successfully!

🎉 Website Deployment Complete!
==================================================
🌐 S3 Website URL: http://rangers.lootnanny.com.s3-website.eu-west-1.amazonaws.com
🚀 CloudFront URL: https://[cloudfront-domain].cloudfront.net
🌍 Custom Domain URL: https://rangers.lootnanny.com
🔒 SSL Certificate ARN: arn:aws:acm:eu-west-1:[account]:certificate/[cert-id]

📋 DNS Configuration Required:
==============================
CNAME Record:
  Name: rangers.lootnanny.com
  Value: [cloudfront-domain].cloudfront.net
  TTL: 300 (or default)
```

## Step 3: Configure DNS

### SSL Certificate Validation

1. **Get the validation CNAME record:**
   ```bash
   python get_dns_info.py
   ```

2. **Add the validation CNAME to your DNS provider:**
   - Name: `_b0e0b7037fe37ae249dd98c3cd8acde8.rangers.lootnanny.com`
   - Value: `_40e0ced53cf3b7843c858286dcbe1135.xlfgrmvvlj.acm-validations.aws`
   - TTL: 300 (or default)

3. **Wait for certificate validation** (up to 24 hours)

### Custom Domain Setup

Once the SSL certificate is validated:

1. **Add the final CNAME record:**
   - Name: `rangers.lootnanny.com`
   - Value: `[cloudfront-domain].cloudfront.net` (from deployment output)
   - TTL: 300 (or default)

2. **Wait for DNS propagation** (up to 24 hours)

## Step 4: Verify Deployment

```bash
python status.py
```

**Expected output:**
```
🔍 Cyrene Ranger Tracker - Resource Status
============================================================

🔧 Lambda & API Gateway Stack:
  Status: CREATE_COMPLETE
  API URL: https://[api-id].execute-api.eu-west-1.amazonaws.com/dev/rangers
  API Status: ✅ 200

🗄️  DynamoDB Table:
  Status: ACTIVE
  Item Count: 0

🌐 Website Stack:
  Status: CREATE_COMPLETE
  S3 Bucket: ✅ rangers.lootnanny.com
  S3 Website: ✅ 200
  CloudFront URL: https://[cloudfront-domain].cloudfront.net
  CloudFront Status: ✅ 200
  Custom Domain (rangers.lootnanny.com): ✅ 200

🔒 SSL Certificate:
  ARN: arn:aws:acm:eu-west-1:[account]:certificate/[cert-id]
  Status: ✅ Validated

============================================================

📊 Summary:
  🔧 Lambda & API: ✅ Deployed
  🗄️  DynamoDB: ✅ Available
  🌐 Website: ✅ Deployed
```

## Step 5: Test the Application

### Test API Endpoints

```bash
# Get all ranger data
curl https://[api-id].execute-api.eu-west-1.amazonaws.com/dev/rangers

# Update a ranger kill time
curl -X POST https://[api-id].execute-api.eu-west-1.amazonaws.com/dev/rangers \
  -H "Content-Type: application/json" \
  -d '{"ranger_name": "Desert Ranger", "last_killed": 1640995200}'
```

### Test Website

1. **S3 Website**: `http://rangers.lootnanny.com.s3-website.eu-west-1.amazonaws.com`
2. **CloudFront**: `https://[cloudfront-domain].cloudfront.net`
3. **Custom Domain**: `https://rangers.lootnanny.com` (after DNS setup)

## Troubleshooting

### Common Issues

1. **Deployment fails with ROLLBACK_COMPLETE**
   ```bash
   python cleanup.py --component all
   # Then retry deployment
   ```

2. **S3 bucket not empty during cleanup**
   ```bash
   python empty_bucket.py
   python cleanup.py --component website
   ```

3. **SSL certificate not validating**
   - Check DNS validation CNAME is correct
   - Wait up to 24 hours for validation
   - Check AWS Certificate Manager console

4. **Custom domain not working**
   - Verify SSL certificate is validated
   - Check final CNAME record is correct
   - Wait for DNS propagation

### Debug Commands

```bash
# Check deployment progress
python monitor_deployment.py

# Test website accessibility
python test_website.py

# List existing resources
python cleanup.py --list

# Check CloudFormation stack events
python debug_stack.py
```

## Cleanup

To remove all resources:

```bash
python cleanup.py --component all
```

To remove specific components:

```bash
# Website only
python cleanup.py --component website

# Lambda only
python cleanup.py --component lambda
```

## Next Steps

1. **Configure the desktop application** to use the new API URL
2. **Test ranger kill tracking** from the desktop app
3. **Monitor the website** for real-time updates
4. **Set up monitoring** and alerts if needed

## Support

If you encounter issues:

1. Check the troubleshooting section above
2. Review CloudFormation stack events
3. Check CloudWatch logs for Lambda function
4. Verify AWS service status
5. Check IAM permissions and roles
