import boto3
import json
import requests

class StatusChecker:
    def __init__(self):
        self.cloudformation = boto3.client('cloudformation', region_name='eu-west-1')
        self.s3 = boto3.client('s3', region_name='eu-west-1')
        self.dynamodb = boto3.client('dynamodb', region_name='eu-west-1')
        
        # Stack names
        self.lambda_stack = 'cyrene-ranger-tracker-dev-lambda'
        self.website_stack = 'cyrene-ranger-tracker-dev-website'
        self.bucket_name = 'rangers.lootnanny.com'
        self.table_name = 'cyrene-ranger-tracker-dev'
    
    def check_stack_status(self, stack_name):
        """Check the status of a CloudFormation stack"""
        try:
            response = self.cloudformation.describe_stacks(StackName=stack_name)
            stack = response['Stacks'][0]
            status = stack['StackStatus']
            
            # Get outputs
            outputs = {}
            if 'Outputs' in stack:
                for output in stack['Outputs']:
                    outputs[output['OutputKey']] = output['OutputValue']
            
            return {
                'exists': True,
                'status': status,
                'outputs': outputs
            }
        except:
            return {
                'exists': False,
                'status': 'NOT_FOUND',
                'outputs': {}
            }
    
    def check_s3_bucket(self):
        """Check S3 bucket status"""
        try:
            # Check if bucket exists
            self.s3.head_bucket(Bucket=self.bucket_name)
            
            # Check if website is accessible
            try:
                response = requests.get(f"http://{self.bucket_name}.s3-website.eu-west-1.amazonaws.com", timeout=5)
                website_status = f"✅ {response.status_code}"
            except:
                website_status = "❌ Not accessible"
            
            return {
                'exists': True,
                'website_status': website_status
            }
        except:
            return {
                'exists': False,
                'website_status': 'N/A'
            }
    
    def check_dynamodb_table(self):
        """Check DynamoDB table status"""
        try:
            response = self.dynamodb.describe_table(TableName=self.table_name)
            table = response['Table']
            
            return {
                'exists': True,
                'status': table['TableStatus'],
                'item_count': table.get('ItemCount', 0)
            }
        except:
            return {
                'exists': False,
                'status': 'NOT_FOUND',
                'item_count': 0
            }
    
    def check_api_gateway(self, api_url):
        """Check API Gateway status"""
        try:
            response = requests.get(api_url, timeout=5)
            return f"✅ {response.status_code}"
        except Exception as e:
            return f"❌ {str(e)}"
    
    def check_cloudfront(self, cloudfront_url):
        """Check CloudFront distribution status"""
        try:
            response = requests.get(cloudfront_url, timeout=5)
            return f"✅ {response.status_code}"
        except Exception as e:
            return f"❌ {str(e)}"
    
    def check_custom_domain(self, domain):
        """Check custom domain status"""
        try:
            response = requests.get(f"https://{domain}", timeout=5)
            return f"✅ {response.status_code}"
        except Exception as e:
            return f"❌ {str(e)}"
    
    def get_status(self):
        """Get comprehensive status of all resources"""
        print("🔍 Cyrene Ranger Tracker - Resource Status")
        print("=" * 60)
        
        # Check Lambda stack
        print("\n🔧 Lambda & API Gateway Stack:")
        lambda_status = self.check_stack_status(self.lambda_stack)
        if lambda_status['exists']:
            print(f"  Status: {lambda_status['status']}")
            api_url = lambda_status['outputs'].get('ApiGatewayUrl', 'N/A')
            print(f"  API URL: {api_url}")
            if api_url != 'N/A':
                api_status = self.check_api_gateway(api_url)
                print(f"  API Status: {api_status}")
        else:
            print("  Status: ❌ Not deployed")
        
        # Check DynamoDB table
        print("\n🗄️  DynamoDB Table:")
        table_status = self.check_dynamodb_table()
        if table_status['exists']:
            print(f"  Status: {table_status['status']}")
            print(f"  Item Count: {table_status['item_count']}")
        else:
            print("  Status: ❌ Not found")
        
        # Check Website stack
        print("\n🌐 Website Stack:")
        website_status = self.check_stack_status(self.website_stack)
        if website_status['exists']:
            print(f"  Status: {website_status['status']}")
            
            # Check S3 bucket
            s3_status = self.check_s3_bucket()
            if s3_status['exists']:
                print(f"  S3 Bucket: ✅ {self.bucket_name}")
                print(f"  S3 Website: {s3_status['website_status']}")
            else:
                print(f"  S3 Bucket: ❌ {self.bucket_name} (not found)")
            
            # Check CloudFront
            cloudfront_url = website_status['outputs'].get('CloudFrontUrl', 'N/A')
            if cloudfront_url != 'N/A':
                print(f"  CloudFront URL: {cloudfront_url}")
                cf_status = self.check_cloudfront(cloudfront_url)
                print(f"  CloudFront Status: {cf_status}")
            
            # Check custom domain
            custom_domain = 'rangers.lootnanny.com'
            domain_status = self.check_custom_domain(custom_domain)
            print(f"  Custom Domain ({custom_domain}): {domain_status}")
            
        else:
            print("  Status: ❌ Not deployed")
        
        # Check SSL certificate
        print("\n🔒 SSL Certificate:")
        ssl_arn = website_status['outputs'].get('SSLCertificateArn', 'N/A')
        if ssl_arn != 'N/A':
            print(f"  ARN: {ssl_arn}")
            # Note: SSL validation status would require additional ACM API calls
            print("  Status: ⏳ Check AWS Certificate Manager for validation status")
        else:
            print("  Status: ❌ Not found")
        
        print("\n" + "=" * 60)
        
        # Summary
        print("\n📊 Summary:")
        if lambda_status['exists'] and lambda_status['status'] == 'CREATE_COMPLETE':
            print("  🔧 Lambda & API: ✅ Deployed")
        else:
            print("  🔧 Lambda & API: ❌ Not deployed")
        
        if table_status['exists']:
            print("  🗄️  DynamoDB: ✅ Available")
        else:
            print("  🗄️  DynamoDB: ❌ Not found")
        
        if website_status['exists'] and website_status['status'] == 'CREATE_COMPLETE':
            print("  🌐 Website: ✅ Deployed")
        else:
            print("  🌐 Website: ❌ Not deployed")

if __name__ == '__main__':
    checker = StatusChecker()
    checker.get_status()
