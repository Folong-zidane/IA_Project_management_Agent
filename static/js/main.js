// Main JavaScript file for Multi-Agent System

// Global variables
let socket = null;
let currentProject = null;
let currentAgent = null;

// Initialize on document ready
document.addEventListener('DOMContentLoaded', function() {
    initializeSocketIO();
    initializeTooltips();
    initializeEventHandlers();
    loadInitialData();
});

// Socket.IO initialization
function initializeSocketIO() {
    socket = io();
    
    socket.on('connect', function() {
        console.log('Connected to server');
        updateConnectionStatus(true);
    });
    
    socket.on('disconnect', function() {
        console.log('Disconnected from server');
        updateConnectionStatus(false);
    });
    
    socket.on('status', function(data) {
        console.log('Status update:', data);
    });
    
    socket.on('metrics_update', function(data) {
        if (window.updateMetrics) {
            window.updateMetrics(data);
        }
    });
    
    socket.on('project_update', function(data) {
        if (window.updateProjectData) {
            window.updateProjectData(data);
        }
    });
    
    socket.on('agent_update', function(data) {
        if (window.updateAgentData) {
            window.updateAgentData(data);
        }
    });
}

// Initialize Bootstrap tooltips
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Initialize global event handlers
function initializeEventHandlers() {
    // Handle form submissions with AJAX
    document.querySelectorAll('form[data-ajax="true"]').forEach(form => {
        form.addEventListener('submit', handleAjaxFormSubmit);
    });
    
    // Handle delete confirmations
    document.addEventListener('click', function(e) {
        if (e.target.matches('[data-confirm]')) {
            e.preventDefault();
            const message = e.target.getAttribute('data-confirm');
            if (confirm(message)) {
                const action = e.target.getAttribute('data-action');
                if (action) {
                    window[action](e.target);
                }
            }
        }
    });
}

// Load initial data
function loadInitialData() {
    // Load projects for dropdowns
    loadProjects();
    
    // Load agents for dropdowns
    loadAgents();
}

// AJAX form submission handler
function handleAjaxFormSubmit(e) {
    e.preventDefault();
    
    const form = e.target;
    const formData = new FormData(form);
    const data = Object.fromEntries(formData);
    
    const url = form.getAttribute('action') || form.getAttribute('data-url');
    const method = form.getAttribute('method') || 'POST';
    
    fetch(url, {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        if (result.success) {
            showNotification('success', result.message || 'Opération réussie');
            if (form.getAttribute('data-refresh')) {
                location.reload();
            }
            if (form.getAttribute('data-redirect')) {
                window.location.href = form.getAttribute('data-redirect');
            }
            if (form.getAttribute('data-callback')) {
                window[form.getAttribute('data-callback')](result);
            }
        } else {
            showNotification('error', result.error || 'Une erreur est survenue');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('error', 'Erreur de connexion au serveur');
    });
}

// API Functions
async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        }
    };
    
    if (data && method !== 'GET') {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(`/api${endpoint}`, options);
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.error || 'API Error');
        }
        
        return result;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// Load projects
async function loadProjects() {
    try {
        const result = await apiCall('/projects');
        if (result.success) {
            updateProjectDropdowns(result.data);
        }
    } catch (error) {
        console.error('Failed to load projects:', error);
    }
}

// Load agents
async function loadAgents() {
    try {
        const result = await apiCall('/agents');
        if (result.success) {
            updateAgentDropdowns(result.data);
        }
    } catch (error) {
        console.error('Failed to load agents:', error);
    }
}

// Update project dropdowns
function updateProjectDropdowns(projects) {
    const dropdowns = document.querySelectorAll('select[data-type="project"]');
    dropdowns.forEach(dropdown => {
        dropdown.innerHTML = '<option value="">Sélectionner un projet</option>';
        projects.forEach(project => {
            const option = document.createElement('option');
            option.value = project.id;
            option.textContent = project.name;
            dropdown.appendChild(option);
        });
    });
}

// Update agent dropdowns
function updateAgentDropdowns(agents) {
    const dropdowns = document.querySelectorAll('select[data-type="agent"]');
    dropdowns.forEach(dropdown => {
        dropdown.innerHTML = '<option value="">Sélectionner un agent</option>';
        agents.forEach(agent => {
            const option = document.createElement('option');
            option.value = agent.id;
            option.textContent = `${agent.name} (${agent.type})`;
            dropdown.appendChild(option);
        });
    });
}

// Show notification
function showNotification(type, message) {
    const alertClass = type === 'success' ? 'alert-success' : 
                      type === 'error' ? 'alert-danger' : 
                      type === 'warning' ? 'alert-warning' : 'alert-info';
    
    const alert = document.createElement('div');
    alert.className = `alert ${alertClass} alert-dismissible fade show position-fixed top-0 end-0 m-3`;
    alert.style.zIndex = '9999';
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alert);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        alert.remove();
    }, 5000);
}

// Update connection status
function updateConnectionStatus(connected) {
    const indicator = document.getElementById('connectionIndicator');
    if (indicator) {
        indicator.className = connected ? 'status-indicator active' : 'status-indicator inactive';
        indicator.title = connected ? 'Connecté' : 'Déconnecté';
    }
}

// Utility functions
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('fr-FR') + ' ' + date.toLocaleTimeString('fr-FR');
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Export functions for use in other scripts
window.apiCall = apiCall;
window.showNotification = showNotification;
window.formatDate = formatDate;
window.formatBytes = formatBytes;


window.showCreateProjectModal = function() {
    const modal = new bootstrap.Modal(document.getElementById('createProjectModal'));
    modal.show();
};
window.showCreateAgentModal = function() {
    const modal = new bootstrap.Modal(document.getElementById('createAgentModal'));
    modal.show();
};
window.showCreateTaskModal = function() {
    const modal = new bootstrap.Modal(document.getElementById('createTaskModal'));
    modal.show();
};