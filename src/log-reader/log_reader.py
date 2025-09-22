import boto3
import os
import json

dynamodb = boto3.resource('dynamodb')

def handler(event, context):
    try:
        table_name = os.environ.get('DYNAMODB_TABLE')
        if not table_name:
            raise ValueError("DYNAMODB_TABLE environment variable not set.")
            
        table = dynamodb.Table(table_name)

        response = table.scan()
        items = response.get('Items', [])
        
        sorted_items = sorted(items, key=lambda x: x['timestamp'], reverse=True)
        
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(sorted_items)
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'message': 'An internal error occurred.'})
        }
