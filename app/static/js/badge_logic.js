document.addEventListener('DOMContentLoaded', function() {
    // Sélection des éléments du DOM pertinents pour cette logique
    const visitorTypeSelect = document.getElementById('visitor_type');
    const badgeNumberInput = document.getElementById('badge_number');
    const badgeErrorSpan = document.getElementById('error-badge_number'); // Cible le span d'erreur
    const submitButton = document.querySelector('input[type="submit"], button[type="submit"]');

    // Fonction pour mettre à jour l'état de l'interface
    function updateUI(state, message = '') {
        switch (state) {
            case 'loading':
                badgeNumberInput.value = '';
                badgeNumberInput.placeholder = 'Recherche en cours...';
                badgeErrorSpan.textContent = '';
                if (submitButton) submitButton.disabled = true;
                break;
            case 'success':
                badgeNumberInput.value = message; // Le message est le numéro de badge
                badgeErrorSpan.textContent = '';
                if (submitButton) submitButton.disabled = false;
                break;
            case 'error':
                badgeNumberInput.value = '';
                badgeNumberInput.placeholder = 'Aucun badge assigné';
                badgeErrorSpan.textContent = message; // Affiche l'erreur sous le champ
                if (submitButton) submitButton.disabled = true;
                break;
            case 'initial':
            default:
                badgeNumberInput.value = '';
                badgeNumberInput.placeholder = 'Sera assigné automatiquement';
                badgeErrorSpan.textContent = '';
                // Le bouton doit être désactivé jusqu'à ce qu'un type soit choisi
                if (submitButton) submitButton.disabled = true;
                break;
        }
    }

    // Fonction pour récupérer le numéro de badge depuis le serveur
    function fetchBadgeNumber() {
        const visitorType = visitorTypeSelect.value;

        // Si aucun type n'est sélectionné, on réinitialise l'interface
        if (!visitorType) {
            updateUI('initial');
            return;
        }

        // On passe à l'état de chargement
        updateUI('loading');

        fetch(`/get_next_badge_number?visitor_type=${encodeURIComponent(visitorType)}`)
            .then(response => {
                // Si la réponse n'est pas OK (ex: 404, 500), on traite l'erreur
                if (!response.ok) {
                    return response.json().then(err => {
                        // On lance une erreur avec le message du serveur
                        throw new Error(err.error || 'Erreur serveur');
                    });
                }
                return response.json();
            })
            .then(data => {
                // Si la réponse est un succès et contient un numéro de badge
                if (data.badge_number) {
                    updateUI('success', data.badge_number);
                } else {
                    // Si la réponse est un succès mais vide (ne devrait pas arriver avec le nouveau backend)
                    throw new Error('Réponse invalide du serveur.');
                }
            })
            .catch(error => {
                // On attrape toutes les erreurs (réseau, serveur, etc.) et on met à jour l'UI
                console.error('Erreur lors de la récupération du badge:', error.message);
                updateUI('error', error.message);
            });
    }

    // On s'assure que tous les éléments nécessaires existent avant d'ajouter l'écouteur
    if (visitorTypeSelect && badgeNumberInput && badgeErrorSpan) {
        // On lie la fonction à l'événement 'change' du sélecteur
        visitorTypeSelect.addEventListener('change', fetchBadgeNumber);
        
        // On désactive le champ de numéro de badge pour empêcher la saisie manuelle
        badgeNumberInput.readOnly = true;

        // On initialise l'interface au chargement de la page
        updateUI('initial');
    }

    // Logique de soumission du formulaire (déplacée depuis add_visitor.html pour centraliser)
    const form = document.getElementById('add-visit-form');
    if (form) {
        form.addEventListener('submit', function(event) {
            event.preventDefault();

            document.querySelectorAll('.error-message').forEach(el => el.textContent = '');

            fetch(form.action, {
                method: 'POST',
                body: new FormData(form)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showToast('Visite ajoutée avec succès !', 'success');
                    // Rediriger vers la page d'accueil après un court délai
                    setTimeout(() => {
                        window.location.href = data.redirect_url || '/';
                    }, 1000);
                } else {
                    showToast('Veuillez corriger les erreurs dans le formulaire.', 'error');
                    if (data.errors) {
                        for (const field in data.errors) {
                            const errorElement = document.getElementById(`error-${field}`);
                            if (errorElement) {
                                errorElement.textContent = data.errors[field].join(', ');
                            }
                            // Si l'erreur concerne le badge, on met à jour l'UI spécifique au badge
                            if (field === 'visitor_type') {
                                updateUI('error', data.errors[field].join(', '));
                            }
                        }
                    }
                }
            })
            .catch(error => {
                console.error('Erreur lors de la soumission du formulaire:', error);
                showToast('Une erreur de communication est survenue.', 'error');
            });
        });
    }
});
