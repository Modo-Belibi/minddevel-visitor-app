// Attend que tout le contenu de la page soit chargé
document.addEventListener('DOMContentLoaded', function() {

    // Sélection des éléments du DOM pour le thème
    const themeToggleButton = document.getElementById('theme-toggle-btn');
    const lightThemeLink = document.getElementById('light-theme-link');

    // Fonction pour appliquer un thème
    const applyTheme = (theme) => {
        if (theme === 'light') {
            lightThemeLink.disabled = false; // Active la feuille de style claire
            if (themeToggleButton) themeToggleButton.textContent = 'Thème Sombre';
        } else {
            lightThemeLink.disabled = true;  // Désactive la feuille de style claire (revient au sombre)
            if (themeToggleButton) themeToggleButton.textContent = 'Thème Clair';
        }
    };

    // Vérifie si un thème est déjà sauvegardé dans le localStorage
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme) {
        applyTheme(savedTheme);
    }

    // Ajoute un écouteur d'événement sur le bouton de thème
    if (themeToggleButton) {
        themeToggleButton.addEventListener('click', () => {
            const isLight = !lightThemeLink.disabled;
            if (isLight) {
                applyTheme('dark');
                localStorage.setItem('theme', 'dark');
            } else {
                applyTheme('light');
                localStorage.setItem('theme', 'light');
            }
        });
    }

    // --- GESTION DE LA CONFIRMATION POUR LA LIBÉRATION DES BADGES ---
    const releaseForms = document.querySelectorAll('.release-badge-form');
    releaseForms.forEach(form => {
        form.addEventListener('submit', function(event) {
            const confirmationMessage = this.dataset.confirmMessage || 'Êtes-vous sûr de vouloir libérer ce badge ?';
            if (!confirm(confirmationMessage)) {
                event.preventDefault();
            }
        });
    });

    // --- SYSTÈME D'ALERTE POUR LES VISITEURS EN RETARD (après 15h30) ---
    const modal = document.getElementById('overdue-alert-modal');
    const closeModalButton = document.getElementById('close-alert-modal');
    const visitorsList = document.getElementById('overdue-visitors-list');
    const overdueAlertSound = document.getElementById('overdue-alert-sound'); // Renommé pour plus de clarté
    let alertShownToday = false;

    function checkOverdueVisits() {
        if (alertShownToday) return;
        fetch('/api/overdue_visits')
            .then(response => response.json())
            .then(data => {
                if (data.overdue_visitors.length > 0 && modal.style.display !== 'block') {
                    visitorsList.innerHTML = '';
                    data.overdue_visitors.forEach(name => {
                        const li = document.createElement('li');
                        li.textContent = name;
                        visitorsList.appendChild(li);
                    });
                    modal.style.display = 'block';
                    if (overdueAlertSound) {
                        overdueAlertSound.play().catch(e => console.log("Lecture auto bloquée."));
                    }
                    alertShownToday = true;
                }
            })
            .catch(error => console.error("Erreur (visiteurs en retard):", error));
    }

    function closeModal() {
        if (modal) modal.style.display = 'none';
    }

    if (closeModalButton) closeModalButton.addEventListener('click', closeModal);
    window.addEventListener('click', (event) => {
        if (event.target === modal) closeModal();
    });

    setInterval(checkOverdueVisits, 60000);
    checkOverdueVisits();


    // --- NOUVELLE LOGIQUE POUR LA PAGE "VISITEURS EN ATTENTE" ---
    
    const pendingVisitsTbody = document.getElementById('pending-visits-tbody');
    if (pendingVisitsTbody) {
        const newVisitorSound = document.getElementById('new-visitor-sound');
        let currentVisitorIds = new Set();
        let intervalId;

        // *** CORRECTION : Récupérer le token CSRF depuis une balise meta ou un input caché ***
        // Pour que cela fonctionne, le token doit être rendu dans le template.
        // Nous l'avons déjà fait dans la route `pending_visits`.
        // Le plus simple est de le mettre dans un élément du DOM.
        // Le template `pending_visits.html` devrait contenir : <input type="hidden" id="csrf_token" value="{{ csrf_token }}">
        // Ou nous pouvons le récupérer depuis le formulaire s'il y en a un.
        // Pour l'instant, on va supposer qu'il est dans le corps du document via un script.
        // Le plus simple est de le récupérer depuis le template `pending_visits.html`
        const csrfTokenInput = document.body.querySelector('input[name="csrf_token"]');
        const csrfToken = csrfTokenInput ? csrfTokenInput.value : document.querySelector('meta[name="csrf-token"]')?.content;


        function updatePendingList() {
            fetch('/api/pending_visits_data')
                .then(response => response.json())
                .then(data => {
                    const pendingVisits = data.pending_visits;
                    const newVisitorIds = new Set(pendingVisits.map(v => v.id));
                    let hasNewVisitor = false;

                    currentVisitorIds.forEach(id => {
                        if (!newVisitorIds.has(id)) {
                            const row = document.getElementById(`pending-visit-${id}`);
                            if (row) row.remove();
                        }
                    });

                    pendingVisits.forEach(visitor => {
                        if (!currentVisitorIds.has(visitor.id)) {
                            hasNewVisitor = true;
                            const row = document.createElement('tr');
                            row.id = `pending-visit-${visitor.id}`;
                            row.classList.add('new-visitor');
                            row.innerHTML = `
                                <td>${visitor.full_name}</td>
                                <td>${visitor.department}</td>
                                <td>${visitor.entry_time}</td>
                                <td class="action-column">
                                    <button class="btn-take-charge" data-visit-id="${visitor.id}">Prendre en charge</button>
                                </td>
                            `;
                            pendingVisitsTbody.appendChild(row);
                        }
                    });

                    currentVisitorIds = newVisitorIds;

                    const loadingRow = document.getElementById('loading-row');
                    if (loadingRow) loadingRow.remove();
                    if (pendingVisits.length === 0 && pendingVisitsTbody.childElementCount === 0) {
                        pendingVisitsTbody.innerHTML = `<tr><td colspan="4" class="text-center">Aucun visiteur en attente.</td></tr>`;
                    }

                    if (hasNewVisitor && newVisitorSound) {
                        newVisitorSound.play().catch(e => console.log("Lecture auto bloquée."));
                    }
                })
                .catch(error => console.error('Erreur (visiteurs en attente):', error));
        }

        pendingVisitsTbody.addEventListener('click', function(event) {
            if (event.target.classList.contains('btn-take-charge')) {
                const button = event.target;
                const visitId = button.dataset.visitId;
                
                // *** CORRECTION : Récupérer le token CSRF qui est maintenant disponible dans la page ***
                const csrfTokenValue = document.getElementById('csrf-token-value').value;

                button.disabled = true;
                button.textContent = '...';

                fetch(`/visit/${visitId}/take_charge`, {
                    method: 'POST',
                    headers: {
                        // *** AJOUT CRUCIAL ***
                        'X-CSRFToken': csrfTokenValue
                    }
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        const row = document.getElementById(`pending-visit-${visitId}`);
                        if (row) row.remove();
                        showToast(data.message, 'success');
                    } else {
                        showToast(data.message, 'error');
                        button.disabled = false;
                        button.textContent = 'Prendre en charge';
                    }
                })
                .catch(error => {
                    console.error('Erreur (prise en charge):', error);
                    showToast('Erreur de communication.', 'error');
                    button.disabled = false;
                    button.textContent = 'Prendre en charge';
                });
            }
        });

        intervalId = setInterval(updatePendingList, 15000);
        updatePendingList();
    }
});
