// Dashboard specific JavaScript

let metricsChart = null;
let activityInterval = null;

document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
    startRealtimeUpdates();
});

function initializeDashboard() {
    // Initialize metrics chart
    const ctx = document.getElementById('metricsChart').getContext('2d');
    metricsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'CPU %',
                data: [],
                borderColor: 'rgb(255, 99, 132)',
                tension: 0.1
            }, {
                label: 'Mémoire %',
                data: [],
                borderColor: 'rgb(54, 162, 235)',
                tension: 0.1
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
            }
        }
    });
    
    // Load initial data
    loadDashboardData();
}

async function loadDashboardData() {
    try {
        // Request metrics
        socket.emit('request_metrics');
        
        // Load recent activity
        const activity = await apiCall('/activity/recent');
        updateActivityFeed(activity.data);
        
    } catch (error) {
        console.error('Failed to load dashboard data:', error);
    }
}

function startRealtimeUpdates() {
    // Update every 5 seconds
    activityInterval = setInterval(() => {
        socket.emit('request_metrics');
    }, 5000);
}

// Update metrics chart
window.updateMetrics = function(metrics) {
    if (!metricsChart) return;
    
    const now = new Date().toLocaleTimeString();
    
    // Keep only last 20 data points
    if (metricsChart.data.labels.length > 20) {
        metricsChart.data.labels.shift();
        metricsChart.data.datasets.forEach(dataset => {
            dataset.data.shift();
        });
    }
    
    metricsChart.data.labels.push(now);
    metricsChart.data.datasets[0].data.push(metrics.cpu_percent || 0);
    metricsChart.data.datasets[1].data.push(metrics.memory_percent || 0);
    
    metricsChart.update('none'); // Update without animation
};

function updateActivityFeed(activities) {
    const feed = document.getElementById('activity-feed');
    if (!feed) return;
    
    feed.innerHTML = '';
    activities.forEach(activity => {
        const item = document.createElement('div');
        item.className = 'activity-item fade-in';
        item.innerHTML = `
            <span class="badge bg-${activity.type === 'project' ? 'primary' : 'info'}">
                ${activity.type}
            </span>
            <span class="activity-time">${activity.timestamp}</span>
            <span class="activity-message">${activity.message}</span>
        `;
        feed.appendChild(item);
    });
}

// Modal handlers
window.showCreateProjectModal = function() {
    const modal = new bootstrap.Modal(document.getElementById('createProjectModal'));
    modal.show();
};

window.showCreateAgentModal = function() {
    const modal = new bootstrap.Modal(document.getElementById('createAgentModal'));
    // Load projects for dropdown
    loadProjectsForModal();
    modal.show();
};

window.showCreateTaskModal = function() {
    const modal = new bootstrap.Modal(document.getElementById('createTaskModal'));
    // Load projects and agents for dropdowns
    loadProjectsForModal();
    loadAgentsForModal();
    modal.show();
};

async function loadProjectsForModal() {
    try {
        const result = await apiCall('/projects');
        if (result.success) {
            const selects = document.querySelectorAll('#agentProject, #taskProject');
            selects.forEach(select => {
                select.innerHTML = '<option value="">Sélectionner un projet</option>';
                result.data.forEach(project => {
                    select.innerHTML += `<option value="${project.id}">${project.name}</option>`;
                });
            });
        }
    } catch (error) {
        console.error('Failed to load projects:', error);
    }
}

async function loadAgentsForModal() {
    try {
        const result = await apiCall('/agents');
        if (result.success) {
            const select = document.getElementById('taskAgents');
            select.innerHTML = '';
            result.data.forEach(agent => {
                select.innerHTML += `<option value="${agent.id}">${agent.name} (${agent.type})</option>`;
            });
        }
    } catch (error) {
        console.error('Failed to load agents:', error);
    }
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (activityInterval) {
        clearInterval(activityInterval);
    }
});