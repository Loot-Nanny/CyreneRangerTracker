import boto3
import json
import time

class WebsiteDeployer:
    def __init__(self):
        self.cloudformation = boto3.client('cloudformation', region_name='eu-west-1')
        self.s3 = boto3.client('s3', region_name='eu-west-1')
        self.stack_name = 'cyrene-ranger-tracker-dev-website'
        self.project_name = 'cyrene-ranger-tracker'
        self.environment = 'dev'
        self.bucket_name = 'rangers.lootnanny.com'
        self.domain_name = 'rangers.lootnanny.com'
    
    def create_cloudformation_template(self):
        """Create CloudFormation template for website infrastructure"""
        template = {
            'AWSTemplateFormatVersion': '2010-09-09',
            'Description': 'Cyrene Ranger Tracker - Website Infrastructure',
            'Parameters': {
                'ProjectName': {
                    'Type': 'String',
                    'Default': self.project_name,
                    'Description': 'Project name for resource naming'
                },
                'Environment': {
                    'Type': 'String',
                    'Default': self.environment,
                    'AllowedValues': ['dev', 'prod'],
                    'Description': 'Environment name'
                }
            },
            'Resources': {
                'WebsiteBucket': {
                    'Type': 'AWS::S3::Bucket',
                    'Properties': {
                        'BucketName': self.bucket_name,
                        'WebsiteConfiguration': {
                            'IndexDocument': 'index.html',
                            'ErrorDocument': 'index.html'
                        },
                        'PublicAccessBlockConfiguration': {
                            'BlockPublicAcls': False,
                            'BlockPublicPolicy': False,
                            'IgnorePublicAcls': False,
                            'RestrictPublicBuckets': False
                        }
                    }
                },
                'WebsiteBucketPolicy': {
                    'Type': 'AWS::S3::BucketPolicy',
                    'Properties': {
                        'Bucket': {'Ref': 'WebsiteBucket'},
                        'PolicyDocument': {
                            'Version': '2012-10-17',
                            'Statement': [
                                {
                                    'Sid': 'PublicReadGetObject',
                                    'Effect': 'Allow',
                                    'Principal': '*',
                                    'Action': 's3:GetObject',
                                    'Resource': {'Fn::Sub': f'arn:aws:s3:::{self.bucket_name}/*'}
                                }
                            ]
                        }
                    }
                },
                'CloudFrontOAI': {
                    'Type': 'AWS::CloudFront::CloudFrontOriginAccessIdentity',
                    'Properties': {
                        'CloudFrontOriginAccessIdentityConfig': {
                            'Comment': {'Fn::Sub': 'OAI for ${ProjectName} website'}
                        }
                    }
                },
                'SSLCertificate': {
                    'Type': 'AWS::CertificateManager::Certificate',
                    'Properties': {
                        'DomainName': self.domain_name,
                        'ValidationMethod': 'DNS',
                        'SubjectAlternativeNames': [
                            f'*.{self.domain_name}'
                        ],
                        'Tags': [
                            {
                                'Key': 'Name',
                                'Value': {'Fn::Sub': '${ProjectName}-${Environment}-ssl-cert'}
                            }
                        ]
                    }
                },
                'CloudFrontDistribution': {
                    'Type': 'AWS::CloudFront::Distribution',
                    'Properties': {
                        'DistributionConfig': {
                            'Origins': [
                                {
                                    'Id': 'S3Origin',
                                    'DomainName': {'Fn::GetAtt': ['WebsiteBucket', 'RegionalDomainName']},
                                    'S3OriginConfig': {
                                        'OriginAccessIdentity': {'Fn::Sub': 'origin-access-identity/cloudfront/${CloudFrontOAI}'}
                                    }
                                }
                            ],
                            'Enabled': True,
                            'DefaultRootObject': 'index.html',
                            'Aliases': [self.domain_name],
                            'DefaultCacheBehavior': {
                                'TargetOriginId': 'S3Origin',
                                'ViewerProtocolPolicy': 'redirect-to-https',
                                'AllowedMethods': ['GET', 'HEAD', 'OPTIONS'],
                                'CachedMethods': ['GET', 'HEAD'],
                                'ForwardedValues': {
                                    'QueryString': False,
                                    'Cookies': {
                                        'Forward': 'none'
                                    }
                                }
                            },
                            'CustomErrorResponses': [
                                {
                                    'ErrorCode': 404,
                                    'ResponseCode': 200,
                                    'ResponsePagePath': '/index.html'
                                }
                            ],
                            'PriceClass': 'PriceClass_100',
                            'ViewerCertificate': {
                                'AcmCertificateArn': {'Ref': 'SSLCertificate'},
                                'SslSupportMethod': 'sni-only',
                                'MinimumProtocolVersion': 'TLSv1.2_2021'
                            }
                        }
                    }
                }
            },
            'Outputs': {
                'WebsiteUrl': {
                    'Description': 'S3 Website URL',
                    'Value': {'Fn::GetAtt': ['WebsiteBucket', 'WebsiteURL']},
                    'Export': {
                        'Name': {'Fn::Sub': '${ProjectName}-${Environment}-website-url'}
                    }
                },
                'CloudFrontUrl': {
                    'Description': 'CloudFront Distribution URL',
                    'Value': {'Fn::Sub': 'https://${CloudFrontDistribution.DomainName}'},
                    'Export': {
                        'Name': {'Fn::Sub': '${ProjectName}-${Environment}-cloudfront-url'}
                    }
                },
                'CustomDomainUrl': {
                    'Description': 'Custom Domain URL',
                    'Value': f'https://{self.domain_name}',
                    'Export': {
                        'Name': {'Fn::Sub': '${ProjectName}-${Environment}-custom-domain-url'}
                    }
                },
                'WebsiteBucket': {
                    'Description': 'S3 Bucket Name',
                    'Value': {'Ref': 'WebsiteBucket'},
                    'Export': {
                        'Name': {'Fn::Sub': '${ProjectName}-${Environment}-website-bucket'}
                    }
                },
                'SSLCertificateArn': {
                    'Description': 'SSL Certificate ARN',
                    'Value': {'Ref': 'SSLCertificate'},
                    'Export': {
                        'Name': {'Fn::Sub': '${ProjectName}-${Environment}-ssl-cert-arn'}
                    }
                }
            }
        }
        return template
    
    def create_website_content(self, api_url):
        """Create the website HTML content"""
        html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Cyrene Ranger Tracker</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #1a1a1a;
            color: #ffffff;
        }}
        .container {{
            background-color: #2d2d2d;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }}
        h1 {{
            text-align: center;
            color: #4CAF50;
            margin-bottom: 30px;
        }}
        .ranger-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}
        .ranger-card {{
            background-color: #3d3d3d;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #4CAF50;
        }}
        .ranger-name {{
            font-size: 1.2em;
            font-weight: bold;
            margin-bottom: 10px;
            color: #4CAF50;
        }}
        .kill-time {{
            margin-bottom: 10px;
            color: #cccccc;
        }}
        .status {{
            font-weight: bold;
        }}
        .ready {{
            color: #4CAF50;
        }}
        .cooldown {{
            color: #ff9800;
        }}
        .loading {{
            text-align: center;
            color: #4CAF50;
            font-style: italic;
        }}
        .error {{
            color: #f44336;
            text-align: center;
            padding: 20px;
        }}
        .last-updated {{
            text-align: center;
            margin-top: 20px;
            color: #888888;
            font-size: 0.9em;
        }}
        .refresh-button {{
            background-color: #4CAF50;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            margin: 10px 0;
        }}
        .refresh-button:hover {{
            background-color: #45a049;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Cyrene Ranger Tracker</h1>
        <button class="refresh-button" onclick="refreshData()">Refresh Data</button>
        <div id="loading" class="loading">Loading ranger data...</div>
        <div id="error" class="error" style="display: none;"></div>
        <div id="ranger-grid" class="ranger-grid" style="display: none;"></div>
        <div id="last-updated" class="last-updated"></div>
    </div>
    
    <script>
        const API_ENDPOINT = '{api_url}';
        const RANGERS = ['Desert Ranger', 'Biome Ranger', 'Zel Ranger', 'Robot Ranger', 'Atlas Ranger', 'Swamp Ranger'];
        
        async function loadRangerData() {{
            try {{
                const response = await fetch(API_ENDPOINT);
                if (!response.ok) {{
                    throw new Error(`HTTP error! status: ${{response.status}}`);
                }}
                const data = await response.json();
                return data;
            }} catch (error) {{
                console.error('Error loading ranger data:', error);
                throw error;
            }}
        }}
        
        function renderRangers(rangerData) {{
            const grid = document.getElementById('ranger-grid');
            grid.innerHTML = '';
            
            RANGERS.forEach(ranger => {{
                const card = document.createElement('div');
                card.className = 'ranger-card';
                
                const data = rangerData[ranger] || {{}};
                const lastKilled = data.last_killed ? new Date(data.last_killed) : null;
                const status = calculateStatus(lastKilled);
                
                card.innerHTML = `
                    <div class="ranger-name">${{ranger}}</div>
                    <div class="kill-time">
                        Last killed: ${{lastKilled ? lastKilled.toLocaleString() : 'Never'}}
                    </div>
                    <div class="status ${{status.class}}">${{status.text}}</div>
                `;
                
                grid.appendChild(card);
            }});
        }}
        
        function calculateStatus(lastKilled) {{
            if (!lastKilled) {{
                return {{ text: 'Ready to kill', class: 'ready' }};
            }}
            
            const now = new Date();
            const timeSinceKill = now - lastKilled;
            const cooldownHours = 24;
            const cooldownMs = cooldownHours * 60 * 60 * 1000;
            
            if (timeSinceKill >= cooldownMs) {{
                return {{ text: 'Ready to kill', class: 'ready' }};
            }} else {{
                const remainingMs = cooldownMs - timeSinceKill;
                const remainingHours = Math.floor(remainingMs / (60 * 60 * 1000));
                const remainingMinutes = Math.floor((remainingMs % (60 * 60 * 1000)) / (60 * 1000));
                const remainingSeconds = Math.floor((remainingMs % (60 * 1000)) / 1000);
                
                return {{ 
                    text: `Cooldown: ${{remainingHours}}h ${{remainingMinutes}}m ${{remainingSeconds}}s`, 
                    class: 'cooldown' 
                }};
            }}
        }}
        
        function updateLastUpdated() {{
            const now = new Date();
            document.getElementById('last-updated').textContent = 
                `Last updated: ${{now.toLocaleString()}}`;
        }}
        
        async function refreshData() {{
            try {{
                document.getElementById('loading').style.display = 'block';
                document.getElementById('error').style.display = 'none';
                document.getElementById('ranger-grid').style.display = 'none';
                
                const data = await loadRangerData();
                
                document.getElementById('loading').style.display = 'none';
                document.getElementById('ranger-grid').style.display = 'grid';
                renderRangers(data);
                updateLastUpdated();
            }} catch (error) {{
                document.getElementById('loading').style.display = 'none';
                document.getElementById('error').style.display = 'block';
                document.getElementById('error').textContent = 
                    `Error loading data: ${{error.message}}`;
            }}
        }}
        
        // Initial load
        refreshData();
        
        // Auto-refresh every 30 seconds
        setInterval(refreshData, 30000);
    </script>
</body>
</html>'''
        return html_content
    
    def deploy_infrastructure(self):
        """Deploy the CloudFormation infrastructure"""
        print("🚀 Deploying website infrastructure...")
        
        # Create CloudFormation template
        template = self.create_cloudformation_template()
        
        # Deploy CloudFormation stack
        try:
            response = self.cloudformation.create_stack(
                StackName=self.stack_name,
                TemplateBody=json.dumps(template),
                Tags=[
                    {'Key': 'Project', 'Value': self.project_name},
                    {'Key': 'Environment', 'Value': self.environment}
                ]
            )
            print(f"📦 Creating new stack: {self.stack_name}")
            
            # Wait for stack creation
            print("⏳ Waiting for stack deployment to complete...")
            waiter = self.cloudformation.get_waiter('stack_create_complete')
            waiter.wait(StackName=self.stack_name)
            
            # Get stack outputs
            response = self.cloudformation.describe_stacks(StackName=self.stack_name)
            outputs = {}
            for output in response['Stacks'][0]['Outputs']:
                outputs[output['OutputKey']] = output['OutputValue']
            
            return outputs
            
        except self.cloudformation.exceptions.AlreadyExistsException:
            print(f"📦 Updating existing stack: {self.stack_name}")
            
            response = self.cloudformation.update_stack(
                StackName=self.stack_name,
                TemplateBody=json.dumps(template)
            )
            
            # Wait for stack update
            print("⏳ Waiting for stack update to complete...")
            waiter = self.cloudformation.get_waiter('stack_update_complete')
            waiter.wait(StackName=self.stack_name)
            
            # Get stack outputs
            response = self.cloudformation.describe_stacks(StackName=self.stack_name)
            outputs = {}
            for output in response['Stacks'][0]['Outputs']:
                outputs[output['OutputKey']] = output['OutputValue']
            
            return outputs
    
    def upload_website_content(self, api_url):
        """Upload the website content to S3"""
        print(f"📦 Uploading website content to S3 bucket: {self.bucket_name}")
        
        # Create website content
        html_content = self.create_website_content(api_url)
        
        # Upload to S3
        self.s3.put_object(
            Bucket=self.bucket_name,
            Key='index.html',
            Body=html_content,
            ContentType='text/html'
        )
        
        print("✅ Website content uploaded successfully!")
    
    def deploy(self):
        """Deploy the complete website"""
        print("🌐 Deploying Cyrene Ranger Tracker Website")
        print("=" * 50)
        
        # Get API URL from existing infrastructure
        try:
            response = self.cloudformation.describe_stacks(StackName='cyrene-ranger-tracker-dev-lambda')
            api_url = None
            for output in response['Stacks'][0]['Outputs']:
                if output['OutputKey'] == 'ApiGatewayUrl':
                    api_url = output['OutputValue']
                    break
            
            if not api_url:
                print("⚠️  Could not find API Gateway URL. Using default...")
                api_url = 'https://gxj20apa60.execute-api.eu-west-1.amazonaws.com/dev/rangers'
        except:
            print("⚠️  Could not find Lambda stack. Using default API URL...")
            api_url = 'https://gxj20apa60.execute-api.eu-west-1.amazonaws.com/dev/rangers'
        
        # Deploy infrastructure
        outputs = self.deploy_infrastructure()
        
        # Upload website content
        self.upload_website_content(api_url)
        
        # Display results
        print("\n🎉 Website Deployment Complete!")
        print("=" * 50)
        print(f"🌐 S3 Website URL: {outputs.get('WebsiteUrl', 'N/A')}")
        print(f"🚀 CloudFront URL: {outputs.get('CloudFrontUrl', 'N/A')}")
        print(f"🌍 Custom Domain URL: {outputs.get('CustomDomainUrl', 'N/A')}")
        print(f"🔒 SSL Certificate ARN: {outputs.get('SSLCertificateArn', 'N/A')}")
        
        # Check if CloudFront is ready
        cloudfront_url = outputs.get('CloudFrontUrl')
        if cloudfront_url:
            cloudfront_domain = cloudfront_url.replace('https://', '')
            print(f"\n📋 DNS Configuration Required:")
            print("=" * 30)
            print("CNAME Record:")
            print(f"  Name: {self.domain_name}")
            print(f"  Value: {cloudfront_domain}")
            print(f"  TTL: 300 (or default)")
            
            print(f"\n🌐 Test the website:")
            print(f"  CloudFront: {cloudfront_url}")
            print(f"  Custom Domain: https://{self.domain_name} (after DNS setup)")
        
        return outputs

if __name__ == '__main__':
    deployer = WebsiteDeployer()
    deployer.deploy()
