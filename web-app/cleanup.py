import boto3
import json
import time

class CleanupManager:
    def __init__(self):
        self.cloudformation = boto3.client('cloudformation', region_name='eu-west-1')
        self.s3 = boto3.client('s3', region_name='eu-west-1')
        self.dynamodb = boto3.client('dynamodb', region_name='eu-west-1')
        self.lambda_client = boto3.client('lambda', region_name='eu-west-1')
        self.iam = boto3.client('iam', region_name='eu-west-1')
        self.acm = boto3.client('acm', region_name='eu-west-1')
        self.cloudfront = boto3.client('cloudfront', region_name='eu-west-1')
        
        # Stack names
        self.lambda_stack = 'cyrene-ranger-tracker-dev-lambda'
        self.website_stack = 'cyrene-ranger-tracker-dev-website'
        self.bucket_name = 'rangers.lootnanny.com'
    
    def empty_s3_bucket(self, bucket_name):
        """Empty an S3 bucket by deleting all objects"""
        try:
            print(f"🗑️  Emptying bucket: {bucket_name}")
            
            # List all objects in the bucket
            paginator = self.s3.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=bucket_name)
            
            objects_to_delete = []
            for page in pages:
                if 'Contents' in page:
                    for obj in page['Contents']:
                        objects_to_delete.append({'Key': obj['Key']})
            
            if objects_to_delete:
                print(f"📦 Found {len(objects_to_delete)} objects to delete")
                
                # Delete objects in batches of 1000 (S3 limit)
                for i in range(0, len(objects_to_delete), 1000):
                    batch = objects_to_delete[i:i+1000]
                    response = self.s3.delete_objects(
                        Bucket=bucket_name,
                        Delete={'Objects': batch}
                    )
                    print(f"✅ Deleted batch {i//1000 + 1}")
            else:
                print("📦 Bucket is already empty")
                
            print("✅ Bucket emptied successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Error emptying bucket {bucket_name}: {e}")
            return False
    
    def delete_stack(self, stack_name):
        """Delete a CloudFormation stack"""
        try:
            print(f"🗑️  Deleting stack: {stack_name}")
            
            # Check if stack exists
            try:
                self.cloudformation.describe_stacks(StackName=stack_name)
            except:
                print(f"⚠️  Stack {stack_name} does not exist")
                return True
            
            # Delete the stack
            self.cloudformation.delete_stack(StackName=stack_name)
            
            # Wait for deletion to complete
            print("⏳ Waiting for stack deletion to complete...")
            waiter = self.cloudformation.get_waiter('stack_delete_complete')
            waiter.wait(StackName=stack_name)
            
            print(f"✅ Stack {stack_name} deleted successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Error deleting stack {stack_name}: {e}")
            return False
    
    def cleanup_website(self):
        """Clean up website resources"""
        print("🌐 Cleaning up website resources...")
        print("=" * 40)
        
        # Empty S3 bucket first
        if self.empty_s3_bucket(self.bucket_name):
            # Delete website stack
            self.delete_stack(self.website_stack)
        else:
            print("⚠️  Could not empty S3 bucket. Manual cleanup may be required.")
    
    def cleanup_lambda(self):
        """Clean up Lambda and API Gateway resources"""
        print("🔧 Cleaning up Lambda and API Gateway resources...")
        print("=" * 50)
        
        # Delete Lambda stack
        self.delete_stack(self.lambda_stack)
    
    def cleanup_all(self):
        """Clean up all resources"""
        print("🧹 Cleaning up all Cyrene Ranger Tracker resources...")
        print("=" * 60)
        
        # Clean up website first (depends on Lambda API)
        self.cleanup_website()
        
        # Clean up Lambda and API Gateway
        self.cleanup_lambda()
        
        print("\n🎉 All resources cleaned up successfully!")
        print("=" * 60)
    
    def list_resources(self):
        """List all existing resources"""
        print("📋 Listing existing resources...")
        print("=" * 40)
        
        # Check CloudFormation stacks
        stacks = []
        try:
            response = self.cloudformation.list_stacks(StackStatusFilter=['CREATE_COMPLETE', 'UPDATE_COMPLETE'])
            for stack in response['StackSummaries']:
                if 'cyrene-ranger-tracker' in stack['StackName']:
                    stacks.append(stack['StackName'])
        except Exception as e:
            print(f"❌ Error listing stacks: {e}")
        
        if stacks:
            print("🏗️  CloudFormation Stacks:")
            for stack in stacks:
                print(f"  - {stack}")
        else:
            print("🏗️  No CloudFormation stacks found")
        
        # Check S3 bucket
        try:
            self.s3.head_bucket(Bucket=self.bucket_name)
            print(f"📦 S3 Bucket: {self.bucket_name} (exists)")
        except:
            print(f"📦 S3 Bucket: {self.bucket_name} (not found)")
        
        # Check DynamoDB table
        try:
            self.dynamodb.describe_table(TableName='cyrene-ranger-tracker-dev')
            print("🗄️  DynamoDB Table: cyrene-ranger-tracker-dev (exists)")
        except:
            print("🗄️  DynamoDB Table: cyrene-ranger-tracker-dev (not found)")
        
        print("=" * 40)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Clean up Cyrene Ranger Tracker resources')
    parser.add_argument('--component', choices=['website', 'lambda', 'all'], 
                       default='all', help='Component to clean up')
    parser.add_argument('--list', action='store_true', 
                       help='List existing resources without cleaning up')
    
    args = parser.parse_args()
    
    cleanup = CleanupManager()
    
    if args.list:
        cleanup.list_resources()
    else:
        if args.component == 'website':
            cleanup.cleanup_website()
        elif args.component == 'lambda':
            cleanup.cleanup_lambda()
        elif args.component == 'all':
            cleanup.cleanup_all()

if __name__ == '__main__':
    main()
