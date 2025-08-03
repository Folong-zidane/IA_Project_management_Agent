// Monitoring page JavaScript

let cpuGauge, memoryGauge, diskGauge, networkGauge;
let performanceChart, agentActivityChart;
let updateInterval;

document.addEventListener('DOMContentLoaded', function() {
    initializeMonitoring();
    startMonitoringUpdates();
});

function initializeMonitoring() {
    // Initialize gauges
    initializeGauges();
    
    // Initialize charts
    initializeCharts();
    
    // Load initial data
    loadMonitoringData();
}

function initializeGauges() {
    const gaugeOptions = {
        angle: -0.2,
        lineWidth: 0.2,
        radiusScale: 0.75,
        pointer: {
            length: 0.6,
            strokeWidth: 0.035,
            color: '#000000'
        },
        limitMax: false,
        limitMin: false,
        colorStart: '#6FADCF',
        colorStop: '#8FC0DA',
        strokeColor: '#E0E0E0',
        generateGradient: true,
        highDpiSupport: true,
        staticZones: [
            {strokeStyle: "#30B32D", min: 0, max: 60},
            {strokeStyle: "#FFDD00", min: 60, max: 80},
            {strokeStyle: "#F03E3E", min: 80, max: 100}
        ]
    };
    
    // CPU Gauge
    const cpuCanvas = document.getElementById('cpuGauge');
    cpuGauge = new Gauge(cpuCanvas).setOptions(gaugeOptions);
    cpuGauge.maxValue = 100;
    cpuGauge.setMinValue(0);
    cpuGauge.animationSpeed = 32;
    
    // Memory Gauge
    const memoryCanvas = document.getElementById('memoryGauge');
    memoryGauge = new Gauge(memoryCanvas).setOptions(gaugeOptions);
    memoryGauge.maxValue = 100;
    memoryGauge.setMinValue(0);
    memoryGauge.animationSpeed = 32;
    
    // Disk Gauge
    const diskCanvas = document.getElementById('diskGauge');
    diskGauge = new Gauge(diskCanvas).setOptions(gaugeOptions);
    diskGauge.maxValue = 100;
    diskGauge.setMinValue(0);
    diskGauge.animationSpeed = 32;
    
    // Network Gauge (different scale)
    const networkCanvas = document.getElementById('networkGauge');
    networkGauge = new Gauge(networkCanvas).setOptions({
        ...gaugeOptions,
        staticZones: [
            {strokeStyle: "#30B32D", min: 0, max: 100},
            {strokeStyle: "#FFDD00", min: 100, max: 500},
            {strokeStyle: "#F03E3E", min: 500, max: 1000}
        ]
    });
    networkGauge.maxValue = 1000;
    networkGauge.setMinValue(0);
    networkGauge.animationSpeed = 32;
}

function initializeCharts() {
    // Performance Chart
    const perfCtx = document.getElementById('performanceChart').getContext('2d');
    performanceChart = new Chart(perfCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'CPU %',
                data: [],
                borderColor: 'rgb(255, 99, 132)',
                backgroundColor: 'rgba(255, 99, 132, 0.1)',
                tension: 0.4
            }, {
                label: 'Mémoire %',
                data: [],
                borderColor: 'rgb(54, 162, 235)',
                backgroundColor: 'rgba(54, 162, 235, 0.1)',
                tension: 0.4
            }, {
                label: 'Disque %',
                data: [],
                borderColor: 'rgb(255, 206, 86)',
                backgroundColor: 'rgba(255, 206, 86, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100
                }
            },
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
    
    // Agent Activity Chart
    const activityCtx = document.getElementById('agentActivityChart').getContext('2d');
    agentActivityChart = new Chart(activityCtx, {
        type: 'bar',
        data: {
            labels: ['Developer', 'Architect', 'Analyzer', 'Coordinator', 'Tester', 'Reviewer'],
            datasets: [{
                label: 'Agents Actifs',
                data: [0, 0, 0, 0, 0, 0],
                                backgroundColor: [
                    'rgba(54, 162, 235, 0.7)',
                    'rgba(255, 206, 86, 0.7)',
                    'rgba(75, 192, 192, 0.7)',
                    'rgba(153, 102, 255, 0.7)',
                    'rgba(255, 99, 132, 0.7)',
                    'rgba(255, 159, 64, 0.7)'
                ]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: {
                legend: { display: false }
            }
        }
    });
}

function startMonitoringUpdates() {
    updateInterval = setInterval(loadMonitoringData, 5000);
}

async function loadMonitoringData() {
    try {
        // Demande les métriques système en temps réel via l'API
        const metricsRes = await apiCall('/monitoring/metrics');
        if (metricsRes.success && metricsRes.data) {
            updateGauges(metricsRes.data);
            updatePerformanceChart(metricsRes.data);
        }

        // Simule l'activité des agents (à remplacer par une vraie API si dispo)
        if (window.agentActivityChart) {
            // Exemple de données fictives
            window.agentActivityChart.data.datasets[0].data = [
                Math.floor(Math.random() * 10),
                Math.floor(Math.random() * 5),
                Math.floor(Math.random() * 3),
                Math.floor(Math.random() * 2),
                Math.floor(Math.random() * 4),
                Math.floor(Math.random() * 2)
            ];
            window.agentActivityChart.update();
        }

        // Charger les alertes et logs (à adapter selon votre backend)
        // updateAlerts([...]);
        // updateLogs([...]);
    } catch (error) {
        showNotification('error', 'Erreur lors du chargement des métriques monitoring');
    }
}

function updateGauges(metrics) {
    if (window.cpuGauge && metrics.cpu_percent !== undefined) {
        cpuGauge.set(metrics.cpu_percent);
        document.getElementById('cpuValue').textContent = metrics.cpu_percent + '%';
    }
    if (window.memoryGauge && metrics.memory_percent !== undefined) {
        memoryGauge.set(metrics.memory_percent);
        document.getElementById('memoryValue').textContent = metrics.memory_percent + '%';
    }
    if (window.diskGauge && metrics.disk_percent !== undefined) {
        diskGauge.set(metrics.disk_percent);
        document.getElementById('diskValue').textContent = metrics.disk_percent + '%';
    }
    // Pour le réseau, à adapter selon vos métriques réelles
    if (window.networkGauge && metrics.network_mb_s !== undefined) {
        networkGauge.set(metrics.network_mb_s);
        document.getElementById('networkValue').textContent = metrics.network_mb_s + ' MB/s';
    }
}

function updatePerformanceChart(metrics) {
    if (!window.performanceChart) return;
    const now = new Date().toLocaleTimeString();

    // Limite à 20 points
    if (performanceChart.data.labels.length > 20) {
        performanceChart.data.labels.shift();
        performanceChart.data.datasets.forEach(ds => ds.data.shift());
    }

    performanceChart.data.labels.push(now);
    performanceChart.data.datasets[0].data.push(metrics.cpu_percent || 0);
    performanceChart.data.datasets[1].data.push(metrics.memory_percent || 0);
    performanceChart.data.datasets[2].data.push(metrics.disk_percent || 0);

    performanceChart.update('none');
}

// Optionnel : gestion des alertes et logs
function updateAlerts(alerts) {
    const alertList = document.getElementById('alertList');
    if (!alertList) return;
    alertList.innerHTML = '';
    if (alerts.length === 0) {
        alertList.innerHTML = '<p class="text-muted text-center">Aucune alerte active</p>';
        return;
    }
    alerts.forEach(alert => {
        const div = document.createElement('div');
        div.className = `alert alert-${alert.severity} alert-dismissible`;
        div.innerHTML = `
            <strong>${alert.title}</strong>
            <p class="mb-0">${alert.message}</p>
            <small class="text-muted">${alert.timestamp}</small>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        alertList.appendChild(div);
    });
    document.getElementById('alertCount').textContent = alerts.length;
}

function updateLogs(logs) {
    const logViewer = document.querySelector('#logViewer pre');
    if (!logViewer) return;
    logViewer.textContent = logs.join('\n');
}

// Nettoyage à la fermeture de la page
window.addEventListener('beforeunload', function() {
    if (updateInterval) clearInterval(updateInterval);
});