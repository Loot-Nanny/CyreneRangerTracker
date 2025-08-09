import boto3

def empty_bucket(bucket_name):
    """Empty an S3 bucket by deleting all objects"""
    s3 = boto3.client('s3', region_name='eu-west-1')
    
    try:
        print(f"🗑️  Emptying bucket: {bucket_name}")
        
        # List all objects in the bucket
        paginator = s3.get_paginator('list_objects_v2')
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
                response = s3.delete_objects(
                    Bucket=bucket_name,
                    Delete={'Objects': batch}
                )
                print(f"✅ Deleted batch {i//1000 + 1}")
        else:
            print("📦 Bucket is already empty")
            
        print("✅ Bucket emptied successfully!")
        
    except Exception as e:
        print(f"❌ Error emptying bucket: {e}")

if __name__ == '__main__':
    # Try the old bucket name first
    old_bucket = 'cyrene-ranger-tracker-dev-website-206436324278'
    new_bucket = 'rangers.lootnanny.com'
    
    try:
        empty_bucket(old_bucket)
    except:
        try:
            empty_bucket(new_bucket)
        except:
            print("❌ Could not find or access the bucket")
            print("You may need to manually empty the bucket in the AWS Console")
