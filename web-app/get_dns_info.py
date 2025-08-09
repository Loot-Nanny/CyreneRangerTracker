import boto3
import json

def get_dns_info():
    """Get DNS configuration information for the custom domain"""
    cloudformation = boto3.client('cloudformation', region_name='eu-west-1')
    stack_name = 'cyrene-ranger-tracker-dev-website'
    
    try:
        # Get stack outputs
        response = cloudformation.describe_stacks(StackName=stack_name)
        outputs = {}
        for output in response['Stacks'][0]['Outputs']:
            outputs[output['OutputKey']] = output['OutputValue']
        
        print("🌍 DNS Configuration for rangers.lootnanny.com")
        print("=" * 50)
        print(f"CloudFront Distribution Domain: {outputs.get('CloudFrontUrl', 'N/A')}")
        print(f"SSL Certificate ARN: {outputs.get('SSLCertificateArn', 'N/A')}")
        
        print("\n📋 DNS Records to Create:")
        print("=" * 30)
        print("CNAME Record:")
        print(f"  Name: rangers.lootnanny.com")
        print(f"  Value: {outputs.get('CloudFrontUrl', '').replace('https://', '')}")
        print(f"  TTL: 300 (or default)")
        
        print("\n⚠️  Important Notes:")
        print("- The SSL certificate will be validated automatically once DNS is configured")
        print("- It may take up to 24 hours for DNS changes to propagate")
        print("- Check AWS Certificate Manager for certificate validation status")
        
    except Exception as e:
        print(f"❌ Error getting DNS info: {e}")
        print("Make sure the website stack is deployed first.")

if __name__ == '__main__':
    get_dns_info()
