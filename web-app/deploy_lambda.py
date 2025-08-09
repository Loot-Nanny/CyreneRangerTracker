#!/usr/bin/env python3
"""Deploy Lambda function and API Gateway"""

import boto3
import json
import tempfile
import os
import zipfile

class LambdaDeployer:
    def __init__(self):
        self.cloudformation = boto3.client('cloudformation', region_name='eu-west-1')
        self.lambda_client = boto3.client('lambda', region_name='eu-west-1')
        self.stack_name = 'cyrene-ranger-tracker-dev-lambda'
        self.project_name = 'cyrene-ranger-tracker'
        self.environment = 'dev'
        
        # Lambda function code
        self.lambda_code = '''
import json
import boto3
from boto3.dynamodb.conditions import Key
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('cyrene-ranger-tracker-dev')

def lambda_handler(event, context):
    # Set CORS headers
    headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS'
    }
    
    # Handle preflight requests
    if event['httpMethod'] == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': headers,
            'body': ''
        }
    
    try:
        if event['httpMethod'] == 'GET':
            # Get all ranger data
            response = table.scan()
            rangers = {}
            
            for item in response['Items']:
                ranger_name = item['ranger_name']
                timestamp_value = item['timestamp']
                
                # Convert to Unix timestamp (seconds) and then to milliseconds for JavaScript
                if isinstance(timestamp_value, str):
                    # If it's a string, try to parse it as Unix timestamp
                    try:
                        timestamp = str(int(timestamp_value))
                    except ValueError:
                        # If it's an ISO string, convert to Unix timestamp
                        from datetime import datetime as dt_parser
                        dt = dt_parser.fromisoformat(timestamp_value.replace('Z', '+00:00'))
                        timestamp = str(int(dt.timestamp()))
                else:
                    # If it's already a number (Decimal from DynamoDB), convert to milliseconds
                    timestamp = str(int(timestamp_value))
                
                rangers[ranger_name] = {
                    'last_killed': timestamp
                }
            
            return {
                'statusCode': 200,
                'headers': headers,
                'body': json.dumps(rangers)
            }
            
        elif event['httpMethod'] == 'POST':
            # Update ranger kill time
            body = json.loads(event['body'])
            ranger_name = body.get('ranger_name')
            last_killed = body.get('last_killed')
            
            if not ranger_name or not last_killed:
                return {
                    'statusCode': 400,
                    'headers': headers,
                    'body': json.dumps({'error': 'Missing ranger_name or last_killed'})
                }
            
            # Store in DynamoDB - convert to Unix timestamp (seconds)
            try:
                # Try to convert to int (Unix timestamp)
                timestamp = int(last_killed)
            except ValueError:
                # If it's an ISO string, convert to Unix timestamp
                dt = datetime.fromisoformat(last_killed.replace('Z', '+00:00'))
                timestamp = int(dt.timestamp())
            
            table.put_item(Item={
                'ranger_name': ranger_name,
                'timestamp': timestamp,
                'updated_at': datetime.now().isoformat()
            })
            
            return {
                'statusCode': 200,
                'headers': headers,
                'body': json.dumps({'message': f'{ranger_name} kill time updated'})
            }
            
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'error': str(e)})
        }
'''
    
    def create_cloudformation_template(self):
        """Create CloudFormation template for Lambda and API Gateway"""
        template = {
            'AWSTemplateFormatVersion': '2010-09-09',
            'Description': 'Cyrene Ranger Tracker - Lambda and API Gateway',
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
                'RangerTable': {
                    'Type': 'AWS::DynamoDB::Table',
                    'Properties': {
                        'TableName': f'{self.project_name}-{self.environment}',
                        'AttributeDefinitions': [
                            {
                                'AttributeName': 'ranger_name',
                                'AttributeType': 'S'
                            }
                        ],
                        'KeySchema': [
                            {
                                'AttributeName': 'ranger_name',
                                'KeyType': 'HASH'
                            }
                        ],
                        'BillingMode': 'PAY_PER_REQUEST',
                        'Tags': [
                            {
                                'Key': 'Name',
                                'Value': f'{self.project_name}-{self.environment}-table'
                            }
                        ]
                    }
                },
                'LambdaExecutionRole': {
                    'Type': 'AWS::IAM::Role',
                    'Properties': {
                        'RoleName': f'{self.project_name}-{self.environment}-lambda-role',
                        'AssumeRolePolicyDocument': {
                            'Version': '2012-10-17',
                            'Statement': [
                                {
                                    'Effect': 'Allow',
                                    'Principal': {
                                        'Service': 'lambda.amazonaws.com'
                                    },
                                    'Action': 'sts:AssumeRole'
                                }
                            ]
                        },
                        'ManagedPolicyArns': [
                            'arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'
                        ],
                        'Policies': [
                            {
                                'PolicyName': 'DynamoDBAccess',
                                'PolicyDocument': {
                                    'Version': '2012-10-17',
                                    'Statement': [
                                        {
                                            'Effect': 'Allow',
                                            'Action': [
                                                'dynamodb:GetItem',
                                                'dynamodb:PutItem',
                                                'dynamodb:Scan',
                                                'dynamodb:UpdateItem',
                                                'dynamodb:DeleteItem'
                                            ],
                                            'Resource': {'Fn::GetAtt': ['RangerTable', 'Arn']}
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                },
                'RangerLambda': {
                    'Type': 'AWS::Lambda::Function',
                    'Properties': {
                        'FunctionName': f'{self.project_name}-{self.environment}',
                        'Runtime': 'python3.9',
                        'Handler': 'index.lambda_handler',
                        'Role': {'Fn::GetAtt': ['LambdaExecutionRole', 'Arn']},
                        'Code': {
                            'ZipFile': self.lambda_code
                        },
                        'Timeout': 30,
                        'MemorySize': 128,
                        'Environment': {
                            'Variables': {
                                'TABLE_NAME': {'Ref': 'RangerTable'}
                            }
                        }
                    }
                },
                'ApiGateway': {
                    'Type': 'AWS::ApiGateway::RestApi',
                    'Properties': {
                        'Name': f'{self.project_name}-{self.environment}',
                        'Description': 'API for Cyrene Ranger Tracker'
                    }
                },
                'ApiResource': {
                    'Type': 'AWS::ApiGateway::Resource',
                    'Properties': {
                        'RestApiId': {'Ref': 'ApiGateway'},
                        'ParentId': {'Fn::GetAtt': ['ApiGateway', 'RootResourceId']},
                        'PathPart': 'rangers'
                    }
                },
                'ApiMethod': {
                    'Type': 'AWS::ApiGateway::Method',
                    'Properties': {
                        'RestApiId': {'Ref': 'ApiGateway'},
                        'ResourceId': {'Ref': 'ApiResource'},
                        'HttpMethod': 'ANY',
                        'AuthorizationType': 'NONE',
                        'Integration': {
                            'Type': 'AWS_PROXY',
                            'IntegrationHttpMethod': 'POST',
                            'Uri': {
                                'Fn::Sub': 'arn:aws:apigateway:${AWS::Region}:lambda:path/2015-03-31/functions/${RangerLambda.Arn}/invocations'
                            }
                        }
                    }
                },
                'LambdaPermission': {
                    'Type': 'AWS::Lambda::Permission',
                    'Properties': {
                        'FunctionName': {'Ref': 'RangerLambda'},
                        'Action': 'lambda:InvokeFunction',
                        'Principal': 'apigateway.amazonaws.com',
                        'SourceArn': {
                            'Fn::Sub': 'arn:aws:execute-api:${AWS::Region}:${AWS::AccountId}:${ApiGateway}/*/*'
                        }
                    }
                },
                'ApiDeployment': {
                    'Type': 'AWS::ApiGateway::Deployment',
                    'DependsOn': 'ApiMethod',
                    'Properties': {
                        'RestApiId': {'Ref': 'ApiGateway'},
                        'StageName': self.environment
                    }
                }
            },
            'Outputs': {
                'ApiGatewayUrl': {
                    'Description': 'API Gateway URL',
                    'Value': {
                        'Fn::Sub': 'https://${ApiGateway}.execute-api.${AWS::Region}.amazonaws.com/${Environment}/rangers'
                    },
                    'Export': {
                        'Name': {'Fn::Sub': '${ProjectName}-${Environment}-lambda-api-url'}
                    }
                },
                'DynamoDBTable': {
                    'Description': 'DynamoDB Table Name',
                    'Value': {'Ref': 'RangerTable'},
                    'Export': {
                        'Name': {'Fn::Sub': '${ProjectName}-${Environment}-lambda-table-name'}
                    }
                }
            }
        }
        return template
    
    def deploy(self):
        """Deploy the Lambda function and API Gateway"""
        print("🚀 Deploying Lambda function and API Gateway...")
        
        # Create CloudFormation template
        template = self.create_cloudformation_template()
        
        # Deploy CloudFormation stack
        try:
            response = self.cloudformation.create_stack(
                StackName=self.stack_name,
                TemplateBody=json.dumps(template),
                Capabilities=['CAPABILITY_NAMED_IAM'],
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
            
            print("✅ Lambda and API Gateway deployed successfully!")
            print(f"🌐 API Gateway URL: {outputs['ApiGatewayUrl']}")
            print(f"🗄️  DynamoDB Table: {outputs['DynamoDBTable']}")
            
            # Update web config
            self.update_web_config(outputs['ApiGatewayUrl'])
            
            return outputs
            
        except self.cloudformation.exceptions.AlreadyExistsException:
            print(f"📦 Updating existing stack: {self.stack_name}")
            
            response = self.cloudformation.update_stack(
                StackName=self.stack_name,
                TemplateBody=json.dumps(template),
                Capabilities=['CAPABILITY_NAMED_IAM']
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
            
            print("✅ Lambda and API Gateway updated successfully!")
            print(f"🌐 API Gateway URL: {outputs['ApiGatewayUrl']}")
            print(f"🗄️  DynamoDB Table: {outputs['DynamoDBTable']}")
            
            # Update web config
            self.update_web_config(outputs['ApiGatewayUrl'])
            
            return outputs
    
    def update_web_config(self, api_url):
        """Update the web config file with the new API URL"""
        config_path = '../web_config.json'
        config = {
            'web_api': {
                'enabled': True,
                'url': api_url,
                'timeout': 5
            }
        }
        
        try:
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)
            print(f"✅ Updated {config_path} with new API URL")
        except Exception as e:
            print(f"⚠️  Could not update {config_path}: {e}")

if __name__ == '__main__':
    deployer = LambdaDeployer()
    deployer.deploy()
