// Projects page JavaScript

document.addEventListener('DOMContentLoaded', function() {
    initializeProjectsPage();
});

function initializeProjectsPage() {
    // Initialize filter buttons
    document.querySelectorAll('[data-filter]').forEach(button => {
        button.addEventListener('click', function() {
            const filter = this.getAttribute('data-filter');
            filterProjects(filter);
            
            // Update active button
            document.querySelectorAll('[data-filter]').forEach(btn => {
                btn.classList.remove('active');
            });
            this.classList.add('active');
        });
    });
    
    // Initialize create project form
    const createForm = document.getElementById('createProjectForm');
    if (createForm) {
        createForm.addEventListener('submit', handleCreateProject);
    }
}

function filterProjects(filter) {
    const rows = document.querySelectorAll('#projectsTable tbody tr');
    
    function filterProjects(filter) {
    const rows = document.querySelectorAll('#projectsTable tbody tr');
    
    rows.forEach(row => {
        if (filter === 'all') {
            row.style.display = '';
        } else {
            const status = row.getAttribute('data-status');
            row.style.display = status === filter ? '' : 'none';
        }
    });
}

async function handleCreateProject(e) {
    e.preventDefault();
    
    const formData = {
        name: document.getElementById('projectName').value,
        description: document.getElementById('projectDescription').value,
        type: document.getElementById('projectType').value,
        tech_stack: Array.from(document.getElementById('techStack').selectedOptions).map(opt => opt.value),
        init_git: document.getElementById('initGit').checked,
        create_structure: document.getElementById('createStructure').checked,
        setup_agents: document.getElementById('setupAgents').checked
    };
    
    try {
        const result = await apiCall('/projects', 'POST', formData);
        if (result.success) {
            showNotification('success', 'Projet créé avec succès');
            // Close modal
            bootstrap.Modal.getInstance(document.getElementById('createProjectModal')).hide();
            // Reload page
            setTimeout(() => location.reload(), 1000);
        }
    } catch (error) {
        showNotification('error', error.message);
    }
}

window.viewProject = async function(projectId) {
    try {
        const result = await apiCall(`/projects/${projectId}`);
        if (result.success) {
            showProjectDetails(result.data);
        }
    } catch (error) {
        showNotification('error', 'Impossible de charger les détails du projet');
    }
};

window.editProject = function(projectId) {
    // Load project data and show edit modal
    viewProject(projectId).then(() => {
        // Populate edit form
        // Show modal
    });
};

window.deleteProject = async function(projectId) {
    if (!confirm('Êtes-vous sûr de vouloir supprimer ce projet ?')) {
        return;
    }
    
    try {
        const result = await apiCall(`/projects/${projectId}`, 'DELETE');
        if (result.success) {
            showNotification('success', 'Projet supprimé avec succès');
            setTimeout(() => location.reload(), 1000);
        }
    } catch (error) {
        showNotification('error', error.message);
    }
};

function showProjectDetails(project) {
    const content = `
        <div class="row">
            <div class="col-md-6">
                <h6>Informations Générales</h6>
                <table class="table table-sm">
                    <tr><td><strong>ID:</strong></td><td>${project.id}</td></tr>
                    <tr><td><strong>Type:</strong></td><td>${project.type}</td></tr>
                    <tr><td><strong>Status:</strong></td><td><span class="badge bg-${project.status === 'active' ? 'success' : 'secondary'}">${project.status}</span></td></tr>
                    <tr><td><strong>Créé le:</strong></td><td>${formatDate(project.created_at)}</td></tr>
                    <tr><td><strong>Mis à jour:</strong></td><td>${formatDate(project.updated_at)}</td></tr>
                </table>
            </div>
            <div class="col-md-6">
                <h6>Statistiques</h6>
                <table class="table table-sm">
                    <tr><td><strong>Fichiers:</strong></td><td>${project.files_count}</td></tr>
                    <tr><td><strong>Dépendances:</strong></td><td>${project.dependencies_count}</td></tr>
                    <tr><td><strong>Agents:</strong></td><td>${project.agents_count || 0}</td></tr>
                    <tr><td><strong>Tâches:</strong></td><td>${project.tasks_count || 0}</td></tr>
                </table>
            </div>
        </div>
        <div class="row mt-3">
            <div class="col-12">
                <h6>Description</h6>
                <p>${project.description || 'Aucune description'}</p>
            </div>
        </div>
    `;
    
    document.getElementById('projectDetailsContent').innerHTML = content;
    const modal = new bootstrap.Modal(document.getElementById('projectDetailsModal'));
    modal.show();
}