import boto3
import requests
import os
import json
import concurrent.futures
from datetime import datetime
import uuid

REGION_CONFIG = {   
    'IN-SO':   {'aws_region': 'ap-south-2',   'worker_arn': os.environ.get('WORKER_ARN_AP_SOUTH_2')},
    'DE':      {'aws_region': 'eu-central-1', 'worker_arn': os.environ.get('WORKER_ARN_EU_CENTRAL_1')},
    'FR':      {'aws_region': 'eu-west-3',    'worker_arn': os.environ.get('WORKER_ARN_EU_WEST_3')},
    'US-OR':   {'aws_region': 'us-west-2',    'worker_arn': os.environ.get('WORKER_ARN_US_WEST_2')}
}
API_KEYS = {
    'IN-SO':   os.environ.get('EM_API_KEY_IN_SO'),
    'DE':      os.environ.get('EM_API_KEY_DE'),
    'FR':      os.environ.get('EM_API_KEY_FR'), 
    'US-BPA':   os.environ.get('EM_API_KEY_US_BPA'),
}

def fetch_carbon_intensity(zone):
    api_key = API_KEYS.get(zone)
    if not api_key: return {'zone': zone, 'carbonIntensity': float('inf')}
    url = f"https://api-access.electricitymaps.com/free-tier/carbon-intensity/latest?zone={zone}"
    try:
        response = requests.get(url, headers={'auth-token': api_key}, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching for zone {zone}: {e}")
        return {'zone': zone, 'carbonIntensity': float('inf')}

def handler(event, context):
    
    dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
    table = dynamodb.Table(os.environ['DYNAMODB_TABLE'])

    execution_id = str(uuid.uuid4())
    trigger_type = 'auto' if event.get('source') == 'aws.events' else 'manual'

    with concurrent.futures.ThreadPoolExecutor() as executor:
        results = list(executor.map(fetch_carbon_intensity, REGION_CONFIG.keys()))

    valid_results = [r for r in results if r.get('carbonIntensity') is not None and r.get('carbonIntensity') != float('inf')]
    if not valid_results:
        table.put_item(Item={
            'executionId': execution_id, 'timestamp': datetime.utcnow().isoformat(),
            'triggerType': trigger_type, 'decision': 'Failed to fetch carbon data from all sources.',
            'status': 'FAILED'
        })
        return {'statusCode': 503, 'body': json.dumps({'message': 'Could not fetch carbon data.'})}

    best_region_data = min(valid_results, key=lambda x: x['carbonIntensity'])
    best_zone = best_region_data['zone']
    min_intensity = best_region_data['carbonIntensity']
    worker_config = REGION_CONFIG[best_zone]
    worker_arn = worker_config['worker_arn']
    worker_region = worker_config['aws_region']

    decision_text = f"Routing to {worker_region} ({best_zone}) @ {min_intensity:.2f} gCO₂/kWh"

    table.put_item(Item={
        'executionId': execution_id, 'timestamp': datetime.utcnow().isoformat(),
        'triggerType': trigger_type, 'decision': decision_text,
        'status': 'DECIDED'
    })

    if not worker_arn:
        return {'statusCode': 500, 'body': json.dumps({'message': f"Worker ARN for {best_zone} not configured."})}

    lambda_client_for_invoke = boto3.client('lambda', region_name=worker_region)
    try:
        lambda_client_for_invoke.invoke(
            FunctionName=worker_arn, InvocationType='Event',
            Payload=json.dumps({'executionId': execution_id})
        )
    except Exception as e:
        print(f"Failed to invoke worker {worker_arn} in region {worker_region}. Error: {e}")
        table.update_item(
            Key={'executionId': execution_id}, UpdateExpression="SET #st = :s",
            ExpressionAttributeNames={'#st': 'status'}, ExpressionAttributeValues={':s': 'FAILED'}
        )
        return {'statusCode': 500, 'body': json.dumps({'message': 'Failed to invoke worker function.'})}

    return {
        'statusCode': 200, 'headers': {'Access-control-Allow-Origin': '*'},
        'body': json.dumps({
            'message': 'Task routed to the cleanest region.',
            'region': worker_region, 'intensity': min_intensity
        })
    }

