"""
Flight Schedule Pro Data Downloader - Backend API
"""
import os
import csv
import io
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, Response
import requests

app = Flask(__name__)

# Configuration
FSP_API_KEY = os.environ.get('FSP_API_KEY', '')
FSP_OPERATOR_ID = os.environ.get('FSP_OPERATOR_ID', '')

# Base URLs for FSP APIs
BASE_URLS = {
    'core': 'https://usc-api.flightschedulepro.com/core/v1.0',
    'scheduling': 'https://usc-api.flightschedulepro.com/scheduling/v1.0',
    'reports': 'https://usc-api.flightschedulepro.com/reports/v1.0'
}


def get_headers():
    """Get headers for FSP API requests"""
    return {
        'x-subscription-key': FSP_API_KEY,
        'Content-Type': 'application/json'
    }


def fetch_all_pages(url, params=None, limit=100):
    """Fetch all pages of data from a paginated endpoint"""
    if params is None:
        params = {}

    all_items = []
    offset = 0

    while True:
        params['offset'] = offset
        params['limit'] = limit

        response = requests.get(url, headers=get_headers(), params=params, timeout=30)

        if response.status_code != 200:
            return {'error': response.text, 'status_code': response.status_code}

        data = response.json()
        items = data.get('items', [])
        all_items.extend(items)

        total_items = data.get('totalItems', 0)

        if offset + len(items) >= total_items:
            break

        offset += limit

    return {'items': all_items, 'totalItems': len(all_items)}


def flatten_dict(d, parent_key='', sep='_'):
    """Flatten nested dictionary for CSV export"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        elif isinstance(v, list):
            items.append((new_key, str(v)))
        else:
            items.append((new_key, v))
    return dict(items)


def generate_csv(data, filename):
    """Generate CSV response from data"""
    if not data:
        return Response("No data available", mimetype='text/plain')

    # Flatten all items
    flat_data = [flatten_dict(item) for item in data]

    # Get all unique keys
    all_keys = set()
    for item in flat_data:
        all_keys.update(item.keys())
    all_keys = sorted(list(all_keys))

    # Generate CSV
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=all_keys, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(flat_data)

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()})


@app.route('/api/config')
def get_config():
    """Get current configuration status"""
    return jsonify({
        'configured': bool(FSP_API_KEY and FSP_OPERATOR_ID),
        'operatorId': FSP_OPERATOR_ID if FSP_OPERATOR_ID else None
    })


# ============== Core API Endpoints ==============

@app.route('/api/aircraft')
def get_aircraft():
    """Fetch all aircraft"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/aircraft"
    params = {'statusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)
    return jsonify(data)


@app.route('/api/aircraft/csv')
def get_aircraft_csv():
    """Download aircraft as CSV"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/aircraft"
    params = {'statusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)

    if 'error' in data:
        return jsonify(data), data.get('status_code', 500)

    return generate_csv(data.get('items', []), 'aircraft.csv')


@app.route('/api/equipment')
def get_equipment():
    """Fetch all equipment"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/equipment"
    params = {'statusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)
    return jsonify(data)


@app.route('/api/equipment/csv')
def get_equipment_csv():
    """Download equipment as CSV"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/equipment"
    params = {'statusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)

    if 'error' in data:
        return jsonify(data), data.get('status_code', 500)

    return generate_csv(data.get('items', []), 'equipment.csv')


@app.route('/api/instructors')
def get_instructors():
    """Fetch all instructors"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/instructors"
    params = {'instructorStatusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)
    return jsonify(data)


@app.route('/api/instructors/csv')
def get_instructors_csv():
    """Download instructors as CSV"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/instructors"
    params = {'instructorStatusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)

    if 'error' in data:
        return jsonify(data), data.get('status_code', 500)

    return generate_csv(data.get('items', []), 'instructors.csv')


@app.route('/api/users')
def get_users():
    """Fetch all users"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/users"
    params = {'statusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)
    return jsonify(data)


@app.route('/api/users/csv')
def get_users_csv():
    """Download users as CSV"""
    url = f"{BASE_URLS['core']}/operators/{FSP_OPERATOR_ID}/users"
    params = {'statusId': request.args.get('statusId', 'Eq:1')}
    data = fetch_all_pages(url, params)

    if 'error' in data:
        return jsonify(data), data.get('status_code', 500)

    return generate_csv(data.get('items', []), 'users.csv')


# ============== Scheduling API Endpoints ==============

@app.route('/api/reservations')
def get_reservations():
    """Fetch reservations with optional date filtering"""
    url = f"{BASE_URLS['scheduling']}/operators/{FSP_OPERATOR_ID}/reservations"

    params = {}

    # Date filtering
    start_date = request.args.get('startDate')
    end_date = request.args.get('endDate')

    if start_date:
        params['startTime'] = f"Gte:{start_date}T00:00:00"
    if end_date:
        params['endTime'] = f"Lte:{end_date}T23:59:59"

    # Display type filter (0=Standard, 1=Maintenance, 2=Class, 3=Meeting, 10=Instructor Time Off)
    display_type = request.args.get('displayTypeId')
    if display_type:
        params['displayTypeId'] = f"Eq:{display_type}"

    data = fetch_all_pages(url, params, limit=250)
    return jsonify(data)


@app.route('/api/reservations/csv')
def get_reservations_csv():
    """Download reservations as CSV"""
    url = f"{BASE_URLS['scheduling']}/operators/{FSP_OPERATOR_ID}/reservations"

    params = {}

    start_date = request.args.get('startDate')
    end_date = request.args.get('endDate')

    if start_date:
        params['startTime'] = f"Gte:{start_date}T00:00:00"
    if end_date:
        params['endTime'] = f"Lte:{end_date}T23:59:59"

    display_type = request.args.get('displayTypeId')
    if display_type:
        params['displayTypeId'] = f"Eq:{display_type}"

    data = fetch_all_pages(url, params, limit=250)

    if 'error' in data:
        return jsonify(data), data.get('status_code', 500)

    date_suffix = f"_{start_date}_to_{end_date}" if start_date and end_date else ""
    return generate_csv(data.get('items', []), f'reservations{date_suffix}.csv')


# ============== Reporting API Endpoints ==============

REPORT_ENDPOINTS = {
    'flights': {'path': 'flights', 'date_param': 'FlightDate'},
    'flightsegments': {'path': 'flightsegments', 'date_param': 'FlightDate'},
    'people': {'path': 'people', 'date_param': 'CreatedDate'},
    'invoices': {'path': 'invoices', 'date_param': 'InvoiceDate'},
    'aircraftlogbook': {'path': 'aircraftlogbookentries', 'date_param': 'CreatedDate'},
    'squawks': {'path': 'squawks', 'date_param': None},
    'maintenancereminders': {'path': 'maintenancereminderstatus', 'date_param': 'DueDate'},
    'trainingsessions': {'path': 'trainingsessions', 'date_param': 'SessionDate'},
    'studentprogress': {'path': 'studentprogress', 'date_param': 'EnrollmentDate'},
    'workorders': {'path': 'workorders', 'date_param': 'CreatedDate'},
    'parts': {'path': 'parts', 'date_param': None},
    'creditdebitmemos': {'path': 'creditdebitmemos', 'date_param': 'MemoDate'},
}


@app.route('/api/reports/<report_type>')
def get_report(report_type):
    """Fetch report data"""
    if report_type not in REPORT_ENDPOINTS:
        return jsonify({'error': f'Unknown report type: {report_type}'}), 400

    endpoint = REPORT_ENDPOINTS[report_type]
    url = f"{BASE_URLS['reports']}/operators/{FSP_OPERATOR_ID}/{endpoint['path']}"

    params = {}

    # Date filtering if supported
    if endpoint['date_param']:
        start_date = request.args.get('startDate')
        if start_date:
            params[endpoint['date_param']] = f"Gte:{start_date}"

    data = fetch_all_pages(url, params)
    return jsonify(data)


@app.route('/api/reports/<report_type>/csv')
def get_report_csv(report_type):
    """Download report as CSV"""
    if report_type not in REPORT_ENDPOINTS:
        return jsonify({'error': f'Unknown report type: {report_type}'}), 400

    endpoint = REPORT_ENDPOINTS[report_type]
    url = f"{BASE_URLS['reports']}/operators/{FSP_OPERATOR_ID}/{endpoint['path']}"

    params = {}

    if endpoint['date_param']:
        start_date = request.args.get('startDate')
        if start_date:
            params[endpoint['date_param']] = f"Gte:{start_date}"

    data = fetch_all_pages(url, params)

    if 'error' in data:
        return jsonify(data), data.get('status_code', 500)

    return generate_csv(data.get('items', []), f'{report_type}.csv')


@app.route('/api/reports')
def list_reports():
    """List available report types"""
    return jsonify({
        'reports': [
            {'id': 'flights', 'name': 'Flight Details', 'dateFilter': True},
            {'id': 'flightsegments', 'name': 'Flight Segments', 'dateFilter': True},
            {'id': 'people', 'name': 'People', 'dateFilter': True},
            {'id': 'invoices', 'name': 'Invoices', 'dateFilter': True},
            {'id': 'aircraftlogbook', 'name': 'Aircraft Logbook Entries', 'dateFilter': True},
            {'id': 'squawks', 'name': 'Squawks', 'dateFilter': False},
            {'id': 'maintenancereminders', 'name': 'Maintenance Reminders Status', 'dateFilter': True},
            {'id': 'trainingsessions', 'name': 'Training Sessions', 'dateFilter': True},
            {'id': 'studentprogress', 'name': 'Student Progress', 'dateFilter': True},
            {'id': 'workorders', 'name': 'Work Orders', 'dateFilter': True},
            {'id': 'parts', 'name': 'Parts', 'dateFilter': False},
            {'id': 'creditdebitmemos', 'name': 'Credit/Debit Memos', 'dateFilter': True},
        ]
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
