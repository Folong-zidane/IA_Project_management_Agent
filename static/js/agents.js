// Agents page JavaScript

document.addEventListener('DOMContentLoaded', function() {
    initializeAgentsPage();
});

function initializeAgentsPage() {
    // Initialize create agent form
    const createForm = document.getElementById('createAgentForm');
    if (createForm) {
        createForm.addEventListener('submit', handleCreateAgent);
    }
    
    // Auto-update agent capabilities based on type
    const agentTypeSelect = document.getElementById('agentType');
    if (agentTypeSelect) {
        agentTypeSelect.addEventListener('change', updateAgentCapabilities);
    }
}

async function handleCreateAgent(e) {
    e.preventDefault();
    
    const capabilities = [];
    document.querySelectorAll('input[type="checkbox"]:checked').forEach(cb => {
        if (cb.value) capabilities.push(cb.value);
    });
    
    const formData = {
        type: document.getElementById('agentType').value,
        name: document.getElementById('agentName').value,
        specialization: document.getElementById('agentSpecialization').value,
        project_id: document.getElementById('agentProject').value,
        capabilities: capabilities,
        llm_config: {
            model: document.getElementById('llmModel').value,
            temperature: parseFloat(document.getElementById('llmTemperature').value)
        }
    };
    
    try {
        const result = await apiCall('/agents', 'POST', formData);
        if (result.success) {
            showNotification('success', 'Agent créé avec succès');
            bootstrap.Modal.getInstance(document.getElementById('createAgentModal')).hide();
            setTimeout(() => location.reload(), 1000);
        }
    } catch (error) {
        showNotification('error', error.message);
    }
}

function updateAgentCapabilities() {
    const agentType = document.getElementById('agentType').value;
    const checkboxes = document.querySelectorAll('.form-check-input[type="checkbox"]');
    
    // Reset all checkboxes
    checkboxes.forEach(cb => cb.checked = false);
    
    // Set default capabilities based on agent type
    const defaultCapabilities = {
        developer: ['code_generation', 'debugging', 'refactoring'],
        architect: ['code_generation', 'refactoring', 'documentation'],
        analyzer: ['debugging', 'code_review', 'documentation'],
        coordinator: ['documentation'],
        tester: ['testing', 'debugging'],
        reviewer: ['code_review', 'documentation']
    };
    
    if (defaultCapabilities[agentType]) {
        defaultCapabilities[agentType].forEach(cap => {
            const checkbox = document.querySelector(`input[value="${cap}"]`);
            if (checkbox) checkbox.checked = true;
        });
    }
}

window.viewAgent = async function(agentId) {
    try {
        const result = await apiCall(`/agents/${agentId}`);
        if (result.success) {
            showAgentDetails(result.data);
        }
    } catch (error) {
        showNotification('error', 'Impossible de charger les détails de l\'agent');
    }
};

window.configureAgent = function(agentId) {
    // TODO: Implement agent configuration
    showNotification('info', 'Configuration de l\'agent en cours de développement');
};

window.removeAgent = async function(agentId) {
    if (!confirm('Êtes-vous sûr de vouloir supprimer cet agent ?')) {
        return;
    }
    
    try {
        const result = await apiCall(`/agents/${agentId}`, 'DELETE');
        if (result.success) {
            showNotification('success', 'Agent supprimé avec succès');
            setTimeout(() => location.reload(), 1000);
        }
    } catch (error) {
        showNotification('error', error.message);
    }
};

function showAgentDetails(agent) {
    const content = `
        <div class="row">
            <div class="col-md-6">
                <h6>Informations Générales</h6>
                <table class="table table-sm">
                    <tr><td><strong>ID:</strong></td><td>${agent.id}</td></tr>
                    <tr><td><strong>Type:</strong></td><td>${agent.type}</td></tr>
                    <tr><td><strong>Spécialisation:</strong></td><td>${agent.specialization || 'Aucune'}</td></tr>
                    <tr><td><strong>Status:</strong></td><td><span class="badge bg-${agent.status === 'active' ? 'success' : 'secondary'}">${agent.status}</span></td></tr>
                    <tr><td><strong>Créé le:</strong></td><td>${formatDate(agent.created_at)}</td></tr>
                </table>
            </div>
            <div class="col-md-6">
                <h6>Performance</h6>
                <table class="table table-sm">
                    <tr><td><strong>Tâches complétées:</strong></td><td>${agent.tasks_completed}</td></tr>
                    <tr><td><strong>Taux de succès:</strong></td><td>${agent.success_rate}</td></tr>
                    <tr><td><strong>Temps de réponse moyen:</strong></td><td>${agent.avg_response_time || 'N/A'}</td></tr>
                </table>
            </div>
        </div>
        <div class="row mt-3">
            <div class="col-12">
                <h6>Capacités</h6>
                <div>
                    ${agent.capabilities.map(cap => `<span class="badge bg-info me-1">${cap}</span>`).join('')}
                </div>
            </div>
        </div>
    `;
    
    document.getElementById('agentDetailsContent').innerHTML = content;
    const modal = new bootstrap.Modal(document.getElementById('agentDetailsModal'));
    modal.show();
}