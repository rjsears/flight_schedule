// Flight Schedule Pro Data Downloader - Frontend

const API_BASE = '/api';

// Utility functions
function showLoading() {
    document.getElementById('loading').classList.remove('hidden');
}

function hideLoading() {
    document.getElementById('loading').classList.add('hidden');
}

function formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleString();
}

function truncate(str, length = 50) {
    if (!str) return '';
    str = String(str);
    return str.length > length ? str.substring(0, length) + '...' : str;
}

// Build table from data
function buildTable(items, columns) {
    if (!items || items.length === 0) {
        return '<p>No data found</p>';
    }

    // If columns not specified, use keys from first item
    if (!columns) {
        columns = Object.keys(items[0]).slice(0, 8); // Limit to 8 columns
    }

    let html = `<p class="result-count">Found ${items.length} records</p>`;
    html += '<table><thead><tr>';

    columns.forEach(col => {
        html += `<th>${col}</th>`;
    });

    html += '</tr></thead><tbody>';

    items.forEach(item => {
        html += '<tr>';
        columns.forEach(col => {
            let value = item[col];

            // Handle nested objects
            if (typeof value === 'object' && value !== null) {
                value = value.name || value.id || JSON.stringify(value);
            }

            // Format dates
            if (col.toLowerCase().includes('time') || col.toLowerCase().includes('date')) {
                value = formatDate(value);
            }

            html += `<td>${truncate(value)}</td>`;
        });
        html += '</tr>';
    });

    html += '</tbody></table>';
    return html;
}

// Check configuration
async function checkConfig() {
    try {
        const response = await fetch(`${API_BASE}/config`);
        const data = await response.json();

        const statusEl = document.getElementById('config-status');
        if (data.configured) {
            statusEl.className = 'config-status configured';
            statusEl.textContent = `Connected - Operator ID: ${data.operatorId}`;
        } else {
            statusEl.className = 'config-status not-configured';
            statusEl.textContent = 'Not configured - Set FSP_API_KEY and FSP_OPERATOR_ID environment variables';
        }
    } catch (error) {
        console.error('Config check failed:', error);
    }
}

// Load available reports
async function loadReportTypes() {
    try {
        const response = await fetch(`${API_BASE}/reports`);
        const data = await response.json();

        const select = document.getElementById('report-type');
        data.reports.forEach(report => {
            const option = document.createElement('option');
            option.value = report.id;
            option.textContent = report.name;
            option.dataset.hasDateFilter = report.dateFilter;
            select.appendChild(option);
        });
    } catch (error) {
        console.error('Failed to load report types:', error);
    }
}

// Reservations
async function loadReservations() {
    const startDate = document.getElementById('res-start-date').value;
    const endDate = document.getElementById('res-end-date').value;
    const displayType = document.getElementById('res-type').value;

    const params = new URLSearchParams();
    if (startDate) params.append('startDate', startDate);
    if (endDate) params.append('endDate', endDate);
    if (displayType) params.append('displayTypeId', displayType);

    showLoading();
    try {
        const response = await fetch(`${API_BASE}/reservations?${params}`);
        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        const resultEl = document.getElementById('reservations-result');
        resultEl.innerHTML = buildTable(data.items, [
            'reservationId', 'startTime', 'endTime', 'displayName', 'reservationType'
        ]);
        resultEl.classList.add('active');
    } catch (error) {
        document.getElementById('reservations-result').innerHTML =
            `<div class="error-message">Error: ${error.message}</div>`;
        document.getElementById('reservations-result').classList.add('active');
    }
    hideLoading();
}

function downloadReservationsCSV() {
    const startDate = document.getElementById('res-start-date').value;
    const endDate = document.getElementById('res-end-date').value;
    const displayType = document.getElementById('res-type').value;

    const params = new URLSearchParams();
    if (startDate) params.append('startDate', startDate);
    if (endDate) params.append('endDate', endDate);
    if (displayType) params.append('displayTypeId', displayType);

    window.location.href = `${API_BASE}/reservations/csv?${params}`;
}

// Core Data
async function loadData(type) {
    showLoading();
    try {
        const response = await fetch(`${API_BASE}/${type}`);
        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        const resultEl = document.getElementById('core-result');
        resultEl.innerHTML = buildTable(data.items);
        resultEl.classList.add('active');
    } catch (error) {
        document.getElementById('core-result').innerHTML =
            `<div class="error-message">Error: ${error.message}</div>`;
        document.getElementById('core-result').classList.add('active');
    }
    hideLoading();
}

function downloadCSV(type) {
    window.location.href = `${API_BASE}/${type}/csv`;
}

// Reports
async function loadReport() {
    const reportType = document.getElementById('report-type').value;
    const startDate = document.getElementById('report-start-date').value;

    if (!reportType) {
        alert('Please select a report type');
        return;
    }

    const params = new URLSearchParams();
    if (startDate) params.append('startDate', startDate);

    showLoading();
    try {
        const response = await fetch(`${API_BASE}/reports/${reportType}?${params}`);
        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        const resultEl = document.getElementById('reports-result');
        resultEl.innerHTML = buildTable(data.items);
        resultEl.classList.add('active');
    } catch (error) {
        document.getElementById('reports-result').innerHTML =
            `<div class="error-message">Error: ${error.message}</div>`;
        document.getElementById('reports-result').classList.add('active');
    }
    hideLoading();
}

function downloadReportCSV() {
    const reportType = document.getElementById('report-type').value;
    const startDate = document.getElementById('report-start-date').value;

    if (!reportType) {
        alert('Please select a report type');
        return;
    }

    const params = new URLSearchParams();
    if (startDate) params.append('startDate', startDate);

    window.location.href = `${API_BASE}/reports/${reportType}/csv?${params}`;
}

// Set default dates (last 30 days)
function setDefaultDates() {
    const today = new Date();
    const thirtyDaysAgo = new Date(today);
    thirtyDaysAgo.setDate(thirtyDaysAgo.getDate() - 30);

    const formatForInput = (date) => date.toISOString().split('T')[0];

    document.getElementById('res-start-date').value = formatForInput(thirtyDaysAgo);
    document.getElementById('res-end-date').value = formatForInput(today);
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkConfig();
    loadReportTypes();
    setDefaultDates();
});
